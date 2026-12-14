package orchestrator

import (
	"context"
	"encoding/json"
	"errors"
	"fmt"
	"io"
	"math"
	"math/rand"
	"os"
	"path/filepath"
	"strings"
	"time"

	"traning_ai/backend/internal/domain"
	"traning_ai/backend/internal/ports"
)

// payloads (§4a, §2.5)
type preprocessed struct {
	VideoID       string      `json:"video_id"`
	KeyframesPath string      `json:"keyframes_path"`
	AudioPath     string      `json:"audio_path"`
	Duration      float64     `json:"duration"`
	Width         *int        `json:"width"`
	Height        *int        `json:"height"`
	FPS           *float64    `json:"fps"`
	AudioFeatures [][]float32 `json:"-"`
}

type stageDone struct {
	VideoID string `json:"video_id"`
	Stage   string `json:"stage"`
	Ok      bool   `json:"ok"`
	Error   string `json:"error,omitempty"`
}

// Runner chain 5 stage (Go, 1 goroutine/video — §5).
type Runner struct {
	storage    ports.ObjectStorage
	vectors    ports.VectorStore
	videos     ports.VideoRepository
	jobs       ports.JobRepository
	analysis   ports.AnalysisStore
	subs       ports.SubtitleStore
	ai         ports.AIClient
	bus        ports.EventBus
	settings   ports.SettingsRepository
	categories ports.CategoryRepository
	// privateDone (INT-68) compiles the personal highlight once a private upload finished processing.
	privateDone func(ctx context.Context, videoID string) error
	// sleep allows test to skip backoff
	sleep func(time.Duration)
}

func New(videos ports.VideoRepository, jobs ports.JobRepository, analysis ports.AnalysisStore, subs ports.SubtitleStore, ai ports.AIClient, bus ports.EventBus) *Runner {
	return &Runner{videos: videos, jobs: jobs, analysis: analysis, subs: subs, ai: ai, bus: bus, sleep: time.Sleep}
}

func (r *Runner) WithStorage(storage ports.ObjectStorage, vectors ports.VectorStore) {
	r.storage = storage
	r.vectors = vectors
}

func (r *Runner) WithSleep(fn func(time.Duration)) { r.sleep = fn }

func (r *Runner) WithPrivateDone(fn func(ctx context.Context, videoID string) error) { r.privateDone = fn }

// HandleUploaded: consume video.uploaded → job running + splitting_frames (ingest Python làm tiếp).
func (r *Runner) HandleUploaded(ctx context.Context, payload []byte) error {
	var p struct {
		VideoID string `json:"video_id"`
	}
	if err := json.Unmarshal(payload, &p); err != nil {
		return err
	}
	job, err := r.jobs.GetByVideo(ctx, p.VideoID)
	if err != nil {
		return err
	}
	if job.Status != domain.JobPending {
		return nil
	}
	if job.ErrorLog != nil && *job.ErrorLog == "canceled_by_user" {
		return r.Fail(ctx, p.VideoID, context.Canceled)
	}
	if err := r.videos.SetStatus(ctx, p.VideoID, domain.VideoProcessing); err != nil {
		return err
	}
	if err := r.jobs.SetStatus(ctx, job.ID, domain.JobRunning, true, false); err != nil {
		return err
	}
	return r.jobs.SetStage(ctx, job.ID, domain.StageSplittingFrames)
}

