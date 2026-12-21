package cms

import (
	"errors"
	"math"
	"net/http"
	"strconv"
	"strings"
	"time"
	"unicode/utf8"

	"github.com/gin-gonic/gin"

	"traning_ai/backend/internal/domain"
	"traning_ai/backend/internal/handlers"
	"traning_ai/backend/internal/ports"
)

type VideoHandlers struct {
	videos   ports.VideoRepository
	jobs     ports.JobRepository
	analyses ports.AnalysisStore
	subs     ports.SubtitleStore
	vecs     ports.VectorStore
	cache    ports.Cache
	bus      ports.EventBus
	storage  ports.ObjectStorage
	ai       ports.AIClient
	clips    ports.ClipRepository
	settings ports.SettingsRepository
}

func NewVideoHandlers(
	videos ports.VideoRepository, jobs ports.JobRepository,
	analyses ports.AnalysisStore, subs ports.SubtitleStore, vecs ports.VectorStore,
	cache ports.Cache, bus ports.EventBus, storage ports.ObjectStorage, ai ports.AIClient, clips ports.ClipRepository,
) *VideoHandlers {
	return &VideoHandlers{
		videos: videos, jobs: jobs, analyses: analyses, subs: subs,
		vecs: vecs, cache: cache, bus: bus, storage: storage, ai: ai, clips: clips,
	}
}

// POST /api/cms/videos — multipart ≤2GB → MinIO + rows + Kafka video.uploaded (admin|editor)
func (h *VideoHandlers) Create(c *gin.Context) {
	const maxFileSize = 2 * 1024 * 1024 * 1024
	if c.Request.ContentLength > maxFileSize+1024*1024 {
		handlers.ErrorEnvelope(c, 413, "PAYLOAD_TOO_LARGE", "file too large (max 2GB)")
		return
	}
	c.Request.Body = http.MaxBytesReader(c.Writer, c.Request.Body, maxFileSize+1024*1024)
	if err := c.Request.ParseMultipartForm(8 * 1024 * 1024); err != nil {
		var sizeError *http.MaxBytesError
		if errors.As(err, &sizeError) {
			handlers.ErrorEnvelope(c, 413, "PAYLOAD_TOO_LARGE", "file too large (max 2GB)")
		} else {
			handlers.ErrorEnvelope(c, http.StatusUnprocessableEntity, "VALIDATION_ERROR", "Invalid request body")
		}
		return
	}
	defer c.Request.MultipartForm.RemoveAll()
	title := c.PostForm("title")
	if title == "" {
		handlers.ErrorEnvelope(c, http.StatusUnprocessableEntity, "VALIDATION_ERROR", "title required")
		return
	}
	file, hdr, err := c.Request.FormFile("file")
	if err != nil {
		handlers.ErrorEnvelope(c, http.StatusUnprocessableEntity, "VALIDATION_ERROR", "file required")
		return
	}
	defer file.Close()
	if hdr.Size > maxFileSize {
		handlers.ErrorEnvelope(c, http.StatusRequestEntityTooLarge, "PAYLOAD_TOO_LARGE", "file too large (max 2GB)")
		return
	}
	desc := c.PostForm("description")
	var descPtr *string
	if desc != "" {
		descPtr = &desc
	}
	options := domain.ProcessingOptions{AutoHighlightEnabled: true, AutoSubtitleEnabled: true}
	if h.settings != nil {
		settings, err := h.settings.Get(c.Request.Context())
		if err != nil {
			handlers.ErrorEnvelope(c, 503, "SERVICE_UNAVAILABLE", "Unable to read processing settings")
			return
		}
		options.AutoHighlightEnabled = settings.AutoHighlightEnabled
		options.AutoSubtitleEnabled = settings.AutoSubtitleEnabled
	}
	uid := c.GetString("user_id")
	v := &domain.Video{
		ID: `vid_` + newID(), Title: title, Description: descPtr,
		RawFilePath: "", DurationSeconds: 0,
		Status: domain.VideoUploaded, UploadedBy: strPtr(uid),
		CreatedAt: time.Now(), UpdatedAt: time.Now(),
	}
	ct := hdr.Header.Get("Content-Type")
	if ct == "" {
		ct = "video/mp4"
	}
	path, err := h.storage.PutStream(c.Request.Context(), "raw-videos", v.ID+".mp4", file, hdr.Size, ct)
	if err != nil {
		handlers.InternalError(c, 500, "INTERNAL", "Internal server error", err)
		return
	}
	v.RawFilePath = path
	if err := h.videos.Create(c.Request.Context(), v); err != nil {
		_ = h.storage.Delete(c.Request.Context(), "raw-videos", v.ID+".mp4")
		handlers.InternalError(c, 500, "INTERNAL", "Internal server error", err)
		return
	}
	job, err := h.jobs.Create(c.Request.Context(), v.ID)
	if err != nil {
		_ = h.videos.SetStatus(c.Request.Context(), v.ID, domain.VideoFailed)
		handlers.InternalError(c, 500, "INTERNAL", "Internal server error", err)
		return
	}
	if err := h.jobs.SetProcessingOptions(c.Request.Context(), job.ID, options); err != nil {
		_ = h.jobs.SetError(c.Request.Context(), job.ID, "Unable to store processing settings")
		_ = h.jobs.SetStatus(c.Request.Context(), job.ID, domain.JobFailed, false, true)
		_ = h.videos.SetStatus(c.Request.Context(), v.ID, domain.VideoFailed)
		handlers.ErrorEnvelope(c, 500, "INTERNAL", "Unable to store processing settings")
		return
	}
	job.ProcessingOptions = &options
	job.SkippedStages = options.SkippedStages()
	if err := h.bus.Publish(c.Request.Context(), "video.uploaded", v.ID, gin.H{"video_id": v.ID, "raw_file_path": path}); err != nil {
		_ = h.jobs.SetError(c.Request.Context(), job.ID, err.Error())
		_ = h.jobs.SetStatus(c.Request.Context(), job.ID, domain.JobFailed, false, true)
		_ = h.videos.SetStatus(c.Request.Context(), v.ID, domain.VideoFailed)
		handlers.InternalError(c, 503, "SERVICE_UNAVAILABLE", "Processing queue unavailable", err)
		return
	}
	c.JSON(http.StatusCreated, gin.H{"video": toVideoCMS(v, h.storage), "job": toJobCMS(job)})
}

