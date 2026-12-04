package orchestrator

import (
	"context"
	"testing"

	"traning_ai/backend/internal/domain"
	"traning_ai/backend/internal/mocks"
)

// Match videos get moments from highlight clips even when the whole transcript fails the summary gate.
func TestDoSummaryMatchSkipsTranscriptGate(t *testing.T) {
	ctx := context.Background()
	videos, analysis, subs := mocks.NewVideoRepoMem(), mocks.NewAnalysisStoreMem(), mocks.NewSubtitleStoreMem()
	_ = videos.Create(ctx, &domain.Video{ID: "vid_m", Status: domain.VideoProcessing})
	_ = subs.Put(ctx, "vid_m", "vi", "qwz", []domain.Segment{{StartTime: 0, EndTime: 1, Text: "qwz", Confidence: 0.2}})
	vit := "bong_da"
	_ = analysis.Put(ctx, "vid_m", nil, []domain.AIClip{{StartTime: 75, EndTime: 80, AverageScore: 90}}, &vit, nil)
	r := New(videos, mocks.NewJobRepoMem(), analysis, subs, &mocks.AIClientMem{}, mocks.NewEventBusMem())
	if err := r.doSummary(ctx, "vid_m"); err != nil {
		t.Fatal(err)
	}
	a, _ := analysis.Get(ctx, "vid_m")
	// AI suggestion only: no confirmed label, so no summary yet; the genre is stored for the CMS save.
	if *a.Summary != "" || *a.SummaryStatus != "draft" || a.DigestGenre != domain.GenreMatch || len(a.KeyMoments) != 1 ||
		a.KeyMoments[0] != (domain.KeyMoment{Timestamp: 75, Text: "Tình huống nổi bật", SuggestedLabel: "Tình huống nổi bật"}) {
		t.Fatalf("%+v", a)
	}
}

// General genre with nothing summarizable saves no moments (same as CMS regenerate's 422).
func TestDoSummaryEmptyGeneralSavesNoMoments(t *testing.T) {
	ctx := context.Background()
	videos, analysis, subs := mocks.NewVideoRepoMem(), mocks.NewAnalysisStoreMem(), mocks.NewSubtitleStoreMem()
	_ = videos.Create(ctx, &domain.Video{ID: "vid_g", Status: domain.VideoProcessing})
	_ = subs.Put(ctx, "vid_g", "vi", "qwz", []domain.Segment{{StartTime: 0, EndTime: 1, Text: "qwz", Confidence: 0.9}})
	vit := "ca_nhac"
	_ = analysis.Put(ctx, "vid_g", nil, []domain.AIClip{{StartTime: 0, EndTime: 5, AverageScore: 90}}, &vit, nil)
	_ = analysis.SetDigest(ctx, "vid_g", domain.GenreGeneral, "", "draft", []domain.KeyMoment{{Timestamp: 1, Text: "cũ"}})
	r := New(videos, mocks.NewJobRepoMem(), analysis, subs, &mocks.AIClientMem{}, mocks.NewEventBusMem())
	if err := r.doSummary(ctx, "vid_g"); err != nil {
		t.Fatal(err)
	}
	if a, _ := analysis.Get(ctx, "vid_g"); *a.Summary != "" || len(a.KeyMoments) != 0 {
		t.Fatalf("%+v", a)
	}
}
