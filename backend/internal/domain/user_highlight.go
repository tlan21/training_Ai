package domain

import (
	"math"
	"sort"
	"strings"
	"time"
)

// INT-68: a personal highlight compiled from a private video the end user uploaded in the Client assistant.
type UserHighlight struct {
	ID        string
	UserID    string
	VideoID   string
	ClipID    *string
	Title     string
	FileSize  int64
	ErrorCode *string
	StartedAt *time.Time
	CreatedAt time.Time
	ExpiresAt time.Time
	DeletedAt *time.Time
}

const (
	VisibilityPublic  = "public"
	VisibilityPrivate = "private"

	UserHighlightMaxBytes         int64 = 500 << 20
	UserHighlightMaxSourceSeconds       = 1800.0
	UserHighlightMaxSeconds             = 180.0
	UserHighlightMinSeconds             = 60.0 // INT-69: top up short highlights to about this length
	UserHighlightFillWindow             = 10.0 // seconds added around each best-scored second
	UserHighlightDailyQuota             = 3
	UserHighlightQueueLimit             = 5 // started but unfinished private jobs across all users
	UserHighlightRetention              = 7 * 24 * time.Hour

	// Job error_log prefix written by the runner when a private upload is longer than the limit.
	VideoTooLongPrefix = "video_too_long"
)

const (
	HighlightAwaitingUpload = "awaiting_upload"
	HighlightProcessing     = "processing"
	HighlightCompiling      = "compiling"
	HighlightReady          = "ready"
	HighlightFailed         = "failed"
)

type HighlightView struct {
	Status    string
	ErrorCode *string
	Progress  int
}

// HighlightState derives the user-facing state from the highlight row, its video job and its compiled clip.
func HighlightState(h *UserHighlight, job *ProcessingJob, clip *Clip) HighlightView {
	failed := func(code string) HighlightView { return HighlightView{Status: HighlightFailed, ErrorCode: &code} }
	switch {
	case h.ErrorCode != nil:
		return failed(*h.ErrorCode)
	case h.StartedAt == nil:
		return HighlightView{Status: HighlightAwaitingUpload}
	case h.ClipID != nil:
		if clip == nil || clip.Status == ClipRejected {
			return failed("CLIP_FAILED")
		}
		if clip.Status == ClipProcessing {
			return HighlightView{Status: HighlightCompiling, Progress: 95}
		}
		return HighlightView{Status: HighlightReady, Progress: 100}
	case job == nil:
		return HighlightView{Status: HighlightProcessing}
	case job.Status == JobFailed:
		log := ""
		if job.ErrorLog != nil {
			log = *job.ErrorLog
		}
		switch {
		case strings.Contains(log, VideoTooLongPrefix):
			return failed("VIDEO_TOO_LONG")
		case strings.Contains(log, "preprocess: invalid video"):
			return failed("VIDEO_UNSUPPORTED")
		}
		return failed("PROCESSING_FAILED")
	case job.Status == JobCompleted:
		return HighlightView{Status: HighlightCompiling, Progress: 95}
	}
	return HighlightView{Status: HighlightProcessing, Progress: job.Progress * 9 / 10}
}

// HighlightSegments keeps the best-scored AI proposals whose total length fits maxSeconds, in source order.
// A best proposal longer than maxSeconds alone is trimmed to its first maxSeconds.
func HighlightSegments(proposals []AIClip, duration, maxSeconds float64) []ClipSourceSegment {
	ranked := append([]AIClip(nil), proposals...)
	sort.SliceStable(ranked, func(i, j int) bool { return ranked[i].AverageScore > ranked[j].AverageScore })
	var picked []AIClip
	total := 0.0
	for _, p := range ranked {
		start, end := math.Max(0, p.StartTime), math.Min(duration, p.EndTime)
		if math.IsNaN(start) || math.IsNaN(end) || end <= start {
			continue
		}
		if total == 0 && end-start > maxSeconds {
			end = start + maxSeconds
		}
		if total+end-start > maxSeconds {
			continue
		}
		total += end - start
		picked = append(picked, AIClip{StartTime: start, EndTime: end, AverageScore: p.AverageScore})
	}
	return CompilationSegments(picked, duration)
}

// FillHighlight (INT-69) tops up a short compilation to minSeconds with windows centred on the best-scored seconds
// (score > 0) not yet covered, in score order. Nothing is added when there is no AI segment to start from, so a video
// without AI highlights still reports NO_AI_HIGHLIGHTS instead of an invented one.
func FillHighlight(segments []ClipSourceSegment, scores []SecondScore, duration, minSeconds, window float64) []ClipSourceSegment {
	total := func(s []ClipSourceSegment) (t float64) {
		for _, r := range s {
			t += r.EndTime - r.StartTime
		}
		return t
	}
	if len(segments) == 0 || total(segments) >= minSeconds {
		return segments
	}
	ranked := append([]SecondScore(nil), scores...)
	sort.SliceStable(ranked, func(i, j int) bool { return ranked[i].Score > ranked[j].Score })
	clips := make([]AIClip, 0, len(segments)+len(ranked))
	for _, r := range segments {
		clips = append(clips, AIClip{StartTime: r.StartTime, EndTime: r.EndTime})
	}
	out := segments
	for _, s := range ranked {
		if s.Score <= 0 || total(out) >= minSeconds {
			break
		}
		mid := float64(s.Second) + 0.5
		covered := false
		for _, r := range out {
			covered = covered || (mid >= r.StartTime && mid < r.EndTime)
		}
		if covered {
			continue
		}
		clips = append(clips, AIClip{StartTime: mid - window/2, EndTime: mid + window/2})
		out = CompilationSegments(clips, duration)
	}
	return out
}
