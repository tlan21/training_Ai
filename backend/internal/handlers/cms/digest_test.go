package cms

import (
	"context"
	"encoding/json"
	"net/http/httptest"
	"reflect"
	"strings"
	"testing"

	"github.com/gin-gonic/gin"
	"traning_ai/backend/internal/domain"
	"traning_ai/backend/internal/handlers"
	"traning_ai/backend/internal/mocks"
)

func TestRegenerateSummaryBuildsMatchMoments(t *testing.T) {
	ctx := context.Background()
	videos, analysis, subs := mocks.NewVideoRepoMem(), mocks.NewAnalysisStoreMem(), mocks.NewSubtitleStoreMem()
	vit := "bong_da"
	for _, id := range []string{"vid_match", "vid_noclip"} {
		_ = videos.Create(ctx, &domain.Video{ID: id, Status: domain.VideoProcessed, DurationSeconds: 60})
		_ = subs.Put(ctx, id, "vi", "phút 23 vào lưới", []domain.Segment{{StartTime: 10, EndTime: 12, Text: "phút 23 vào lưới", Confidence: 0.9}})
	}
	_ = analysis.Put(ctx, "vid_match", nil, []domain.AIClip{{StartTime: 11, EndTime: 15, AverageScore: 80}}, &vit, nil)
	_ = analysis.SetDigest(ctx, "vid_match", domain.GenreMatch, "old", "approved", []domain.KeyMoment{{Timestamp: 1, Text: "cũ", Label: "Bàn thắng", Confirmed: true}})
	_ = analysis.Put(ctx, "vid_noclip", nil, nil, &vit, nil)
	ai := &mocks.AIClientMem{SummarizeFn: func(string, int) (*domain.SummaryResult, error) {
		t.Fatal("match must not call MiniGPT")
		return nil, nil
	}}
	h := NewVideoHandlers(videos, nil, analysis, subs, nil, nil, nil, nil, ai, nil)
	r := gin.New()
	r.POST("/videos/:id/regenerate", h.RegenerateSummary)

	w := httptest.NewRecorder()
	r.ServeHTTP(w, httptest.NewRequest("POST", "/videos/vid_match/regenerate", nil))
	var out struct {
		Summary     string             `json:"summary"`
		KeyMoments  []domain.KeyMoment `json:"key_moments"`
		DigestGenre string             `json:"digest_genre"`
	}
	_ = json.Unmarshal(w.Body.Bytes(), &out)
	// A new AI draft: suggestion only (label "", unconfirmed), no summary until an editor confirms.
	want := domain.KeyMoment{Timestamp: 11, Text: "Bàn thắng (phút 23): phút 23 vào lưới", SuggestedLabel: "Bàn thắng", Minute: "23", Quote: "phút 23 vào lưới"}
	if w.Code != 200 || out.Summary != "" || out.DigestGenre != "match" || len(out.KeyMoments) != 1 || out.KeyMoments[0] != want {
		t.Fatalf("%d %s", w.Code, w.Body)
	}
	a, _ := analysis.Get(ctx, "vid_match")
	if *a.SummaryStatus != "draft" || a.DigestGenre != domain.GenreMatch || len(a.KeyMoments) != 1 || a.KeyMoments[0] != want {
		t.Fatalf("regenerate must replace moments and reset to draft: %+v", a)
	}

	w = httptest.NewRecorder()
	r.ServeHTTP(w, httptest.NewRequest("POST", "/videos/vid_noclip/regenerate", nil))
	if w.Code != 422 || !json.Valid(w.Body.Bytes()) || !strings.Contains(w.Body.String(), "NO_AI_HIGHLIGHTS") {
		t.Fatalf("no clips: %d %s", w.Code, w.Body)
	}
}

