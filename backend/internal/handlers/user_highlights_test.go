package handlers

import (
	"context"
	"encoding/json"
	"net/http/httptest"
	"strings"
	"testing"
	"time"

	"github.com/gin-gonic/gin"

	"traning_ai/backend/internal/domain"
	"traning_ai/backend/internal/mocks"
	"traning_ai/backend/internal/userhighlight"
)

type uploaderFake struct{ storage *mocks.ObjectStorageMem }

func (u uploaderFake) PresignUpload(_ context.Context, bucket, key string, maxBytes int64, _ time.Duration) (string, map[string]string, error) {
	return "https://minio.local/" + bucket, map[string]string{"key": key}, nil
}
func (u uploaderFake) ObjectSize(ctx context.Context, bucket, key string) (int64, error) {
	r, err := u.storage.GetObject(ctx, bucket, key)
	if err != nil {
		return 0, domain.ErrNotFound
	}
	defer r.Close()
	return int64(len(u.storage.Objs[bucket+"/"+key])), nil
}

type highlightRig struct {
	svc     *userhighlight.Service
	storage *mocks.ObjectStorageMem
	bus     *mocks.EventBusMem
	videos  *mocks.VideoRepoMem
	jobs    *mocks.JobRepoMem
	clips   *mocks.ClipRepoMem
	router  func(user string) *gin.Engine
}

func newHighlightRig() *highlightRig {
	jobs, storage, bus := mocks.NewJobRepoMem(), mocks.NewObjectStorageMem(), mocks.NewEventBusMem()
	rig := &highlightRig{storage: storage, bus: bus, videos: mocks.NewVideoRepoMem(), jobs: jobs, clips: mocks.NewClipRepoMem()}
	rig.svc = &userhighlight.Service{Highlights: mocks.NewUserHighlightRepoMem(jobs), Videos: rig.videos, Jobs: jobs, Clips: rig.clips,
		Analyses: mocks.NewAnalysisStoreMem(), Subs: mocks.NewSubtitleStoreMem(), Storage: storage, Bus: bus}
	h := NewUserHighlightHandlers(rig.svc, uploaderFake{storage})
	rig.router = func(user string) *gin.Engine {
		r := gin.New()
		r.Use(func(c *gin.Context) { c.Set("user_id", user) })
		r.GET("/h", h.List)
		r.POST("/h", h.Create)
		r.GET("/h/:id", h.Get)
		r.DELETE("/h/:id", h.Delete)
		r.POST("/h/:id/start", h.Start)
		return r
	}
	return rig
}

func decode(t *testing.T, w *httptest.ResponseRecorder) map[string]any {
	t.Helper()
	var out map[string]any
	if err := json.Unmarshal(w.Body.Bytes(), &out); err != nil {
		t.Fatalf("%d %s: %v", w.Code, w.Body, err)
	}
	return out
}

func errorCode(w *httptest.ResponseRecorder) string {
	var out struct{ Error struct{ Code string } }
	_ = json.Unmarshal(w.Body.Bytes(), &out)
	return out.Error.Code
}

const createBody = `{"title":"Trận chung kết","file_size":1000,"content_type":"video/mp4"}`