// HandlePreprocessed: consume video.preprocessed → source metadata → RunChain.
func (r *Runner) HandlePreprocessed(ctx context.Context, payload []byte) (runErr error) {
	var p preprocessed
	if err := json.Unmarshal(payload, &p); err != nil {
		return err
	}
	job, err := r.jobs.GetByVideo(ctx, p.VideoID)
	if err != nil {
		return err
	}
	if job.Status == domain.JobCompleted || job.Status == domain.JobFailed {
		return nil
	}
	if job.ErrorLog != nil && *job.ErrorLog == "canceled_by_user" {
		return r.Fail(ctx, p.VideoID, context.Canceled)
	}
	defer func() {
		if runErr != nil {
			runErr = r.Fail(ctx, p.VideoID, runErr)
		}
	}()
	if p.Duration <= 0 || math.IsNaN(p.Duration) || math.IsInf(p.Duration, 0) || (p.Width != nil && *p.Width <= 0) || (p.Height != nil && *p.Height <= 0) || (p.FPS != nil && (*p.FPS <= 0 || math.IsNaN(*p.FPS) || math.IsInf(*p.FPS, 0))) {
		message, _ := os.ReadFile(filepath.Join(p.KeyframesPath, "error.txt"))
		err := fmt.Errorf("preprocess: invalid video: %s", message)
		return err
	}
	if job.ProcessingOptions != nil && job.ProcessingOptions.PrivateHighlight && p.Duration > domain.UserHighlightMaxSourceSeconds {
		return fmt.Errorf("%s: %.0fs > %.0fs", domain.VideoTooLongPrefix, p.Duration, domain.UserHighlightMaxSourceSeconds)
	}
	data, err := os.ReadFile(filepath.Join(p.KeyframesPath, "audio_features.json"))
	if err != nil {
		return err
	}
	if err := json.Unmarshal(data, &p.AudioFeatures); err != nil {
		return err
	}
	if err := r.videos.SetMediaMetadata(ctx, p.VideoID, p.Duration, p.Width, p.Height, p.FPS); err != nil {
		return err
	}
	return r.RunChain(ctx, job, p)
}

// RunChain chạy tuần tự embedding→asr→highlight→summarizing (mỗi stage retry 3, backoff 2s/4s/8s).
func (r *Runner) RunChain(ctx context.Context, job *domain.ProcessingJob, prep preprocessed) (runErr error) {
	defer func() {
		if runErr != nil {
			runErr = r.Fail(ctx, prep.VideoID, runErr)
		}
	}()
	// ensure video is processing
	if err := r.videos.SetStatus(ctx, prep.VideoID, domain.VideoProcessing); err != nil {
		return err
	}
	if err := r.jobs.SetStatus(ctx, job.ID, domain.JobRunning, true, false); err != nil {
		return err
	}
	options := domain.ProcessingOptions{AutoHighlightEnabled: true, AutoSubtitleEnabled: true}
	if job.ProcessingOptions != nil {
		options = *job.ProcessingOptions
	}
	if !options.AutoSubtitleEnabled {
		if err := r.subs.Put(ctx, prep.VideoID, "vi", "", []domain.Segment{}); err != nil {
			return err
		}
		if err := r.analysis.SetDigest(ctx, prep.VideoID, "", "", "draft", nil); err != nil {
			return err
		}
	}
	var visionEmb [][]float32

	stages := []struct {
		stage domain.Stage
		name  string
		fn    func(ctx context.Context) error
	}{
		{domain.StageEmbedding, "vision", func(ctx context.Context) error {
			var err error
			visionEmb, err = r.doVision(ctx, prep.VideoID, prep.KeyframesPath, !options.PrivateHighlight)
			return err
		}},
		{domain.StageAsrExtracting, "asr", func(ctx context.Context) error { return r.doASR(ctx, prep.VideoID, prep.AudioPath) }},
		{domain.StageHighlightScoring, "highlight", func(ctx context.Context) error {
			return r.doHighlight(ctx, prep.VideoID, visionEmb, prep.AudioFeatures, prep.Duration)
		}},
		{domain.StageSummarizing, "summary", func(ctx context.Context) error { return r.doSummary(ctx, prep.VideoID) }},
	}

	for _, st := range stages {
		current, err := r.jobs.Get(ctx, job.ID)
		if err != nil {
			return err
		}
		if current.ErrorLog != nil && *current.ErrorLog == "canceled_by_user" {
			return context.Canceled
		}
		if !options.AutoSubtitleEnabled && (st.stage == domain.StageAsrExtracting || st.stage == domain.StageSummarizing) || !options.AutoHighlightEnabled && st.stage == domain.StageHighlightScoring {
			continue
		}
		if err := r.jobs.SetStage(ctx, job.ID, st.stage); err != nil {
			return err
		}
		if err := r.retry(ctx, string(st.stage), st.fn); err != nil {
			_ = r.bus.Publish(ctx, "ai.stage.completed", prep.VideoID, stageDone{VideoID: prep.VideoID, Stage: st.name, Ok: false, Error: err.Error()})
			return fmt.Errorf("stage=%s: %w", st.stage, err)
		}
		_ = r.bus.Publish(ctx, "ai.stage.completed", prep.VideoID, stageDone{VideoID: prep.VideoID, Stage: st.name, Ok: true})
	}

	current, err := r.jobs.Get(ctx, job.ID)
	if err != nil {
		return err
	}
	if current.ErrorLog != nil && *current.ErrorLog == "canceled_by_user" {
		return context.Canceled
	}
	if !options.PrivateHighlight {
		if err := r.suggestCategory(ctx, prep.VideoID); err != nil {
			return err
		}
	}
	current, err = r.jobs.Get(ctx, job.ID)
	if err != nil {
		return err
	}
	if current.ErrorLog != nil && *current.ErrorLog == "canceled_by_user" {
		return context.Canceled
	}
	if err := r.videos.SetStatus(ctx, prep.VideoID, domain.VideoProcessed); err != nil {
		return err
	}
	if err := r.jobs.SetStage(ctx, job.ID, domain.StageCompleted); err != nil {
		return err
	}
	if err := r.jobs.SetStatus(ctx, job.ID, domain.JobCompleted, false, true); err != nil {
		return err
	}
	if options.PrivateHighlight && r.privateDone != nil {
		return r.privateDone(ctx, prep.VideoID) // job stays completed; the hook records its own failure
	}
	return nil
}

