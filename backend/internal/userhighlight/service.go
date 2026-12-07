// Package userhighlight — INT-68: personal highlights compiled from private videos uploaded in the Client assistant.
package userhighlight

import (
	"context"
	"crypto/rand"
	"encoding/hex"
	"errors"
	"log"
	"strings"
	"time"

	"traning_ai/backend/internal/domain"
	"traning_ai/backend/internal/ports"
)

type Service struct {
	Highlights ports.UserHighlightRepository
	Videos     ports.VideoRepository
	Jobs       ports.JobRepository
	Clips      ports.ClipRepository
	Analyses   ports.AnalysisStore
	Subs       ports.SubtitleStore
	Storage    ports.ObjectStorage
	Bus        ports.EventBus
}

func NewID(prefix string) string {
	b := make([]byte, 12)
	_, _ = rand.Read(b)
	return prefix + hex.EncodeToString(b)
}

// Compile is the runner hook after a private upload's job completed: best AI segments (≤180 s) → one draft clip
// owned by the user → the existing cutter (clip.cut.requested). Failures are stored on the highlight, not returned
// as job failures.
func (s *Service) Compile(ctx context.Context, videoID string) error {
	h, err := s.Highlights.GetByVideo(ctx, videoID)
	if err != nil || h.DeletedAt != nil || h.ClipID != nil {
		return err
	}
	video, err := s.Videos.Get(ctx, videoID)
	if err != nil {
		return err
	}
	analysis, err := s.Analyses.Get(ctx, videoID)
	if err != nil {
		return errors.Join(err, s.Highlights.SetError(ctx, h.ID, "PROCESSING_FAILED"))
	}
	segments := domain.HighlightSegments(analysis.AIClips, video.DurationSeconds, domain.UserHighlightMaxSeconds)
	segments = domain.FillHighlight(segments, analysis.TimelineScores, video.DurationSeconds, domain.UserHighlightMinSeconds, domain.UserHighlightFillWindow)
	if !domain.ValidSourceSegments(segments, video.DurationSeconds) {
		return s.Highlights.SetError(ctx, h.ID, "NO_AI_HIGHLIGHTS")
	}
	total := 0.0
	for _, seg := range segments {
		total += seg.EndTime - seg.StartTime
	}
	now := time.Now()
	owner := h.UserID
	clip := &domain.Clip{ID: NewID("clp_"), VideoID: videoID, Title: h.Title, SourceSegments: segments, CreatedBy: &owner,
		StartTime: 0, EndTime: total, Status: domain.ClipProcessing, CreatedAt: now, UpdatedAt: now}
	if err := s.Clips.Create(ctx, clip); err != nil {
		return errors.Join(err, s.Highlights.SetError(ctx, h.ID, "CLIP_FAILED"))
	}
	if err := s.Highlights.SetClip(ctx, h.ID, clip.ID); err != nil {
		return err
	}
	if err := s.Bus.Publish(ctx, "clip.cut.requested", clip.ID, map[string]any{
		"clip_id": clip.ID, "video_id": videoID, "start_time": clip.StartTime, "end_time": clip.EndTime,
	}); err != nil {
		return errors.Join(err, s.Clips.SetStatus(ctx, clip.ID, domain.ClipRejected))
	}
	return nil
}

// Active reports whether the video job or the clip cut is still running (deleting then would race the pipeline).
func (s *Service) Active(ctx context.Context, h *domain.UserHighlight) bool {
	if job, err := s.Jobs.GetByVideo(ctx, h.VideoID); err == nil && (job.Status == domain.JobPending || job.Status == domain.JobRunning) {
		return true
	}
	if h.ClipID != nil {
		if clip, err := s.Clips.Get(ctx, *h.ClipID); err == nil && clip.Status == domain.ClipProcessing {
			return true
		}
	}
	return false
}

// Purge removes every stored artefact of the highlight and its private video (idempotent, retry on error).
func (s *Service) Purge(ctx context.Context, h *domain.UserHighlight) error {
	video, err := s.Videos.Get(ctx, h.VideoID)
	if err != nil && !errors.Is(err, domain.ErrVideoNotFound) {
		return err
	}
	clips, err := s.Clips.List(ctx, &h.VideoID, nil)
	if err != nil {
		return err
	}
	if video != nil && video.RawFilePath != "" {
		if err := s.Storage.Delete(ctx, "raw-videos", strings.TrimPrefix(video.RawFilePath, "raw-videos/")); err != nil {
			return err
		}
	}
	for _, step := range []func() error{
		func() error { return s.Storage.Delete(ctx, "raw-videos", "audio/"+h.VideoID+".wav") },
		func() error { return s.Storage.DeletePrefix(ctx, "thumbnails", h.VideoID+"/") },
	} {
		if err := step(); err != nil {
			return err
		}
	}
	for _, clip := range clips {
		if clip.ClipFilePath != nil && *clip.ClipFilePath != "" {
			if err := s.Storage.Delete(ctx, "clips", strings.TrimPrefix(*clip.ClipFilePath, "clips/")); err != nil {
				return err
			}
		}
	}
	for _, step := range []func() error{
		func() error { return s.Analyses.Delete(ctx, h.VideoID) },
		func() error { return s.Subs.Delete(ctx, h.VideoID) },
		func() error { return s.Clips.HideByVideo(ctx, h.VideoID) },
	} {
		if err := step(); err != nil && !errors.Is(err, domain.ErrNotFound) {
			return err
		}
	}
	if video != nil && video.Status != domain.VideoDeleted {
		if err := s.Videos.SoftDelete(ctx, h.VideoID); err != nil {
			return err
		}
	}
	return s.Highlights.MarkDeleted(ctx, h.ID)
}

// Sweep purges highlights past their retention; ones still processing wait for the next sweep.
func (s *Service) Sweep(ctx context.Context, now time.Time) {
	expired, err := s.Highlights.ListExpired(ctx, now)
	if err != nil {
		log.Printf("user highlights sweep: %v", err)
		return
	}
	for i := range expired {
		if s.Active(ctx, &expired[i]) {
			continue
		}
		if err := s.Purge(ctx, &expired[i]); err != nil {
			log.Printf("user highlights sweep %s: %v", expired[i].ID, err)
		}
	}
}