// GET /api/cms/videos?status&page
func (h *VideoHandlers) List(c *gin.Context) {
	status := c.Query("status")
	var statusPtr *string
	if status != "" {
		statusPtr = &status
	}
	page, _ := strconv.Atoi(c.DefaultQuery("page", "1"))
	if page < 1 {
		page = 1
	}
	const size = 20
	if status != "" && status != "uploaded" && status != "processing" && status != "processed" && status != "failed" && status != "deleted" {
		handlers.ErrorEnvelope(c, 422, "VALIDATION_ERROR", "Invalid video status")
		return
	}
	if utf8.RuneCountInString(c.Query("q")) > 200 {
		handlers.ErrorEnvelope(c, 422, "VALIDATION_ERROR", "Search too long")
		return
	}
	includeDeleted, err := strconv.ParseBool(c.DefaultQuery("include_deleted", "false"))
	if err != nil {
		handlers.ErrorEnvelope(c, 422, "VALIDATION_ERROR", "Invalid include_deleted")
		return
	}
	sort := c.DefaultQuery("sort", "newest")
	if sort != "newest" && sort != "category_assigned" {
		handlers.ErrorEnvelope(c, 422, "VALIDATION_ERROR", "Invalid sort")
		return
	}
	filter := domain.CMSVideoFilter{Status: statusPtr, Query: c.Query("q"), CategoryID: c.Query("category_id"), IncludeDeleted: includeDeleted, SortAssigned: sort == "category_assigned", Page: page, Size: size}
	for _, key := range []string{"date_from", "date_to"} {
		if value := c.Query(key); value != "" {
			date, err := time.Parse("2006-01-02", value)
			if err != nil {
				handlers.ErrorEnvelope(c, 422, "VALIDATION_ERROR", "Invalid date")
				return
			}
			if key == "date_from" {
				filter.From = &date
			} else {
				date = date.AddDate(0, 0, 1)
				filter.To = &date
			}
		}
	}
	if filter.From != nil && filter.To != nil && !filter.From.Before(*filter.To) {
		handlers.ErrorEnvelope(c, 422, "VALIDATION_ERROR", "Invalid date range")
		return
	}
	items, total, err := h.videos.ListCMS(c.Request.Context(), filter)
	if err != nil {
		handlers.ErrorEnvelope(c, 500, "INTERNAL", "Unable to list videos")
		return
	}
	out := make([]gin.H, 0, len(items))
	for i := range items {
		out = append(out, toVideoCMS(&items[i], h.storage))
	}
	c.JSON(http.StatusOK, gin.H{"items": out, "total": total, "page": page})
}