func TestUserHighlightFlowFromUploadToReady(t *testing.T) {
	ctx := context.Background()
	rig := newHighlightRig()
	alice := rig.router("usr_alice")

	w := do(alice, "POST", "/h", createBody)
	if w.Code != 201 {
		t.Fatalf("create: %d %s", w.Code, w.Body)
	}
	created := decode(t, w)
	hl := created["highlight"].(map[string]any)
	id := hl["id"].(string)
	if hl["status"] != domain.HighlightAwaitingUpload {
		t.Fatalf("status after create: %v", hl["status"])
	}
	key := created["upload"].(map[string]any)["fields"].(map[string]any)["key"].(string)
	videoID := strings.TrimSuffix(key, ".mp4")
	if v, err := rig.videos.Get(ctx, videoID); err != nil || v.Visibility != domain.VisibilityPrivate || *v.UploadedBy != "usr_alice" {
		t.Fatalf("reserved video: %+v %v", v, err)
	}

	if w := do(alice, "POST", "/h/"+id+"/start", ""); w.Code != 409 || errorCode(w) != "UPLOAD_MISSING" {
		t.Fatalf("start before upload: %d %s", w.Code, w.Body)
	}
	_, _ = rig.storage.PutStream(ctx, "raw-videos", key, strings.NewReader("video-bytes"), 11, "video/mp4")
	if w := do(alice, "POST", "/h/"+id+"/start", ""); w.Code != 202 || decode(t, w)["status"] != domain.HighlightProcessing {
		t.Fatalf("start: %d %s", w.Code, w.Body)
	}
	job, err := rig.jobs.GetByVideo(ctx, videoID)
	if err != nil || job.ProcessingOptions == nil || !job.ProcessingOptions.PrivateHighlight || job.ProcessingOptions.AutoSubtitleEnabled {
		t.Fatalf("job options: %+v %v", job, err)
	}
	if n := len(rig.bus.Events); n != 1 || rig.bus.Events[0].Topic != "video.uploaded" {
		t.Fatalf("events: %+v", rig.bus.Events)
	}
	if w := do(alice, "POST", "/h/"+id+"/start", ""); w.Code != 202 || len(rig.bus.Events) != 1 {
		t.Fatalf("second start must be idempotent: %d events=%d", w.Code, len(rig.bus.Events))
	}
	if w := do(alice, "DELETE", "/h/"+id, ""); w.Code != 409 || errorCode(w) != "HIGHLIGHT_PROCESSING" {
		t.Fatalf("delete while processing: %d %s", w.Code, w.Body)
	}

	// pipeline finished: AI proposals stored, video processed → compile hook.
	_ = rig.videos.SetMediaMetadata(ctx, videoID, 600, nil, nil, nil)
	_ = rig.videos.SetStatus(ctx, videoID, domain.VideoProcessed)
	_ = rig.jobs.SetStatus(ctx, job.ID, domain.JobCompleted, false, true)
	_ = rig.svc.Analyses.Put(ctx, videoID, nil, []domain.AIClip{{StartTime: 10, EndTime: 150, AverageScore: 90}, {StartTime: 300, EndTime: 400, AverageScore: 80}}, nil, nil)
	if err := rig.svc.Compile(ctx, videoID); err != nil {
		t.Fatal(err)
	}
	clips, _ := rig.clips.List(ctx, &videoID, nil)
	if len(clips) != 1 || clips[0].EndTime != 140 || *clips[0].CreatedBy != "usr_alice" || rig.bus.Events[len(rig.bus.Events)-1].Topic != "clip.cut.requested" {
		t.Fatalf("compiled clip (only the 140 s best segment fits 180 s): %+v", clips)
	}
	if got := decode(t, do(alice, "GET", "/h/"+id, "")); got["status"] != domain.HighlightCompiling {
		t.Fatalf("while cutting: %v", got)
	}
	_ = rig.clips.SetFilePath(ctx, clips[0].ID, "clips/clips/"+clips[0].ID+".mp4")
	_ = rig.clips.SetStatus(ctx, clips[0].ID, domain.ClipDraft)
	ready := decode(t, do(alice, "GET", "/h/"+id, ""))
	if ready["status"] != domain.HighlightReady || ready["playback_url"] == nil || ready["highlight_seconds"].(float64) != 140 {
		t.Fatalf("ready: %v", ready)
	}

	// another user can neither see nor touch it; the private video never reaches public reads or the CMS.
	bob := rig.router("usr_bob")
	if w := do(bob, "GET", "/h/"+id, ""); w.Code != 404 || errorCode(w) != "HIGHLIGHT_NOT_FOUND" {
		t.Fatalf("other user get: %d", w.Code)
	}
	if w := do(bob, "DELETE", "/h/"+id, ""); w.Code != 404 {
		t.Fatalf("other user delete: %d", w.Code)
	}
	if items := decode(t, do(bob, "GET", "/h", ""))["items"].([]any); len(items) != 0 {
		t.Fatalf("other user list: %v", items)
	}
	if _, err := rig.videos.GetProcessed(ctx, videoID); err == nil {
		t.Fatal("private video readable through the public lookup")
	}
	processed := string(domain.VideoProcessed)
	public, _, _ := rig.videos.List(ctx, &processed, 1, 100)
	cms, _, _ := rig.videos.ListCMS(ctx, domain.CMSVideoFilter{Page: 1, Size: 100})
	page, _, _ := rig.videos.ListPublicPage(ctx, "", "newest", "", 50)
	if len(public)+len(cms)+len(page) != 0 {
		t.Fatalf("private video listed: public=%d cms=%d page=%d", len(public), len(cms), len(page))
	}

	if w := do(alice, "DELETE", "/h/"+id, ""); w.Code != 204 {
		t.Fatalf("delete: %d %s", w.Code, w.Body)
	}
	if len(rig.storage.Objs) != 0 {
		t.Fatalf("objects left after delete: %v", rig.storage.Objs)
	}
	if v, _ := rig.videos.Get(ctx, videoID); v.Status != domain.VideoDeleted {
		t.Fatalf("video after delete: %s", v.Status)
	}
	if w := do(alice, "GET", "/h/"+id, ""); w.Code != 404 {
		t.Fatalf("deleted highlight still readable: %d", w.Code)
	}
}