func (r *Runner) retry(ctx context.Context, stage string, fn func(context.Context) error) error {
	backoffs := []time.Duration{2 * time.Second, 4 * time.Second, 8 * time.Second}
	var last error
	for attempt := 0; attempt < 3; attempt++ {
		if err := fn(ctx); err == nil {
			return nil
		} else {
			last = err
			var de *domain.DomainError
			if errors.As(err, &de) && de.Status >= 400 && de.Status < 500 {
				return err
			}
			// only retry transient (5xx/timeout); for mem/mocks all errors retry — simple
			if attempt < 2 {
				jitter := time.Duration(rand.Int63n(int64(500 * time.Millisecond)))
				d := backoffs[attempt] + jitter
				// ceil jitter via math to avoid import drift — use float
				_ = math.Max(1, float64(d))
				select {
				case <-ctx.Done():
					return ctx.Err()
				default:
				}
				r.sleep(d)
			}
		}
		_ = stage // keep for error_log
	}
	return last
}

func (r *Runner) doVision(ctx context.Context, videoID, keyframesPath string, index bool) ([][]float32, error) {
	var res *domain.VisionResult
	var err error
	if index && r.storage != nil && r.vectors != nil { // private uploads (INT-68) never enter visual search
		res, err = IndexVideoFrames(ctx, r.ai, r.storage, r.vectors, videoID, keyframesPath)
	} else {
		res, err = r.ai.VisionV2(ctx, []string{keyframesPath})
	}
	if err != nil {
		return nil, err
	}
	cat := res.CategorySuggestion
	var catPtr *string
	if cat != "" {
		catPtr = &cat
	}
	// store category suggestion + empty scores (highlight will fill)
	if err := r.analysis.Put(ctx, videoID, nil, nil, catPtr, nil); err != nil {
		return nil, err
	}
	// Fusion still consumes the 256-d features; backend persists the separate Siamese vectors.
	return res.Embeddings256, nil
}