func (h *VideoHandlers) Get(c *gin.Context) {
	id := c.Param("id")
	v, err := h.videos.Get(c.Request.Context(), id)
	if err != nil {
		handlers.ErrorEnvelope(c, http.StatusNotFound, "VIDEO_NOT_FOUND", "Video not found")
		return
	}
	result := toVideoDetailCMS(v, h.storage)
	result["playback_url"] = nil
	if v.Status != domain.VideoDeleted && v.RawFilePath != "" {
		url, err := h.storage.GetPresigned(c.Request.Context(), "raw-videos", v.RawFilePath, time.Hour)
		if err != nil {
			handlers.ErrorEnvelope(c, 503, "STORAGE_UNAVAILABLE", "Original video unavailable")
			return
		}
		result["playback_url"] = url
	}
	c.JSON(http.StatusOK, result)
}

func (h *VideoHandlers) Delete(c *gin.Context) {
	id := c.Param("id")
	ctx := c.Request.Context()
	video, err := h.videos.Get(ctx, id)
	if err != nil {
		handlers.ErrorEnvelope(c, 404, "VIDEO_NOT_FOUND", "Video not found")
		return
	}
	if h.jobs != nil {
		if job, err := h.jobs.GetByVideo(ctx, id); err == nil && (job.Status == domain.JobRunning || job.Status == domain.JobPending) {
			handlers.ErrorEnvelope(c, 409, "JOB_ACTIVE", "Wait for the active job before deleting")
			return
		}
	}
	clips, err := h.clips.List(ctx, &id, nil)
	if err != nil {
		handlers.InternalError(c, 500, "INTERNAL", "Internal server error", err)
		return
	}
	for _, clip := range clips {
		if clip.Status == domain.ClipProcessing {
			handlers.ErrorEnvelope(c, 409, "CLIP_PROCESSING", "Wait for clip processing before deleting")
			return
		}
	}
	if err := h.vecs.DeleteFrames(ctx, id); err != nil {
		handlers.InternalError(c, 503, "SERVICE_UNAVAILABLE", "Vector cleanup failed; retry deletion", err)
		return
	}
	if err := h.clips.HideByVideo(ctx, id); err != nil {
		handlers.InternalError(c, 500, "INTERNAL", "Internal server error", err)
		return
	}
	// All operations are idempotent. Keep the row retryable if a storage deletion fails.
	cleanup := func() error {
		if video.RawFilePath != "" {
			key := strings.TrimPrefix(video.RawFilePath, "raw-videos/")
			if err := h.storage.Delete(ctx, "raw-videos", key); err != nil {
				return err
			}
		}
		if err := h.storage.Delete(ctx, "raw-videos", "audio/"+id+".wav"); err != nil {
			return err
		}
		if err := h.storage.DeletePrefix(ctx, "thumbnails", id+"/"); err != nil {
			return err
		}
		for _, clip := range clips {
			if clip.ClipFilePath != nil && *clip.ClipFilePath != "" {
				if err := h.storage.Delete(ctx, "clips", strings.TrimPrefix(*clip.ClipFilePath, "clips/")); err != nil {
					return err
				}
			}
		}
		if err := h.analyses.Delete(ctx, id); err != nil {
			return err
		}
		if err := h.subs.Delete(ctx, id); err != nil {
			return err
		}
		return nil
	}
	if err := cleanup(); err != nil {
		handlers.InternalError(c, 503, "SERVICE_UNAVAILABLE", "Storage cleanup failed; retry deletion", err)
		return
	}
	if video.Status != domain.VideoDeleted {
		if err := h.videos.SoftDelete(ctx, id); err != nil {
			handlers.InternalError(c, 500, "INTERNAL", "Internal server error", err)
			return
		}
	}
	if h.cache != nil {
		_ = h.cache.Delete(ctx, "subs:"+id)
		_ = h.cache.Set(ctx, "feed:revision", newID(), 24*time.Hour)
	}
	c.Status(http.StatusNoContent)
}