func TestUserHighlightCreateValidationQuotaAndQueue(t *testing.T) {
	rig := newHighlightRig()
	alice := rig.router("usr_alice")
	for body, want := range map[string]string{
		`{"title":"  ","file_size":10,"content_type":"video/mp4"}`:                               "VALIDATION_ERROR",
		`{"title":"x","file_size":0,"content_type":"video/mp4"}`:                                 "VALIDATION_ERROR",
		`{"title":"x","file_size":10,"content_type":"image/png"}`:                                "VIDEO_UNSUPPORTED",
		`{"title":"x","file_size":524288001,"content_type":"video/mp4"}`:                         "PAYLOAD_TOO_LARGE",
		`{"title":"` + strings.Repeat("á", 121) + `","file_size":10,"content_type":"video/mp4"}`: "VALIDATION_ERROR",
	} {
		if w := do(alice, "POST", "/h", body); errorCode(w) != want {
			t.Errorf("%.50s: %d %s, want %s", body, w.Code, w.Body, want)
		}
	}
	for i := 0; i < domain.UserHighlightDailyQuota; i++ {
		if w := do(alice, "POST", "/h", createBody); w.Code != 201 {
			t.Fatalf("create %d: %d", i, w.Code)
		}
	}
	if w := do(alice, "POST", "/h", createBody); w.Code != 429 || errorCode(w) != "HIGHLIGHT_QUOTA_EXCEEDED" {
		t.Fatalf("quota: %d %s", w.Code, w.Body)
	}
	// deleting does not refill the quota
	items := decode(t, do(alice, "GET", "/h", ""))["items"].([]any)
	if w := do(alice, "DELETE", "/h/"+items[0].(map[string]any)["id"].(string), ""); w.Code != 204 {
		t.Fatalf("delete awaiting upload: %d", w.Code)
	}
	if w := do(alice, "POST", "/h", createBody); w.Code != 429 {
		t.Fatalf("quota refilled by delete: %d", w.Code)
	}

	// queue: other users' unfinished private jobs fill the shared queue
	ctx := context.Background()
	for i := 0; i < domain.UserHighlightQueueLimit; i++ {
		vid := "vid_q" + string(rune('a'+i))
		_ = rig.svc.Highlights.Create(ctx, &domain.UserHighlight{ID: "uhl_q" + vid, UserID: "usr_other", VideoID: vid, CreatedAt: time.Now(), ExpiresAt: time.Now().Add(time.Hour)})
		_, _ = rig.jobs.Create(ctx, vid)
	}
	if w := do(rig.router("usr_carol"), "POST", "/h", createBody); w.Code != 429 || errorCode(w) != "HIGHLIGHT_QUEUE_FULL" {
		t.Fatalf("queue full: %d %s", w.Code, w.Body)
	}
}

