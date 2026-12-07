package handlers

import (
	"context"
	"errors"
	"net/http"
	"strings"
	"time"
	"unicode/utf8"

	"github.com/gin-gonic/gin"

	"traning_ai/backend/internal/domain"
	"traning_ai/backend/internal/userhighlight"
)

// Uploader — INT-68: direct browser upload to object storage (minio.Client).
type Uploader interface {
	PresignUpload(ctx context.Context, bucket, key string, maxBytes int64, ttl time.Duration) (string, map[string]string, error)
	ObjectSize(ctx context.Context, bucket, key string) (int64, error)
}

type UserHighlightHandlers struct {
	svc      *userhighlight.Service
	uploader Uploader
	now      func() time.Time
}

func NewUserHighlightHandlers(svc *userhighlight.Service, uploader Uploader) *UserHighlightHandlers {
	return &UserHighlightHandlers{svc: svc, uploader: uploader, now: time.Now}
}

const uploadTTL = time.Hour

// POST /api/users/me/highlights — reserve a private video + a signed direct-upload form pinned to the declared size.
func (h *UserHighlightHandlers) Create(c *gin.Context) {
	var req struct {
		Title       string `json:"title"`
		FileSize    int64  `json:"file_size"`
		ContentType string `json:"content_type"`
	}
	if err := c.ShouldBindJSON(&req); err != nil {
		ErrorEnvelope(c, 422, "VALIDATION_ERROR", "Invalid request body")
		return
	}
	title := strings.TrimSpace(req.Title)
	switch {
	case title == "" || utf8.RuneCountInString(title) > 120 || req.FileSize <= 0:
		ErrorEnvelope(c, 422, "VALIDATION_ERROR", "title 1-120 characters and file_size > 0 required")
		return
	case !strings.HasPrefix(req.ContentType, "video/"):
		ErrorEnvelope(c, 422, "VIDEO_UNSUPPORTED", "Only video files are accepted")
		return
	case req.FileSize > domain.UserHighlightMaxBytes:
		ErrorEnvelope(c, 413, "PAYLOAD_TOO_LARGE", "Video larger than 500 MB")
		return
	}
	ctx, uid, now := c.Request.Context(), c.GetString("user_id"), h.now()
	if !h.withinLimits(c, uid, now) {
		return
	}
	videoID := userhighlight.NewID("vid_")
	url, fields, err := h.uploader.PresignUpload(ctx, "raw-videos", videoID+".mp4", req.FileSize, uploadTTL)
	if err != nil {
		InternalError(c, 503, "STORAGE_UNAVAILABLE", "Upload could not be signed", err)
		return
	}
	video := &domain.Video{ID: videoID, Title: title, RawFilePath: "raw-videos/" + videoID + ".mp4", Status: domain.VideoUploaded,
		UploadedBy: &uid, Visibility: domain.VisibilityPrivate, CreatedAt: now, UpdatedAt: now}
	if err := h.svc.Videos.Create(ctx, video); err != nil {
		InternalError(c, 500, "INTERNAL", "Internal server error", err)
		return
	}
	hl := &domain.UserHighlight{ID: userhighlight.NewID("uhl_"), UserID: uid, VideoID: videoID, Title: title, FileSize: req.FileSize,
		CreatedAt: now, ExpiresAt: now.Add(domain.UserHighlightRetention)}
	if err := h.svc.Highlights.Create(ctx, hl); err != nil {
		_ = h.svc.Videos.SoftDelete(ctx, videoID)
		InternalError(c, 500, "INTERNAL", "Internal server error", err)
		return
	}
	c.JSON(http.StatusCreated, gin.H{"highlight": h.view(ctx, hl), "upload": gin.H{
		"url": url, "fields": fields, "expires_at": now.Add(uploadTTL).UTC().Format(time.RFC3339),
	}})
}

// POST /api/users/me/highlights/:id/start — the browser finished the direct upload; queue the private video.
func (h *UserHighlightHandlers) Start(c *gin.Context) {
	ctx, uid := c.Request.Context(), c.GetString("user_id")
	hl, ok := h.owned(c)
	if !ok {
		return
	}
	if hl.StartedAt != nil || hl.ErrorCode != nil {
		c.JSON(http.StatusAccepted, h.view(ctx, hl))
		return
	}
	if !h.withinQueue(c) {
		return
	}
	size, err := h.uploader.ObjectSize(ctx, "raw-videos", hl.VideoID+".mp4")
	switch {
	case errors.Is(err, domain.ErrNotFound):
		ErrorEnvelope(c, 409, "UPLOAD_MISSING", "Upload the video before starting")
		return
	case err != nil:
		InternalError(c, 503, "STORAGE_UNAVAILABLE", "Uploaded video could not be checked", err)
		return
	case size > domain.UserHighlightMaxBytes:
		_ = h.svc.Storage.Delete(ctx, "raw-videos", hl.VideoID+".mp4")
		ErrorEnvelope(c, 413, "PAYLOAD_TOO_LARGE", "Video larger than 500 MB")
		return
	}
	if err := h.svc.Highlights.MarkStarted(ctx, hl.ID); err != nil {
		if errors.Is(err, domain.ErrConflict) { // a concurrent start won
			if fresh, err := h.svc.Highlights.Get(ctx, hl.ID, uid); err == nil {
				c.JSON(http.StatusAccepted, h.view(ctx, fresh))
				return
			}
		}
		InternalError(c, 500, "INTERNAL", "Internal server error", err)
		return
	}
	fail := func(status int, code string, err error) {
		_ = h.svc.Highlights.SetError(ctx, hl.ID, "PROCESSING_FAILED")
		_ = h.svc.Videos.SetStatus(ctx, hl.VideoID, domain.VideoFailed)
		InternalError(c, status, code, "Processing could not be queued", err)
	}
	job, err := h.svc.Jobs.Create(ctx, hl.VideoID)
	if err != nil {
		fail(500, "INTERNAL", err)
		return
	}
	options := domain.ProcessingOptions{AutoHighlightEnabled: true, PrivateHighlight: true} // no ASR/summary: highlight only
	if err := h.svc.Jobs.SetProcessingOptions(ctx, job.ID, options); err != nil {
		fail(500, "INTERNAL", err)
		return
	}
	if err := h.svc.Bus.Publish(ctx, "video.uploaded", hl.VideoID, gin.H{"video_id": hl.VideoID, "raw_file_path": "raw-videos/" + hl.VideoID + ".mp4"}); err != nil {
		_ = h.svc.Jobs.SetStatus(ctx, job.ID, domain.JobFailed, false, true)
		fail(503, "SERVICE_UNAVAILABLE", err)
		return
	}
	fresh, err := h.svc.Highlights.Get(ctx, hl.ID, uid)
	if err != nil {
		InternalError(c, 500, "INTERNAL", "Internal server error", err)
		return
	}
	c.JSON(http.StatusAccepted, h.view(ctx, fresh))
}