func (r *Runner) doASR(ctx context.Context, videoID, audioPath string) error {
	if r.storage != nil {
		if !strings.HasPrefix(audioPath, "raw-videos/audio/"+videoID+".") {
			return domain.ErrValidation
		}
		object, err := r.storage.GetObject(ctx, "raw-videos", strings.TrimPrefix(audioPath, "raw-videos/"))
		if err != nil {
			return err
		}
		defer object.Close()
		file, err := os.CreateTemp("", "asr-source-*.wav")
		if err != nil {
			return err
		}
		defer os.Remove(file.Name())
		_, copyErr := io.Copy(file, object)
		closeErr := file.Close()
		if copyErr != nil {
			return copyErr
		}
		if closeErr != nil {
			return closeErr
		}
		audioPath = file.Name()
	}
	res, err := r.ai.ASRV2(ctx, audioPath, "vi")
	if err != nil {
		return err
	}
	return r.subs.Put(ctx, videoID, "vi", res.FullTranscript, domain.SubtitleCues(domain.SpokenSegments(res.Segments)))
}

func (r *Runner) doHighlight(ctx context.Context, videoID string, vision, audio [][]float32, duration float64) error {
	res, err := r.ai.Highlight(ctx, videoID, vision, audio)
	if err != nil {
		return err
	}
	for i := range res.RecommendedClips {
		res.RecommendedClips[i].EndTime = math.Min(res.RecommendedClips[i].EndTime, duration)
	}
	var cat *string
	if a, err2 := r.analysis.Get(ctx, videoID); err2 == nil {
		cat = a.CategorySuggestion
	}
	return r.analysis.Put(ctx, videoID, res.TimelineScores, res.RecommendedClips, cat, res.ClipThreshold)
}

func (r *Runner) doSummary(ctx context.Context, videoID string) error {
	sub, err := r.subs.Get(ctx, videoID)
	if err != nil {
		return err
	}
	v, err := r.videos.Get(ctx, videoID)
	if err != nil {
		return err
	}
	a, err := r.analysis.Get(ctx, videoID)
	if err != nil && !errors.Is(err, domain.ErrNotFound) {
		return err
	}
	if a == nil || err != nil {
		a = &domain.VideoAnalysis{}
	}
	genre := domain.ResolveGenre(v.CategoryName, a.CategorySuggestion)
	d, err := domain.BuildDigest(genre, sub.FullTranscript, sub.Segments, a.AIClips,
		func(text string, maxTokens int) (*domain.SummaryResult, error) { return r.ai.Summarize(ctx, text, maxTokens) })
	if err != nil {
		return err
	}
	return r.analysis.SetDigest(ctx, videoID, genre, d.Summary, "draft", d.Moments)
}

// Fail records one terminal meaning across ingest, AI and publication failures.
func (r *Runner) Fail(ctx context.Context, videoID string, cause error) error {
	cleanup, cancel := context.WithTimeout(context.WithoutCancel(ctx), 5*time.Second)
	defer cancel()
	job, err := r.jobs.GetByVideo(cleanup, videoID)
	if err != nil {
		return errors.Join(cause, err)
	}
	if job.Status == domain.JobCompleted {
		return cause
	}
	var failures []error
	if job.ErrorLog == nil || *job.ErrorLog != "canceled_by_user" {
		failures = append(failures, r.jobs.SetError(cleanup, job.ID, cause.Error()))
	}
	failures = append(failures, r.jobs.SetStatus(cleanup, job.ID, domain.JobFailed, false, true))
	video, err := r.videos.Get(cleanup, videoID)
	if err != nil {
		failures = append(failures, err)
	} else if video.Status != domain.VideoDeleted {
		failures = append(failures, r.videos.SetStatus(cleanup, videoID, domain.VideoFailed))
	}
	return errors.Join(append([]error{cause}, failures...)...)
}