// An editor's manual summary keeps the AI moments shown in the CMS panel; approval publishes exactly what the CMS showed.
func TestApprovePublishesWhatCMSShowed(t *testing.T) {
	ctx := context.Background()
	videos, analysis := mocks.NewVideoRepoMem(), mocks.NewAnalysisStoreMem()
	_ = videos.Create(ctx, &domain.Video{ID: "vid_pub", Status: domain.VideoProcessed, DurationSeconds: 60})
	_ = analysis.SetDigest(ctx, "vid_pub", domain.GenreMatch, "Trong 1 pha nổi bật đã xác nhận: 1 bàn thắng (phút 23).", "draft",
		[]domain.KeyMoment{{Timestamp: 11, Text: "Bàn thắng (phút 23): vào lưới", Label: "Bàn thắng", SuggestedLabel: "Bàn thắng", Minute: "23", Quote: "vào lưới", Confirmed: true}})
	h := NewVideoHandlers(videos, nil, analysis, nil, nil, nil, nil, nil, &mocks.AIClientMem{}, nil)
	pub := handlers.NewContentHandlers(videos, nil, nil, nil, analysis, nil, nil, nil, nil)
	r := gin.New()
	r.GET("/cms/videos/:id/analysis", h.GetAnalysis)
	r.PUT("/cms/videos/:id/summary", h.SetSummary)
	r.POST("/cms/videos/:id/summary/approve", h.ApproveSummary)
	r.GET("/videos/:id/analysis", pub.GetVideoAnalysis)
	type view struct {
		Summary    *string            `json:"summary"`
		KeyMoments []domain.KeyMoment `json:"key_moments"`
	}
	call := func(method, path, body string) (out view) {
		w := httptest.NewRecorder()
		r.ServeHTTP(w, httptest.NewRequest(method, path, strings.NewReader(body)))
		if w.Code != 200 {
			t.Fatalf("%s %s: %d %s", method, path, w.Code, w.Body)
		}
		_ = json.Unmarshal(w.Body.Bytes(), &out)
		return out
	}
	call("PUT", "/cms/videos/vid_pub/summary", `{"summary":"Biên tập viên viết lại."}`)
	if p := call("GET", "/videos/vid_pub/analysis", ""); p.Summary != nil || len(p.KeyMoments) != 0 {
		t.Fatalf("draft leaked: %+v", p)
	}
	shown := call("GET", "/cms/videos/vid_pub/analysis", "")
	call("POST", "/cms/videos/vid_pub/summary/approve", "")
	public := call("GET", "/videos/vid_pub/analysis", "")
	k := shown.KeyMoments[0]
	if shown.Summary == nil || *shown.Summary != "Biên tập viên viết lại." || len(shown.KeyMoments) != 1 || *public.Summary != *shown.Summary ||
		!reflect.DeepEqual(public.KeyMoments, []domain.KeyMoment{{Timestamp: k.Timestamp, Text: k.Text, Label: k.Label, Quote: k.Quote, Minute: k.Minute}}) {
		t.Fatalf("cms %+v public %+v", shown, public)
	}
}

type publicMoment struct {
	Timestamp          float64
	Text, Label, Quote string
	Minute             *string
}

// GET /api/videos/{id}/analysis: only timestamp, text, label, quote; minute only while label == suggested_label;
// never the AI suggestion or the review state.
func publicMoments(t *testing.T, body []byte) []publicMoment {
	t.Helper()
	var raw struct {
		KeyMoments []map[string]json.RawMessage `json:"key_moments"`
	}
	var out struct {
		KeyMoments []publicMoment `json:"key_moments"`
	}
	if json.Unmarshal(body, &raw) != nil || json.Unmarshal(body, &out) != nil {
		t.Fatalf("bad json %s", body)
	}
	allowed := map[string]bool{"timestamp": true, "text": true, "label": true, "quote": true, "minute": true}
	for _, m := range raw.KeyMoments {
		for key := range m {
			if !allowed[key] {
				t.Fatalf("public moment leaks %q: %s", key, body)
			}
		}
	}
	return out.KeyMoments
}