func (h *VideoHandlers) GetAnalysis(c *gin.Context) {
	id := c.Param("id")
	if _, err := h.videos.Get(c.Request.Context(), id); err != nil {
		handlers.ErrorEnvelope(c, http.StatusNotFound, "VIDEO_NOT_FOUND", "Video not found")
		return
	}
	a, err := h.analyses.Get(c.Request.Context(), id)
	if err != nil && !errors.Is(err, domain.ErrNotFound) {
		handlers.ErrorEnvelope(c, 500, "INTERNAL", "Unable to read analysis")
		return
	}
	if a == nil {
		c.JSON(http.StatusOK, gin.H{
			"timeline_scores": []gin.H{}, "ai_generated_clips": []gin.H{}, "clip_threshold": nil,
			"category_suggestion": nil, "summary": nil, "summary_status": nil,
			"suggested_title": nil, "key_moments": []gin.H{}, "hashtags": []string{}, "proposal_decisions": []domain.ProposalDecision{},
		})
		return
	}
	scores := make([]gin.H, 0, len(a.TimelineScores))
	for _, s := range a.TimelineScores {
		scores = append(scores, gin.H{"second": s.Second, "score": s.Score})
	}
	clips := make([]gin.H, 0, len(a.AIClips))
	for _, cl := range a.AIClips {
		clips = append(clips, gin.H{"start_time": cl.StartTime, "end_time": cl.EndTime, "average_score": cl.AverageScore, "reason": cl.Reason})
	}
	hs := a.Hashtags
	if hs == nil {
		hs = []string{}
	}
	result := gin.H{
		"timeline_scores": scores, "ai_generated_clips": clips, "clip_threshold": a.ClipThreshold,
		"category_suggestion": a.CategorySuggestion, "summary": a.Summary, "summary_status": a.SummaryStatus,
		"suggested_title": a.SuggestedTitle, "key_moments": append([]domain.KeyMoment{}, a.KeyMoments...), "hashtags": hs, "proposal_decisions": append([]domain.ProposalDecision{}, a.ProposalDecisions...),
		"digest_genre": digestGenre(a.DigestGenre), "summary_matches_moments": summaryMatchesMoments(a),
	}
	if a.CategoryMatch != nil {
		result["category_match"] = a.CategoryMatch
	}
	c.JSON(http.StatusOK, result)
}

func (h *VideoHandlers) RegenerateSummary(c *gin.Context) {
	id := c.Param("id")
	ctx := c.Request.Context()
	video, ok := h.editableVideo(c)
	if !ok {
		return
	}
	sub, err := h.subs.Get(ctx, id)
	if err != nil {
		handlers.ErrorEnvelope(c, http.StatusNotFound, "VIDEO_NOT_FOUND", "Video not found")
		return
	}
	a, err := h.analyses.Get(ctx, id)
	if err != nil && !errors.Is(err, domain.ErrNotFound) {
		handlers.ErrorEnvelope(c, 500, "INTERNAL", "Unable to read analysis")
		return
	}
	if a == nil || err != nil {
		a = &domain.VideoAnalysis{}
	}
	genre := domain.ResolveGenre(video.CategoryName, a.CategorySuggestion)
	d, err := domain.BuildDigest(genre, sub.FullTranscript, sub.Segments, a.AIClips,
		func(text string, maxTokens int) (*domain.SummaryResult, error) { return h.ai.Summarize(ctx, text, maxTokens) })
	if err != nil {
		handlers.InternalError(c, http.StatusServiceUnavailable, "AI_UNAVAILABLE", "AI service unavailable", err)
		return
	}
	switch {
	case d.Summary != "" || len(d.Moments) > 0: // football drafts are moments only until an editor confirms them
	case genre == domain.GenreMatch:
		handlers.ErrorEnvelope(c, 422, "NO_AI_HIGHLIGHTS", "No AI highlight segments to build match moments")
		return
	case !domain.Summarizable(domain.QualityTranscript(sub.FullTranscript, sub.Segments)):
		handlers.ErrorEnvelope(c, 422, "TRANSCRIPT_INSUFFICIENT", "Subtitles need at least 20 words and 70% Vietnamese syllables to summarize")
		return
	default: // subtitles are fine, but no AI line survived the truth checks
		handlers.ErrorEnvelope(c, 422, "SUMMARY_UNAVAILABLE", "No trustworthy AI summary line")
		return
	}
	if err := h.analyses.SetDigest(ctx, id, genre, d.Summary, "draft", d.Moments); err != nil {
		handlers.ErrorEnvelope(c, 500, "INTERNAL", "Unable to save AI draft")
		return
	}
	c.JSON(http.StatusOK, gin.H{"summary": d.Summary, "suggested_title": d.Title, "key_moments": append([]domain.KeyMoment{}, d.Moments...), "digest_genre": genre})
}

