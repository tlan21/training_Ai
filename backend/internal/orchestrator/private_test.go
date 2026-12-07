package orchestrator

import (
	"context"
	"encoding/json"
	"os"
	"path/filepath"
	"strings"
	"testing"
	"time"

	"traning_ai/backend/internal/domain"
	"traning_ai/backend/internal/mocks"
)

// INT-68: a private upload skips visual indexing, ASR, summary and category suggestion, then calls the compile hook.
func TestPrivateUploadSkipsPublicStagesAndCallsHook(t *testing.T) {
	for _, tc := range []struct {
		name     string
		duration float64
		ok       bool
	}{{"within limit", 8, true}, {"too long", domain.UserHighlightMaxSourceSeconds + 1, false}} {
		t.Run(tc.name, func(t *testing.T) {
			ctx := context.Background()
			videos, jobs, storage := mocks.NewVideoRepoMem(), mocks.NewJobRepoMem(), mocks.NewObjectStorageMem()
			_ = videos.Create(ctx, &domain.Video{ID: "vid_p", Title: "mine", Status: domain.VideoUploaded, Visibility: domain.VisibilityPrivate})
			job, _ := jobs.Create(ctx, "vid_p")
			_ = jobs.SetProcessingOptions(ctx, job.ID, domain.ProcessingOptions{AutoHighlightEnabled: true, PrivateHighlight: true})
			dir := t.TempDir()
			for name, data := range map[string]string{"audio_features.json": `[[1,2]]`, "00000000.jpg": "jpg"} {
				if err := os.WriteFile(filepath.Join(dir, name), []byte(data), 0600); err != nil {
					t.Fatal(err)
				}
			}
			asrCalls := 0
			ai := &mocks.AIClientMem{ASRFn: func(string, string) (*domain.ASRResult, error) { asrCalls++; return &domain.ASRResult{}, nil }}
			r := New(videos, jobs, mocks.NewAnalysisStoreMem(), mocks.NewSubtitleStoreMem(), ai, mocks.NewEventBusMem())
			r.WithStorage(storage, mocks.NewVectorStoreMem())
			r.WithSleep(func(time.Duration) {})
			var hooked []string
			r.WithPrivateDone(func(_ context.Context, id string) error { hooked = append(hooked, id); return nil })
			data, _ := json.Marshal(map[string]any{"video_id": "vid_p", "duration": tc.duration, "keyframes_path": dir, "audio_path": "audio"})
			err := r.HandlePreprocessed(ctx, data)
			stored, _ := jobs.GetByVideo(ctx, "vid_p")
			if !tc.ok {
				if err == nil || stored.Status != domain.JobFailed || stored.ErrorLog == nil || !strings.HasPrefix(*stored.ErrorLog, domain.VideoTooLongPrefix) || len(hooked) != 0 {
					t.Fatalf("too long must fail with %s: err=%v job=%+v hooked=%v", domain.VideoTooLongPrefix, err, stored, hooked)
				}
				return
			}
			if err != nil || stored.Status != domain.JobCompleted {
				t.Fatalf("private job: err=%v job=%+v", err, stored)
			}
			if len(hooked) != 1 || hooked[0] != "vid_p" {
				t.Fatalf("compile hook calls: %v", hooked)
			}
			if asrCalls != 0 {
				t.Fatalf("ASR ran %d times for a private upload", asrCalls)
			}
			for key := range storage.Objs {
				if strings.HasPrefix(key, "thumbnails/") {
					t.Fatalf("private frames were indexed: %s", key)
				}
			}
			if v, _ := videos.Get(ctx, "vid_p"); v.CategoryID != nil || v.Status != domain.VideoProcessed {
				t.Fatalf("private video: %+v", v)
			}
		})
	}
}