// Non-football sports use the general digest: no football labels, no minutes.
func TestRegenerateOtherSportIsGeneral(t *testing.T) {
	ctx := context.Background()
	videos, analysis, subs := mocks.NewVideoRepoMem(), mocks.NewAnalysisStoreMem(), mocks.NewSubtitleStoreMem()
	_ = videos.Create(ctx, &domain.Video{ID: "vid_sport", Status: domain.VideoProcessed, DurationSeconds: 60})
	text := "phút thứ 2 của hiệp 3 vận động viên ghi bàn " + strings.Repeat("trận đấu rất hay ", 5)
	_ = subs.Put(ctx, "vid_sport", "vi", text, []domain.Segment{{StartTime: 10, EndTime: 12, Text: "phút thứ 2 của hiệp 3 vận động viên ghi bàn", Confidence: 0.9}})
	vit := "the_thao"
	_ = analysis.Put(ctx, "vid_sport", nil, []domain.AIClip{{StartTime: 10, EndTime: 13, AverageScore: 80}}, &vit, nil)
	ai := &mocks.AIClientMem{SummarizeFn: func(string, int) (*domain.SummaryResult, error) {
		return &domain.SummaryResult{Text: "Một trận đấu hấp dẫn."}, nil
	}}
	h := NewVideoHandlers(videos, nil, analysis, subs, nil, nil, nil, nil, ai, nil)
	r := gin.New()
	r.POST("/videos/:id/regenerate", h.RegenerateSummary)
	w := httptest.NewRecorder()
	r.ServeHTTP(w, httptest.NewRequest("POST", "/videos/vid_sport/regenerate", nil))
	a, _ := analysis.Get(ctx, "vid_sport")
	if w.Code != 200 || *a.Summary != "Một trận đấu hấp dẫn." || len(a.KeyMoments) != 1 || a.KeyMoments[0].Text != "Tình huống nổi bật: phút thứ 2 của hiệp 3 vận động viên ghi bàn" {
		t.Fatalf("%d %s %+v", w.Code, w.Body, a)
	}
}

// H. TRANSCRIPT_INSUFFICIENT only when the subtitles themselves fail; good subtitles with no trustworthy line → SUMMARY_UNAVAILABLE.
func TestRegenerateSummaryErrorCodes(t *testing.T) {
	good := strings.Repeat("giá xăng hôm nay tăng mạnh ", 6)
	for _, tc := range []struct {
		name, vit, transcript string
		conf                  float64
		say                   string
		want                  string
	}{
		{"general: noisy subtitles", "ca_nhac", "qwz xkcd frappe", 0.9, "Không gọi.", "TRANSCRIPT_INSUFFICIENT"},
		{"general: blank MiniGPT", "ca_nhac", good, 0.9, " ", "SUMMARY_UNAVAILABLE"},
		{"general: invented number", "ca_nhac", good, 0.9, "Giá xăng tăng 500 đồng.", "SUMMARY_UNAVAILABLE"},
		{"news: number dropped", "tin_tuc", good, 0.9, "Giá xăng tăng 500 đồng hôm nay.", "SUMMARY_UNAVAILABLE"},
		{"news: low-confidence chunks", "tin_tuc", good, 0.3, "Giá xăng tăng mạnh hôm nay.", "SUMMARY_UNAVAILABLE"},
	} {
		ctx := context.Background()
		videos, analysis, subs := mocks.NewVideoRepoMem(), mocks.NewAnalysisStoreMem(), mocks.NewSubtitleStoreMem()
		_ = videos.Create(ctx, &domain.Video{ID: "vid", Status: domain.VideoProcessed, DurationSeconds: 60})
		_ = subs.Put(ctx, "vid", "vi", tc.transcript, []domain.Segment{{StartTime: 0, EndTime: 10, Text: tc.transcript, Confidence: tc.conf}})
		vit := tc.vit
		_ = analysis.Put(ctx, "vid", nil, nil, &vit, nil)
		_ = analysis.SetDigest(ctx, "vid", domain.GenreGeneral, "bản nháp cũ", "draft", nil)
		ai := &mocks.AIClientMem{SummarizeFn: func(string, int) (*domain.SummaryResult, error) { return &domain.SummaryResult{Text: tc.say}, nil }}
		r := gin.New()
		r.POST("/videos/:id/regenerate", NewVideoHandlers(videos, nil, analysis, subs, nil, nil, nil, nil, ai, nil).RegenerateSummary)
		w := httptest.NewRecorder()
		r.ServeHTTP(w, httptest.NewRequest("POST", "/videos/vid/regenerate", nil))
		a, _ := analysis.Get(ctx, "vid")
		if w.Code != 422 || !strings.Contains(w.Body.String(), `"`+tc.want+`"`) || *a.Summary != "bản nháp cũ" {
			t.Errorf("%s: %d %s", tc.name, w.Code, w.Body)
		}
	}
}

