package handlers

import (
	"context"
	"encoding/json"
	"net/http/httptest"
	"testing"

	"github.com/gin-gonic/gin"
	"traning_ai/backend/internal/domain"
	"traning_ai/backend/internal/mocks"
)

func TestPublicAnalysisShowsMomentsOnlyAfterApproval(t *testing.T) {
	ctx := context.Background()
	videos, analysis := mocks.NewVideoRepoMem(), mocks.NewAnalysisStoreMem()
	_ = videos.Create(ctx, &domain.Video{ID: "vid_gate", Status: domain.VideoProcessed})
	h := NewContentHandlers(videos, nil, nil, nil, analysis, nil, nil, nil, nil)
	r := gin.New()
	r.GET("/videos/:id/analysis", h.GetVideoAnalysis)
	get := func() (out struct {
		Summary    *string            `json:"summary"`
		KeyMoments []domain.KeyMoment `json:"key_moments"`
	}) {
		w := httptest.NewRecorder()
		r.ServeHTTP(w, httptest.NewRequest("GET", "/videos/vid_gate/analysis", nil))
		_ = json.Unmarshal(w.Body.Bytes(), &out)
		return out
	}
	_ = analysis.SetDigest(ctx, "vid_gate", domain.GenreMatch, "1 bàn thắng (phút 23).", "draft", []domain.KeyMoment{{Timestamp: 11, Text: "Bàn thắng (phút 23)", Label: "Bàn thắng", SuggestedLabel: "Bàn thắng", Minute: "23", Confirmed: true}})
	if out := get(); out.Summary != nil || out.KeyMoments == nil || len(out.KeyMoments) != 0 {
		t.Fatalf("draft leaked: %+v", out)
	}
	_ = analysis.SetSummary(ctx, "vid_gate", "1 bàn thắng (phút 23).", "approved")
	if out := get(); out.Summary == nil || len(out.KeyMoments) != 1 || out.KeyMoments[0].Timestamp != 11 || out.KeyMoments[0].Label != "Bàn thắng" || out.KeyMoments[0].Minute != "23" ||
		out.KeyMoments[0].SuggestedLabel != "" || out.KeyMoments[0].Confirmed { // public view: no AI suggestion / review state
		t.Fatalf("approved draft hidden: %+v", out)
	}
}