// summaryMatchesMoments: match/news only — false once the summary no longer says what the kept moments say (hand-edited).
func summaryMatchesMoments(a *domain.VideoAnalysis) any {
	if !rebuildable(a.DigestGenre) {
		return nil
	}
	summary := ""
	if a.Summary != nil {
		summary = *a.Summary
	}
	if a.DigestGenre == domain.GenreMatch && len(a.KeyMoments) == 0 && domain.IsQuoteSummary(summary) {
		return nil // INT-73 quote draft: no moments to compare with
	}
	return summary == domain.RenderSummary(a.DigestGenre, a.KeyMoments)
}

func rebuildable(g domain.Genre) bool { return g == domain.GenreMatch || g == domain.GenreNews }

func digestGenre(g domain.Genre) any {
	if g == "" {
		return nil // drafted before INT-67
	}
	return g
}

func (h *VideoHandlers) SetCategory(c *gin.Context) {
	id := c.Param("id")
	_, ok := h.editableVideo(c)
	if !ok {
		return
	}
	var req struct {
		CategoryID string `json:"category_id" binding:"required"`
	}
	if err := c.ShouldBindJSON(&req); err != nil {
		handlers.ErrorEnvelope(c, http.StatusUnprocessableEntity, "VALIDATION_ERROR", "Invalid request body")
		return
	}
	if err := h.videos.SetCategory(c.Request.Context(), id, req.CategoryID); err != nil {
		if errors.Is(err, domain.ErrVideoNotFound) {
			handlers.ErrorEnvelope(c, 404, "VIDEO_NOT_FOUND", "Video not found")
		} else if errors.Is(err, domain.ErrCategoryNotFound) {
			handlers.ErrorEnvelope(c, 404, "CATEGORY_NOT_FOUND", "Category not found")
		} else {
			handlers.ErrorEnvelope(c, 500, "INTERNAL", "Unable to save category")
		}
		return
	}
	if h.cache != nil {
		_ = h.cache.Set(c.Request.Context(), "feed:revision", newID(), 24*time.Hour)
	}
	c.Status(http.StatusOK)
}