func digestRouter(analysis *mocks.AnalysisStoreMem, videos *mocks.VideoRepoMem) func(method, path, body string) *httptest.ResponseRecorder {
	h := NewVideoHandlers(videos, nil, analysis, nil, nil, nil, nil, nil, &mocks.AIClientMem{}, nil)
	pub := handlers.NewContentHandlers(videos, nil, nil, nil, analysis, nil, nil, nil, nil)
	r := gin.New()
	r.PUT("/cms/videos/:id/summary", h.SetSummary)
	r.POST("/cms/videos/:id/summary/approve", h.ApproveSummary)
	r.GET("/videos/:id/analysis", pub.GetVideoAnalysis)
	return func(method, path, body string) *httptest.ResponseRecorder {
		w := httptest.NewRecorder()
		r.ServeHTTP(w, httptest.NewRequest(method, path, strings.NewReader(body)))
		return w
	}
}

func draftMoments() []domain.KeyMoment {
	ms := []domain.KeyMoment{
		{Timestamp: 100, SuggestedLabel: "Bàn thắng", Minute: "23", Quote: "phút 23 vào lưới"},
		{Timestamp: 300, SuggestedLabel: "Tình huống nguy hiểm", Quote: "cú sút dội cột dọc"},
		{Timestamp: 500, SuggestedLabel: "Bàn thắng", Minute: "70", Quote: "phút 70 vào lưới"},
	}
	for i := range ms {
		ms[i].Text = domain.RenderMoment(ms[i])
	}
	return ms
}

// INT-67: football moments are AI suggestions; the editor confirms each label (or drops the moment) before approving,
// and an untouched server summary is rebuilt from the confirmed moments only.
func TestSetSummaryConfirmsFootballMoments(t *testing.T) {
	const picks = `"key_moments":[{"timestamp":100,"label":"Bàn thắng"},{"timestamp":500,"label":"Thẻ vàng"}]`
	for _, tc := range []struct{ name, body, summary string }{
		{"untouched summary is rebuilt; changed label drops the minute; removed moment not counted", `{"summary":"",` + picks + `}`,
			"Trong 2 pha nổi bật đã xác nhận: 1 bàn thắng (phút 23), 1 thẻ vàng."},
		{"hand-edited summary is kept", `{"summary":"Biên tập viên viết.",` + picks + `}`, "Biên tập viên viết."},
	} {
		ctx := context.Background()
		videos, analysis := mocks.NewVideoRepoMem(), mocks.NewAnalysisStoreMem()
		_ = videos.Create(ctx, &domain.Video{ID: "vid_km", Status: domain.VideoProcessed, DurationSeconds: 600})
		_ = analysis.SetDigest(ctx, "vid_km", domain.GenreMatch, "", "draft", draftMoments())
		call := digestRouter(analysis, videos)
		if w := call("POST", "/cms/videos/vid_km/summary/approve", ""); w.Code != 422 || !strings.Contains(w.Body.String(), `"MOMENTS_UNCONFIRMED"`) {
			t.Fatalf("%s: approve before confirming: %d %s", tc.name, w.Code, w.Body)
		}
		if w := call("PUT", "/cms/videos/vid_km/summary", tc.body); w.Code != 200 {
			t.Fatalf("%s: save %d %s", tc.name, w.Code, w.Body)
		}
		a, _ := analysis.Get(ctx, "vid_km")
		want := []domain.KeyMoment{
			{Timestamp: 100, Text: "Bàn thắng (phút 23): phút 23 vào lưới", Label: "Bàn thắng", SuggestedLabel: "Bàn thắng", Minute: "23", Quote: "phút 23 vào lưới", Confirmed: true},
			{Timestamp: 500, Text: "Thẻ vàng: phút 70 vào lưới", Label: "Thẻ vàng", SuggestedLabel: "Bàn thắng", Minute: "70", Quote: "phút 70 vào lưới", Confirmed: true},
		}
		if *a.Summary != tc.summary || *a.SummaryStatus != "draft" || !reflect.DeepEqual(a.KeyMoments, want) {
			t.Fatalf("%s: %q %+v", tc.name, *a.Summary, a.KeyMoments)
		}
		if w := call("POST", "/cms/videos/vid_km/summary/approve", ""); w.Code != 200 {
			t.Fatalf("%s: approve %d %s", tc.name, w.Code, w.Body)
		}
		var public struct {
			Summary *string `json:"summary"`
		}
		body := call("GET", "/videos/vid_km/analysis", "").Body.Bytes()
		_ = json.Unmarshal(body, &public)
		minute := "23"
		wantPublic := []publicMoment{ // the rejected "Bàn thắng" suggestion and its minute 70 stay private
			{Timestamp: 100, Text: "Bàn thắng (phút 23): phút 23 vào lưới", Label: "Bàn thắng", Quote: "phút 23 vào lưới", Minute: &minute},
			{Timestamp: 500, Text: "Thẻ vàng: phút 70 vào lưới", Label: "Thẻ vàng", Quote: "phút 70 vào lưới"},
		}
		if got := publicMoments(t, body); public.Summary == nil || *public.Summary != tc.summary || !reflect.DeepEqual(got, wantPublic) {
			t.Fatalf("%s: public %s", tc.name, body)
		}
	}
}