// GET /api/users/me/highlights
func (h *UserHighlightHandlers) List(c *gin.Context) {
	ctx := c.Request.Context()
	items, err := h.svc.Highlights.ListByUser(ctx, c.GetString("user_id"))
	if err != nil {
		InternalError(c, 500, "INTERNAL", "Internal server error", err)
		return
	}
	out := make([]gin.H, 0, len(items))
	for i := range items {
		out = append(out, h.view(ctx, &items[i]))
	}
	c.JSON(http.StatusOK, gin.H{"items": out})
}

// GET /api/users/me/highlights/:id
func (h *UserHighlightHandlers) Get(c *gin.Context) {
	if hl, ok := h.owned(c); ok {
		c.JSON(http.StatusOK, h.view(c.Request.Context(), hl))
	}
}

// DELETE /api/users/me/highlights/:id — removes the uploaded video, the highlight and every derived file.
func (h *UserHighlightHandlers) Delete(c *gin.Context) {
	hl, ok := h.owned(c)
	if !ok {
		return
	}
	ctx := c.Request.Context()
	if h.svc.Active(ctx, hl) {
		ErrorEnvelope(c, 409, "HIGHLIGHT_PROCESSING", "Wait until processing finishes before deleting")
		return
	}
	if err := h.svc.Purge(ctx, hl); err != nil {
		InternalError(c, 503, "SERVICE_UNAVAILABLE", "Cleanup failed; retry deletion", err)
		return
	}
	c.Status(http.StatusNoContent)
}

func (h *UserHighlightHandlers) owned(c *gin.Context) (*domain.UserHighlight, bool) {
	hl, err := h.svc.Highlights.Get(c.Request.Context(), c.Param("id"), c.GetString("user_id"))
	if errors.Is(err, domain.ErrNotFound) {
		ErrorEnvelope(c, 404, "HIGHLIGHT_NOT_FOUND", "Highlight not found")
		return nil, false
	}
	if err != nil {
		InternalError(c, 500, "INTERNAL", "Internal server error", err)
		return nil, false
	}
	return hl, true
}

func (h *UserHighlightHandlers) withinLimits(c *gin.Context, uid string, now time.Time) bool {
	n, err := h.svc.Highlights.CountCreatedSince(c.Request.Context(), uid, now.Add(-24*time.Hour))
	if err != nil {
		InternalError(c, 500, "INTERNAL", "Internal server error", err)
		return false
	}
	if n >= domain.UserHighlightDailyQuota {
		ErrorEnvelope(c, 429, "HIGHLIGHT_QUOTA_EXCEEDED", "Daily personal highlight limit reached")
		return false
	}
	return h.withinQueue(c)
}

func (h *UserHighlightHandlers) withinQueue(c *gin.Context) bool {
	n, err := h.svc.Highlights.CountActive(c.Request.Context())
	if err != nil {
		InternalError(c, 500, "INTERNAL", "Internal server error", err)
		return false
	}
	if n >= domain.UserHighlightQueueLimit {
		ErrorEnvelope(c, 429, "HIGHLIGHT_QUEUE_FULL", "Too many personal highlights are processing; retry later")
		return false
	}
	return true
}

func (h *UserHighlightHandlers) view(ctx context.Context, hl *domain.UserHighlight) gin.H {
	var job *domain.ProcessingJob
	if hl.StartedAt != nil {
		job, _ = h.svc.Jobs.GetByVideo(ctx, hl.VideoID)
	}
	var clip *domain.Clip
	if hl.ClipID != nil {
		clip, _ = h.svc.Clips.Get(ctx, *hl.ClipID)
	}
	state := domain.HighlightState(hl, job, clip)
	out := gin.H{"id": hl.ID, "title": hl.Title, "status": state.Status, "progress": state.Progress, "error_code": state.ErrorCode,
		"duration_seconds": nil, "highlight_seconds": nil, "playback_url": nil,
		"created_at": hl.CreatedAt.UTC().Format(time.RFC3339), "expires_at": hl.ExpiresAt.UTC().Format(time.RFC3339)}
	if v, err := h.svc.Videos.Get(ctx, hl.VideoID); err == nil && v.DurationSeconds > 0 {
		out["duration_seconds"] = v.DurationSeconds
	}
	if state.Status == domain.HighlightReady && clip.ClipFilePath != nil {
		out["highlight_seconds"] = clip.EndTime - clip.StartTime
		if u, err := h.svc.Storage.GetPresigned(ctx, "clips", *clip.ClipFilePath, time.Hour); err == nil {
			out["playback_url"] = u
		}
	}
	return out
}