func (h *VideoHandlers) SetSummary(c *gin.Context) {
	id := c.Param("id")
	_, ok := h.editableVideo(c)
	if !ok {
		return
	}
	var req struct {
		Summary *string `json:"summary" binding:"required"`
		// INT-67: keep stored moments by timestamp (drop the rest), optionally confirming a football label.
		KeyMoments *[]struct {
			Timestamp *float64 `json:"timestamp"`
			Label     *string  `json:"label"`
		} `json:"key_moments"`
		RebuildSummary bool `json:"rebuild_summary"` // match/news: summary = RenderSummary(kept moments), even if hand-edited
	}
	if err := c.ShouldBindJSON(&req); err != nil {
		handlers.ErrorEnvelope(c, http.StatusUnprocessableEntity, "VALIDATION_ERROR", "Invalid request body")
		return
	}
	if req.KeyMoments != nil || req.RebuildSummary {
		a, err := h.analyses.Get(c.Request.Context(), id)
		if err != nil && !errors.Is(err, domain.ErrNotFound) {
			handlers.ErrorEnvelope(c, 500, "INTERNAL", "Unable to read analysis")
			return
		}
		if a == nil || err != nil {
			a = &domain.VideoAnalysis{}
		}
		if req.RebuildSummary && !rebuildable(a.DigestGenre) {
			handlers.ErrorEnvelope(c, http.StatusUnprocessableEntity, "VALIDATION_ERROR", "rebuild_summary is only for match/news drafts")
			return
		}
		moments := a.KeyMoments
		if req.KeyMoments != nil {
			picks := make([]domain.MomentPick, 0, len(*req.KeyMoments))
			for _, k := range *req.KeyMoments {
				if k.Timestamp == nil {
					handlers.ErrorEnvelope(c, http.StatusUnprocessableEntity, "VALIDATION_ERROR", "key_moments need a timestamp")
					return
				}
				picks = append(picks, domain.MomentPick{Timestamp: *k.Timestamp, Label: k.Label})
			}
			if moments, err = domain.EditMoments(a.DigestGenre, a.KeyMoments, picks); err != nil {
				handlers.ErrorEnvelope(c, http.StatusUnprocessableEntity, "VALIDATION_ERROR", "key_moments may only keep stored moments, with an allowed label on football moments")
				return
			}
		}
		stored := ""
		if a.Summary != nil {
			stored = *a.Summary
		}
		summary := *req.Summary
		// Asked to, or the editor did not touch a server-built summary: rebuild it from the kept moments.
		// Otherwise hand-written text is kept (the CMS flags it via summary_matches_moments).
		if req.RebuildSummary || (summary == stored && stored == domain.RenderSummary(a.DigestGenre, a.KeyMoments)) {
			summary = domain.RenderSummary(a.DigestGenre, moments)
		}
		if err := h.analyses.SetDigest(c.Request.Context(), id, a.DigestGenre, summary, "draft", moments); err != nil {
			handlers.ErrorEnvelope(c, 500, "INTERNAL", "Unable to save summary")
			return
		}
		c.Status(http.StatusOK)
		return
	}
	if err := h.analyses.SetSummary(c.Request.Context(), id, *req.Summary, "draft"); err != nil {
		handlers.ErrorEnvelope(c, 500, "INTERNAL", "Unable to save summary")
		return
	}
	c.Status(http.StatusOK)
}

func (h *VideoHandlers) ApproveSummary(c *gin.Context) {
	id := c.Param("id")
	_, ok := h.editableVideo(c)
	if !ok {
		return
	}
	a, err := h.analyses.Get(c.Request.Context(), id)
	if errors.Is(err, domain.ErrNotFound) {
		handlers.ErrorEnvelope(c, http.StatusNotFound, "VIDEO_NOT_FOUND", "Video not found")
		return
	}
	if err != nil {
		handlers.ErrorEnvelope(c, 500, "INTERNAL", "Unable to read summary")
		return
	}
	if a.DigestGenre == domain.GenreMatch {
		for _, k := range a.KeyMoments {
			if !k.Confirmed { // football labels are AI suggestions until an editor confirms each one
				handlers.ErrorEnvelope(c, http.StatusUnprocessableEntity, "MOMENTS_UNCONFIRMED", "Confirm or remove every key moment before approving")
				return
			}
		}
	}
	if a.Summary == nil || strings.TrimSpace(*a.Summary) == "" {
		handlers.ErrorEnvelope(c, http.StatusUnprocessableEntity, "SUMMARY_UNAVAILABLE", "No summary to approve")
		return
	}
	// Approve exactly what was checked: any summary/moment write since the read bumped digest_version.
	approvedNow, err := h.analyses.Approve(c.Request.Context(), id, a.DigestVersion)
	if err != nil {
		handlers.ErrorEnvelope(c, 500, "INTERNAL", "Unable to approve summary")
		return
	}
	if !approvedNow {
		handlers.ErrorEnvelope(c, http.StatusConflict, "SUMMARY_CHANGED", "Draft changed since it was checked; reload before approving")
		return
	}
	c.Status(http.StatusOK)
}