func TestSetSummaryKeyMomentsValidation(t *testing.T) {
	ctx := context.Background()
	videos, analysis := mocks.NewVideoRepoMem(), mocks.NewAnalysisStoreMem()
	_ = videos.Create(ctx, &domain.Video{ID: "vid_km", Status: domain.VideoProcessed, DurationSeconds: 600})
	_ = videos.Create(ctx, &domain.Video{ID: "vid_news", Status: domain.VideoProcessed, DurationSeconds: 600})
	_ = analysis.SetDigest(ctx, "vid_km", domain.GenreMatch, "", "draft", draftMoments())
	_ = analysis.SetDigest(ctx, "vid_news", domain.GenreNews, "Điểm tin:\n• Mưa lớn.", "draft", []domain.KeyMoment{{Timestamp: 5, Text: "Mưa lớn.", Quote: "Mưa lớn."}})
	call := digestRouter(analysis, videos)
	for _, tc := range []struct{ name, id, body string }{
		{"unknown timestamp", "vid_km", `{"summary":"","key_moments":[{"timestamp":101,"label":"Bàn thắng"}]}`},
		{"duplicate", "vid_km", `{"summary":"","key_moments":[{"timestamp":100,"label":"Bàn thắng"},{"timestamp":100}]}`},
		{"label outside the set", "vid_km", `{"summary":"","key_moments":[{"timestamp":100,"label":"Việt vị"}]}`},
		{"missing timestamp", "vid_km", `{"summary":"","key_moments":[{"label":"Bàn thắng"}]}`},
		{"label on a news line", "vid_news", `{"summary":"x","key_moments":[{"timestamp":5,"label":"Bàn thắng"}]}`},
	} {
		before, _ := analysis.Get(ctx, tc.id)
		snapshot := append([]domain.KeyMoment{}, before.KeyMoments...)
		if w := call("PUT", "/cms/videos/"+tc.id+"/summary", tc.body); w.Code != 422 || !strings.Contains(w.Body.String(), `"VALIDATION_ERROR"`) {
			t.Errorf("%s: %d %s", tc.name, w.Code, w.Body)
		}
		if after, _ := analysis.Get(ctx, tc.id); !reflect.DeepEqual(after.KeyMoments, snapshot) {
			t.Errorf("%s: rejected save changed moments: %+v", tc.name, after.KeyMoments)
		}
	}
	if w := call("PUT", "/cms/videos/vid_km/summary", `{"summary":"Tự viết."}`); w.Code != 200 {
		t.Fatalf("no key_moments: %d", w.Code)
	}
	if a, _ := analysis.Get(ctx, "vid_km"); !reflect.DeepEqual(a.KeyMoments, draftMoments()) || *a.Summary != "Tự viết." {
		t.Fatalf("omitted key_moments must keep moments: %+v", a)
	}
	if w := call("POST", "/cms/videos/vid_km/summary/approve", ""); w.Code != 422 || !strings.Contains(w.Body.String(), `"MOMENTS_UNCONFIRMED"`) {
		t.Fatalf("hand-written summary must not skip confirmation: %d %s", w.Code, w.Body)
	}
}