func TestUserHighlightCompileWithoutSegmentsAndSweep(t *testing.T) {
	ctx := context.Background()
	rig := newHighlightRig()
	past := time.Now().Add(-8 * 24 * time.Hour)
	_ = rig.videos.Create(ctx, &domain.Video{ID: "vid_old", Title: "old", RawFilePath: "raw-videos/vid_old.mp4", Status: domain.VideoProcessed, Visibility: domain.VisibilityPrivate, DurationSeconds: 60})
	_, _ = rig.storage.PutStream(ctx, "raw-videos", "vid_old.mp4", strings.NewReader("x"), 1, "video/mp4")
	_ = rig.svc.Highlights.Create(ctx, &domain.UserHighlight{ID: "uhl_old", UserID: "usr_a", VideoID: "vid_old", CreatedAt: past, ExpiresAt: past.Add(domain.UserHighlightRetention)})
	_ = rig.svc.Analyses.Put(ctx, "vid_old", nil, nil, nil, nil)
	if err := rig.svc.Compile(ctx, "vid_old"); err != nil {
		t.Fatal(err)
	}
	if h, _ := rig.svc.Highlights.Get(ctx, "uhl_old", "usr_a"); h.ErrorCode == nil || *h.ErrorCode != "NO_AI_HIGHLIGHTS" {
		t.Fatalf("no segments: %+v", h)
	}
	rig.svc.Sweep(ctx, time.Now())
	if _, err := rig.svc.Highlights.Get(ctx, "uhl_old", "usr_a"); err == nil || len(rig.storage.Objs) != 0 {
		t.Fatalf("expired highlight not purged: err=%v objs=%v", err, rig.storage.Objs)
	}
}

// INT-69: a single 7 s AI moment is topped up to >= 60 s from the per-second scores.
func TestUserHighlightCompileFillsShortHighlight(t *testing.T) {
	ctx := context.Background()
	rig := newHighlightRig()
	_ = rig.videos.Create(ctx, &domain.Video{ID: "vid_short", Title: "short", RawFilePath: "raw-videos/vid_short.mp4", Status: domain.VideoProcessed, Visibility: domain.VisibilityPrivate, DurationSeconds: 300})
	_ = rig.svc.Highlights.Create(ctx, &domain.UserHighlight{ID: "uhl_short", UserID: "usr_a", VideoID: "vid_short", CreatedAt: time.Now(), ExpiresAt: time.Now().Add(time.Hour)})
	scores := make([]domain.SecondScore, 300)
	for i := range scores {
		scores[i] = domain.SecondScore{Second: i, Score: float64(i % 37)}
	}
	_ = rig.svc.Analyses.Put(ctx, "vid_short", scores, []domain.AIClip{{StartTime: 174, EndTime: 181, AverageScore: 57}}, nil, nil)
	if err := rig.svc.Compile(ctx, "vid_short"); err != nil {
		t.Fatal(err)
	}
	vid := "vid_short"
	clips, _ := rig.clips.List(ctx, &vid, nil)
	if len(clips) != 1 || clips[0].EndTime < 60 || clips[0].EndTime > 70 || !domain.ValidSourceSegments(clips[0].SourceSegments, 300) {
		t.Fatalf("short highlight not topped up: %+v", clips)
	}
	kept := false
	for _, s := range clips[0].SourceSegments {
		kept = kept || (s.StartTime <= 174 && s.EndTime >= 181)
	}
	if !kept {
		t.Fatalf("AI moment lost: %v", clips[0].SourceSegments)
	}
}