func (h *VideoHandlers) UpdateSubtitles(c *gin.Context) {
	id := c.Param("id")
	video, ok := h.editableVideo(c)
	if !ok {
		return
	}
	var req struct {
		Segments []domain.Segment `json:"segments" binding:"required"`
	}
	if err := c.ShouldBindJSON(&req); err != nil {
		handlers.ErrorEnvelope(c, http.StatusUnprocessableEntity, "VALIDATION_ERROR", "Invalid request body")
		return
	}
	seen := map[int]bool{}
	for _, segment := range req.Segments {
		if segment.SegmentIndex < 0 || seen[segment.SegmentIndex] || math.IsNaN(segment.StartTime) || math.IsNaN(segment.EndTime) || segment.StartTime < 0 || segment.EndTime <= segment.StartTime || segment.EndTime > video.DurationSeconds+0.1 || segment.Confidence < 0 || segment.Confidence > 1 {
			handlers.ErrorEnvelope(c, 422, "VALIDATION_ERROR", "Invalid subtitle index, timing or confidence")
			return
		}
		seen[segment.SegmentIndex] = true
	}
	// AI-API v3.6: the editor payload carries no draft (json:"-"); a line saved with unchanged time and text keeps its acoustic draft,
	// so quality is still judged on machine evidence; edited lines are judged on what the editor typed.
	if old, err := h.subs.Get(c.Request.Context(), id); err == nil {
		type line struct {
			start float64
			text  string
		}
		drafts := map[line]string{}
		for _, s := range old.Segments {
			drafts[line{s.StartTime, s.Text}] = s.DraftText
		}
		for i := range req.Segments {
			req.Segments[i].DraftText = drafts[line{req.Segments[i].StartTime, req.Segments[i].Text}]
		}
	}
	if err := h.subs.UpdateSegments(c.Request.Context(), id, req.Segments); err != nil {
		if errors.Is(err, domain.ErrNotFound) {
			handlers.ErrorEnvelope(c, 404, "VIDEO_NOT_FOUND", "Subtitles not found")
		} else {
			handlers.ErrorEnvelope(c, 500, "INTERNAL", "Unable to save subtitles")
		}
		return
	}
	if h.cache != nil {
		_ = h.cache.Delete(c.Request.Context(), "subs:"+id)
	}
	c.Status(http.StatusOK)
}

func toVideoCMS(v *domain.Video, storage ports.ObjectStorage) gin.H {
	result := gin.H{
		"id": v.ID, "title": v.Title, "description": v.Description,
		"thumbnail_url": handlers.ThumbnailURL(handlers.VideoThumbnailReference(v), storage), "duration_seconds": v.DurationSeconds,
		"editorial_priority": editorialPriority(v.EditorialPriority), "uploaded_by": v.UploadedBy, "uploaded_by_name": v.UploadedByName,
		"status": string(v.Status), "created_at": v.CreatedAt.UTC().Format(time.RFC3339),
	}
	if v.CategoryID != nil {
		category := gin.H{"id": *v.CategoryID}
		if v.CategoryName != nil {
			category["name"] = *v.CategoryName
		}
		result["category"] = category
	}
	if v.CategoryAssignedAt != nil {
		result["category_assigned_at"] = v.CategoryAssignedAt.UTC().Format(time.RFC3339)
	}
	return result
}
func toJobCMS(j *domain.ProcessingJob) gin.H {
	if j == nil {
		return gin.H{}
	}
	result := gin.H{"id": j.ID, "video_id": j.VideoID, "status": string(j.Status), "current_stage": j.CurrentStage, "progress": j.Progress, "error_log": j.ErrorLog, "updated_at": j.UpdatedAt.UTC().Format(time.RFC3339), "skipped_stages": append([]string{}, j.SkippedStages...)}
	if j.ProcessingOptions != nil {
		result["processing_options"] = j.ProcessingOptions
	}
	return result
}
func strPtr(s string) *string { return &s }
func newID() string {
	// short random hex (avoid import crypto/rand in cms pkg circular)
	return strconv.FormatInt(time.Now().UnixNano(), 36)
}

func editorialPriority(value string) string {
	if value == "" {
		return "normal"
	}
	return value
}

func (h *VideoHandlers) WithSettings(settings ports.SettingsRepository) *VideoHandlers {
	h.settings = settings
	return h
}

func (h *VideoHandlers) editableVideo(c *gin.Context) (*domain.Video, bool) {
	v, err := h.videos.GetProcessed(c.Request.Context(), c.Param("id"))
	if errors.Is(err, domain.ErrVideoNotFound) {
		handlers.ErrorEnvelope(c, 404, "VIDEO_NOT_FOUND", "Processed video not found")
		return nil, false
	}
	if err != nil {
		handlers.ErrorEnvelope(c, 500, "INTERNAL", "Unable to read video")
		return nil, false
	}
	return v, true
}