// News: removing a line rebuilds the untouched "Điểm tin" summary; news lines need no confirmation to approve.
func TestSetSummaryNewsRemoval(t *testing.T) {
	ctx := context.Background()
	videos, analysis := mocks.NewVideoRepoMem(), mocks.NewAnalysisStoreMem()
	_ = videos.Create(ctx, &domain.Video{ID: "vid_news", Status: domain.VideoProcessed, DurationSeconds: 600})
	lines := []domain.KeyMoment{{Timestamp: 5, Text: "Mưa lớn ở miền Trung.", Quote: "Mưa lớn ở miền Trung."}, {Timestamp: 60, Text: "Giá xăng giảm 300 đồng.", Quote: "Giá xăng giảm 300 đồng."}}
	_ = analysis.SetDigest(ctx, "vid_news", domain.GenreNews, domain.RenderSummary(domain.GenreNews, lines), "draft", lines)
	call := digestRouter(analysis, videos)
	body, _ := json.Marshal(map[string]any{"summary": domain.RenderSummary(domain.GenreNews, lines), "key_moments": []map[string]any{{"timestamp": 5}}})
	if w := call("PUT", "/cms/videos/vid_news/summary", string(body)); w.Code != 200 {
		t.Fatalf("save %d %s", w.Code, w.Body)
	}
	if a, _ := analysis.Get(ctx, "vid_news"); *a.Summary != "Điểm tin:\n• Mưa lớn ở miền Trung." || !reflect.DeepEqual(a.KeyMoments, lines[:1]) {
		t.Fatalf("%q %+v", *a.Summary, a.KeyMoments)
	}
	if w := call("POST", "/cms/videos/vid_news/summary/approve", ""); w.Code != 200 {
		t.Fatalf("approve %d %s", w.Code, w.Body)
	}
}

// A write between the approve check and the approve update (regenerate, pipeline, another editor) → 409, nothing approved.
type racyAnalysis struct {
	*mocks.AnalysisStoreMem
	write func()
}

func (s *racyAnalysis) Get(ctx context.Context, id string) (*domain.VideoAnalysis, error) {
	a, err := s.AnalysisStoreMem.Get(ctx, id)
	if s.write != nil {
		s.write()
		s.write = nil
	}
	return a, err
}

func TestApproveRaceAndEmptySummary(t *testing.T) {
	ctx := context.Background()
	videos, mem := mocks.NewVideoRepoMem(), mocks.NewAnalysisStoreMem()
	_ = videos.Create(ctx, &domain.Video{ID: "vid_race", Status: domain.VideoProcessed, DurationSeconds: 600})
	confirmed := draftMoments()[:1]
	confirmed[0].Label, confirmed[0].Confirmed = confirmed[0].SuggestedLabel, true
	_ = mem.SetDigest(ctx, "vid_race", domain.GenreMatch, domain.RenderSummary(domain.GenreMatch, confirmed), "draft", confirmed)
	store := &racyAnalysis{AnalysisStoreMem: mem, write: func() {
		_ = mem.SetDigest(ctx, "vid_race", domain.GenreMatch, "", "draft", draftMoments()) // a new, unconfirmed AI draft
	}}
	r := gin.New()
	r.POST("/approve/:id", NewVideoHandlers(videos, nil, store, nil, nil, nil, nil, nil, &mocks.AIClientMem{}, nil).ApproveSummary)
	approve := func() *httptest.ResponseRecorder {
		w := httptest.NewRecorder()
		r.ServeHTTP(w, httptest.NewRequest("POST", "/approve/vid_race", nil))
		return w
	}
	if w := approve(); w.Code != 409 || !strings.Contains(w.Body.String(), `"SUMMARY_CHANGED"`) {
		t.Fatalf("race: %d %s", w.Code, w.Body)
	}
	if a, _ := mem.Get(ctx, "vid_race"); *a.SummaryStatus != "draft" {
		t.Fatalf("raced approve published: %+v", a)
	}
	_ = mem.SetDigest(ctx, "vid_race", domain.GenreNews, "  ", "draft", nil) // every news line removed
	if w := approve(); w.Code != 422 || !strings.Contains(w.Body.String(), `"SUMMARY_UNAVAILABLE"`) {
		t.Fatalf("empty summary: %d %s", w.Code, w.Body)
	}
}

// A hand-edited summary is flagged (summary_matches_moments=false); rebuild_summary rebuilds it from the kept moments.
func TestRebuildSummaryFromMoments(t *testing.T) {
	ctx := context.Background()
	videos, analysis := mocks.NewVideoRepoMem(), mocks.NewAnalysisStoreMem()
	_ = videos.Create(ctx, &domain.Video{ID: "vid_km", Status: domain.VideoProcessed, DurationSeconds: 600})
	_ = videos.Create(ctx, &domain.Video{ID: "vid_gen", Status: domain.VideoProcessed, DurationSeconds: 600})
	_ = analysis.SetDigest(ctx, "vid_km", domain.GenreMatch, "", "draft", draftMoments())
	_ = analysis.SetDigest(ctx, "vid_gen", domain.GenreGeneral, "Đoạn MiniGPT.", "draft", nil)
	h := NewVideoHandlers(videos, nil, analysis, nil, nil, nil, nil, nil, &mocks.AIClientMem{}, nil)
	r := gin.New()
	r.PUT("/videos/:id/summary", h.SetSummary)
	r.GET("/videos/:id/analysis", h.GetAnalysis)
	call := func(method, path, body string) int {
		w := httptest.NewRecorder()
		r.ServeHTTP(w, httptest.NewRequest(method, path, strings.NewReader(body)))
		return w.Code
	}
	matches := func(id string) any {
		w := httptest.NewRecorder()
		r.ServeHTTP(w, httptest.NewRequest("GET", "/videos/"+id+"/analysis", nil))
		var out map[string]any
		_ = json.Unmarshal(w.Body.Bytes(), &out)
		return out["summary_matches_moments"]
	}
	all := `[{"timestamp":100,"label":"Bàn thắng"},{"timestamp":300,"label":"Cứu thua"},{"timestamp":500,"label":"Bàn thắng"}]`
	if code := call("PUT", "/videos/vid_km/summary", `{"summary":"","key_moments":`+all+`}`); code != 200 || matches("vid_km") != true {
		t.Fatalf("built summary must match: %d %v", code, matches("vid_km"))
	}
	built, _ := analysis.Get(ctx, "vid_km")
	// a typo fix in the same save that drops the 70' goal: the hand text is kept and flagged stale
	body, _ := json.Marshal(map[string]any{"summary": *built.Summary + " ", "key_moments": []map[string]any{{"timestamp": 100}, {"timestamp": 300}}})
	if code := call("PUT", "/videos/vid_km/summary", string(body)); code != 200 || matches("vid_km") != false {
		t.Fatalf("stale hand summary must be flagged: %d %v", code, matches("vid_km"))
	}
	if code := call("PUT", "/videos/vid_km/summary", `{"summary":"x","rebuild_summary":true}`); code != 200 || matches("vid_km") != true {
		t.Fatalf("rebuild: %d %v", code, matches("vid_km"))
	}
	if a, _ := analysis.Get(ctx, "vid_km"); *a.Summary != "Trong 2 pha nổi bật đã xác nhận: 1 bàn thắng (phút 23), 1 pha cứu thua." || len(a.KeyMoments) != 2 {
		t.Fatalf("%q %+v", *a.Summary, a.KeyMoments)
	}
	if matches("vid_gen") != nil {
		t.Fatal("a general summary has no moments to match")
	}
	if code := call("PUT", "/videos/vid_gen/summary", `{"summary":"x","rebuild_summary":true}`); code != 422 {
		t.Fatalf("general cannot be rebuilt: %d", code)
	}
	if a, _ := analysis.Get(ctx, "vid_gen"); *a.Summary != "Đoạn MiniGPT." {
		t.Fatalf("rejected rebuild changed the summary: %q", *a.Summary)
	}
}
