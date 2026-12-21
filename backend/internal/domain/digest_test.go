package domain

import (
	"errors"
	"reflect"
	"strings"
	"testing"
)

func seg(start, end float64, text string, conf float64) Segment {
	return Segment{StartTime: start, EndTime: end, Text: text, Confidence: conf}
}

// confirmed: the football summary once an editor confirms every AI suggestion as it is.
func confirmed(d Digest) string {
	ms := append([]KeyMoment(nil), d.Moments...)
	for i := range ms {
		ms[i].Label, ms[i].Confirmed = ms[i].SuggestedLabel, true
	}
	return RenderSummary(GenreMatch, ms)
}

func texts(ms []KeyMoment) []string {
	out := []string{}
	for _, m := range ms {
		out = append(out, m.Text)
	}
	return out
}

func TestResolveGenre(t *testing.T) {
	s := func(v string) *string { return &v }
	for _, tc := range []struct {
		category, vit *string
		want          Genre
	}{
		{s("Bóng đá"), nil, GenreMatch},
		{s("Thể thao"), s("bong_da"), GenreGeneral}, // other sports: no football labels/minutes
		{s("Tin tức"), nil, GenreNews},
		{s("Game"), s("bong_da"), GenreGeneral}, // assigned category wins
		{nil, s("bong_da"), GenreMatch},
		{s(" "), s("the_thao"), GenreGeneral},
		{nil, s("tin_tuc"), GenreNews},
		{nil, s("ca_nhac"), GenreGeneral},
		{nil, nil, GenreGeneral},
	} {
		if got := ResolveGenre(tc.category, tc.vit); got != tc.want {
			t.Errorf("%v/%v: got %s want %s", tc.category, tc.vit, got, tc.want)
		}
	}
}

func TestMatchMinute(t *testing.T) {
	for text, want := range map[string]string{
		"Vào! Phút 23 bàn thắng":            "23",
		"phút thứ 67 Quang Hải lập công":    "67",
		"bàn gỡ ở phút 90+2":                "90+2",
		"phút 90 + 3 cứu thua":              "90+3",
		"phút 23, đúng phút 23 vào lưới":    "23", // same minute twice is one minute
		"còn 5 phút nữa là hết trận":        "",   // "N phút" is a duration, not a match minute
		"còn 2 phút 30 giây":                "",
		"phút 30 giây cuối":                 "",
		"từ phút 10 đến phút 23":            "",
		"phút 10 hỏng ăn, phút 23 vào lưới": "", // two different minutes: cannot tell which one
		"khoảng phút 23":                    "",
		"hơn phút 80 thi đấu":               "",
		"thêm phút 5 bù giờ":                "",
		"phút 0 không có":                   "",
		"phút 999":                          "",
		"phút bù giờ":                       "",
		"không nói gì về thời gian":         "",
		// INT-67 round 2: relative, period-relative, ranges, number words
		"ghi bàn ngay trước phút 45":            "",
		"sau phút 30 bóng vào lưới":             "",
		"sau chín mươi phút 2 đội hòa nhau":     "",
		"hai mươi mốt phút 5 lần dứt điểm":      "",
		"phút 15 của hiệp hai bóng đã vào lưới": "",
		"phút 15 hiệp 2 bóng đã vào lưới":       "",
		"phút 23 đến 25 liên tục tấn công":      "",
		"phút 23 tới phút 25":                   "",
		"phút 130 luân lưu":                     "130",
		"phút 131":                              "",
		"phút 90+30":                            "90+30",
		"phút 90+31":                            "",
	} {
		if got := matchMinute(text); got != want {
			t.Errorf("%q: got %q want %q", text, got, want)
		}
	}
}

func TestEventFor(t *testing.T) {
	for heard, want := range map[string]string{
		"và bóng đã vào lưới":                       "Bàn thắng",
		"tiền đạo lập công":                         "Bàn thắng",
		"trọng tài chỉ tay vào chấm 11m":            "Phạt đền",
		"một thẻ đỏ trực tiếp":                      "Thẻ đỏ",
		"thẻ vàng cho hậu vệ":                       "Thẻ vàng",
		"thủ môn cản phá xuất sắc":                  "Cứu thua",
		"cú sút dội cột dọc":                        "Tình huống nguy hiểm",
		"bỏ lỡ cơ hội ghi bàn":                      "Tình huống nguy hiểm", // a miss is never a goal
		"bàn thắng không được công nhận vì việt vị": "Tình huống nổi bật",
		"VAR đã hủy bàn thắng":                      "Tình huống nổi bật",
		"VAR từ chối bàn thắng":                     "Tình huống nổi bật",
		"chưa ghi được bàn thắng nào":               "Tình huống nổi bật",
		"đội nhà đang tìm kiếm bàn thắng":           "Tình huống nổi bật",
		"trọng tài từ chối quả phạt đền":            "Tình huống nổi bật",
		"lẽ ra phải nhận thẻ đỏ":                    "Tình huống nổi bật",
		"khán giả vỗ tay":                           "Tình huống nổi bật",
		// A. phrases that are not the event
		"tình huống đột phá vào khu phạt đền bên cánh phải":                "Tình huống nổi bật",
		"pha bóng lộn xộn trong khu vực phạt đền":                          "Tình huống nổi bật",
		"hai đội bước vào vòng phạt đền":                                   "Tình huống nổi bật",
		"phạm lỗi ngay sát vòng cấm":                                       "Tình huống nổi bật",
		"đội nhà đang rất cần một bàn thắng":                               "Tình huống nổi bật",
		"đội nhà cần bàn thắng":                                            "Tình huống nổi bật",
		"khán giả chờ đợi bàn thắng":                                       "Tình huống nổi bật",
		"cầu thủ ghi bàn nhiều nhất giải":                                  "Tình huống nổi bật",
		"ứng viên vua phá lưới ghi bàn":                                    "Tình huống nổi bật",
		"đã có thẻ vàng từ hiệp một":                                       "Tình huống nổi bật",
		"trọng tài cho hưởng phạt đền sau pha phạm lỗi trong khu phạt đền": "Phạt đền", // the real penalty still counts
		// B. recaps label nothing
		"xem lại bàn thắng đẹp mắt này":              "Tình huống nổi bật",
		"pha lặp lại thẻ đỏ của hậu vệ":              "Tình huống nổi bật",
		"quay chậm cú đánh đầu vào lưới":             "Tình huống nổi bật",
		"phút 23 trước đó anh ấy đã ghi bàn":         "Tình huống nổi bật",
		"sau bàn thắng ở phút 10 đội khách dâng cao": "Tình huống nổi bật",
		"tiền đạo này đã ghi bàn ở hiệp một":         "Tình huống nổi bật",
		"thẻ vàng từ phút 30":                        "Tình huống nổi bật",
		// D. new negation words
		"bàn thắng bị xóa":                     "Tình huống nổi bật",
		"bàn thắng bị xoá":                     "Tình huống nổi bật",
		"pha lập công bị gạch":                 "Tình huống nổi bật",
		"vào lưới nhưng trọng tài biên giơ cờ": "Tình huống nổi bật",
		"bàn thắng bị hủy":                     "Tình huống nổi bật",
		"bàn thắng bị huỷ":                     "Tình huống nổi bật",
	} {
		if got := matchEvents[eventFor(heard)].label; got != want {
			t.Errorf("%q: got %q want %q", heard, got, want)
		}
	}
}

func TestMatchDigest(t *testing.T) {
	clips := []AIClip{
		{StartTime: 700, EndTime: 712, AverageScore: 90},
		{StartTime: 100, EndTime: 110, AverageScore: 80},
		{StartTime: 300, EndTime: 310, AverageScore: 70},
		{StartTime: 500, EndTime: 510, AverageScore: 60},
		{StartTime: 900, EndTime: 905, AverageScore: 10},
	}
	segments := []Segment{
		seg(98, 104, "Phút 23 bóng đã vào lưới đội khách", 0.9),
		seg(305, 309, "phút 40 bóng đã vào lưới", 0.3), // low confidence: no label, no minute, no quote
		seg(502, 506, "cú sút xa dội xà ngang", 0.9),
		seg(705, 709, "và bàn thắng nâng tỉ số", 0.8), // no minute said → video time
		seg(850, 1000, "phút 80 vào lưới", 0.9),       // long segment overlaps 900–905 but its midpoint is outside
		seg(5000, 5002, "phút 80 vào lưới", 0.9),      // outside every window
	}
	never := func(string, int) (*SummaryResult, error) { t.Fatal("match must not call MiniGPT"); return nil, nil }
	d, err := BuildDigest(GenreMatch, "", segments, clips, never)
	if err != nil {
		t.Fatal(err)
	}
	// AI draft: suggestions only, nothing confirmed, so no summary yet
	if d.Summary != "" || confirmed(d) != "Trong 5 pha nổi bật đã xác nhận: 2 bàn thắng (phút 23, 11:40 trong video), 1 tình huống nguy hiểm, 2 tình huống nổi bật." {
		t.Fatalf("summary %q / confirmed %q", d.Summary, confirmed(d))
	}
	want := []string{
		"Bàn thắng (phút 23): Phút 23 bóng đã vào lưới đội khách",
		"Tình huống nổi bật",
		"Tình huống nguy hiểm: cú sút xa dội xà ngang",
		"Bàn thắng: và bàn thắng nâng tỉ số",
		"Tình huống nổi bật",
	}
	if !reflect.DeepEqual(texts(d.Moments), want) || d.Moments[4].Timestamp != 900 {
		t.Fatalf("moments %+v", d.Moments)
	}
	if d.Moments[0] != (KeyMoment{Timestamp: 100, Text: want[0], SuggestedLabel: "Bàn thắng", Minute: "23", Quote: "Phút 23 bóng đã vào lưới đội khách"}) {
		t.Fatalf("draft moment must be an unconfirmed suggestion: %+v", d.Moments[0])
	}
}

func TestMatchDigestMinuteOnlyFromEventSegment(t *testing.T) {
	segments := []Segment{
		seg(8, 10, "phút 23 trận đấu vẫn giằng co", 0.9),
		seg(11, 14, "vào lưới rồi", 0.9),
	}
	d := matchDigest(segments, []AIClip{{StartTime: 10, EndTime: 15}})
	if confirmed(d) != "Trong 1 pha nổi bật đã xác nhận: 1 bàn thắng (0:10 trong video)." || d.Moments[0].Text != "Bàn thắng: vào lưới rồi" {
		t.Fatalf("%+v", d)
	}
}

func TestMatchDigestDeduplicates(t *testing.T) {
	// inference merge_gap split one goal into two adjacent clips
	d := matchDigest([]Segment{seg(103, 106, "vào lưới", 0.9)}, []AIClip{{StartTime: 100, EndTime: 104, AverageScore: 80}, {StartTime: 106, EndTime: 112, AverageScore: 70}})
	if confirmed(d) != "Trong 1 pha nổi bật đã xác nhận: 1 bàn thắng (1:40 trong video)." || len(d.Moments) != 1 {
		t.Fatalf("adjacent clips: %+v", d)
	}
	// replay 28 s later (windows not merged): same label collapses, earlier time, minute from the replay commentary
	d = matchDigest([]Segment{seg(101, 104, "vào lưới", 0.9), seg(129, 132, "phút 23 bàn thắng được chiếu lại", 0.9)},
		[]AIClip{{StartTime: 100, EndTime: 105, AverageScore: 80}, {StartTime: 128, EndTime: 133, AverageScore: 60}})
	if confirmed(d) != "Trong 1 pha nổi bật đã xác nhận: 1 bàn thắng (phút 23)." ||
		!reflect.DeepEqual(texts(d.Moments), []string{"Bàn thắng (phút 23): phút 23 bàn thắng được chiếu lại"}) || d.Moments[0].Timestamp != 100 {
		t.Fatalf("replay: %+v", d)
	}
	// two goals far apart stay two
	d = matchDigest([]Segment{seg(101, 104, "vào lưới", 0.9), seg(301, 304, "vào lưới", 0.9)},
		[]AIClip{{StartTime: 100, EndTime: 105}, {StartTime: 300, EndTime: 305}})
	if len(d.Moments) != 2 {
		t.Fatalf("distinct goals: %+v", d)
	}
}

// Two unmerged clips (together > 60 s) starting at the same second with different events: one moment per timestamp,
// the one with more evidence (stated minute) kept.
func TestMatchDigestUniqueTimestamps(t *testing.T) {
	d := matchDigest([]Segment{seg(10, 12, "cú sút dội cột dọc", 0.9), seg(68, 70, "phút 67 vào lưới", 0.9)},
		[]AIClip{{StartTime: 0, EndTime: 50, AverageScore: 80}, {StartTime: 0, EndTime: 70, AverageScore: 70}})
	if len(d.Moments) != 1 || d.Moments[0].Timestamp != 0 || d.Moments[0].Text != "Bàn thắng (phút 67): phút 67 vào lưới" {
		t.Fatalf("%+v", d.Moments)
	}
}

func TestMatchDigestEdges(t *testing.T) {
	never := func(string, int) (*SummaryResult, error) { t.Fatal("unexpected MiniGPT call"); return nil, nil }
	if d, _ := BuildDigest(GenreMatch, "phút 23 vào lưới", []Segment{seg(0, 2, "phút 23 vào lưới", 1)}, nil, never); d.Summary != "" || len(d.Moments) != 0 {
		t.Fatalf("no clips must give empty digest: %+v", d)
	}
	var many []AIClip
	for i := 0; i < 9; i++ {
		many = append(many, AIClip{StartTime: float64(i * 100), EndTime: float64(i*100 + 5), AverageScore: float64(i)})
	}
	d, _ := BuildDigest(GenreMatch, "", nil, many, never)
	if len(d.Moments) != maxMoments || d.Moments[0].Timestamp != 300 || confirmed(d) != "Trong 6 pha nổi bật đã xác nhận: 6 tình huống nổi bật." {
		t.Fatalf("top-6 by score in video order: %+v", d)
	}
	// garbled ASR (not Vietnamese syllables) with high confidence: no quote, no minute
	d, _ = BuildDigest(GenreMatch, "", []Segment{seg(0, 3, "phút 12 qwz xkcd frappe incroyable", 0.95)}, []AIClip{{StartTime: 1, EndTime: 2}}, never)
	if d.Moments[0].Text != "Tình huống nổi bật" {
		t.Fatalf("garbled ASR leaked: %+v", d.Moments)
	}
}

// INT-73: football without highlight clips (pre-match analysis) → up to 4 trusted lines, longest per quarter, video order.
func TestMatchDigestQuotesWithoutClips(t *testing.T) {
	never := func(string, int) (*SummaryResult, error) { t.Fatal("unexpected MiniGPT call"); return nil, nil }
	long := func(s string) string { return s + " trước trận đấu giữa hai đội tuyển" }
	segments := []Segment{
		seg(0, 4, long("đánh giá tương quan lực lượng"), 0.9),
		seg(5, 9, long("hai đội"), 0.9),                          // shorter, same quarter
		seg(30, 34, "ngắn quá", 0.9),                             // < 8 words
		seg(50, 54, long("qwz xkcd frappe incroyable"), 0.9),     // not Vietnamese
		seg(60, 64, long("việt nam đã có hai chiến thắng"), 0.5), // low confidence
		seg(90, 100, long("huấn luyện viên phát biểu"), 0.9),
		seg(80, 84, long("huấn luyện viên zxq nói rằng đội nhà"), 0.9), // longer, one invented word: loses
	}
	var all []string
	for _, s := range segments {
		all = append(all, s.Text)
	}
	d, err := BuildDigest(GenreMatch, strings.Join(all, " "), segments, nil, never)
	want := "Trích phụ đề:\n• " + long("đánh giá tương quan lực lượng") + "\n• " + long("huấn luyện viên phát biểu")
	if err != nil || d.Summary != want || len(d.Moments) != 0 || !IsQuoteSummary(d.Summary) {
		t.Fatalf("%v %q %+v", err, d.Summary, d.Moments)
	}
	if d, _ := BuildDigest(GenreMatch, "", []Segment{seg(0, 4, long("qwz xkcd frappe incroyable quelle"), 0.9)}, nil, never); d.Summary != "" {
		t.Fatalf("low-quality transcript quoted: %q", d.Summary)
	}
}

// B. A replay or recap of the same goal is one goal; two goals with different stated minutes stay two.
func TestMatchDigestCollapse(t *testing.T) {
	for _, tc := range []struct {
		name     string
		segments []Segment
		clips    []AIClip
		want     string
	}{
		{"replay 25 s after the first clip ended (65 s after it started)",
			[]Segment{seg(114, 116, "và bóng đã vào lưới", 0.9), seg(167, 169, "bàn thắng tuyệt đẹp", 0.9)},
			[]AIClip{{StartTime: 100, EndTime: 140}, {StartTime: 165, EndTime: 175}},
			"Trong 1 pha nổi bật đã xác nhận: 1 bàn thắng (1:40 trong video)."},
		{"same stated minute 5 minutes later",
			[]Segment{seg(101, 103, "phút 10 bóng đã vào lưới", 0.9), seg(401, 403, "phút 10 vào lưới", 0.9)},
			[]AIClip{{StartTime: 100, EndTime: 105}, {StartTime: 400, EndTime: 405}},
			"Trong 1 pha nổi bật đã xác nhận: 1 bàn thắng (phút 10)."},
		{"recap later labels nothing",
			[]Segment{seg(101, 103, "phút 10 bóng đã vào lưới", 0.9), seg(401, 403, "sau bàn thắng ở phút 10 đội khách dâng cao", 0.9)},
			[]AIClip{{StartTime: 100, EndTime: 105}, {StartTime: 400, EndTime: 405}},
			"Trong 2 pha nổi bật đã xác nhận: 1 bàn thắng (phút 10), 1 tình huống nổi bật."},
		{"different minutes 15 s apart stay two goals",
			[]Segment{seg(101, 103, "phút 10 vào lưới", 0.9), seg(121, 123, "phút 40 vào lưới", 0.9)},
			[]AIClip{{StartTime: 100, EndTime: 105}, {StartTime: 120, EndTime: 125}},
			"Trong 2 pha nổi bật đã xác nhận: 2 bàn thắng (phút 10, phút 40)."},
		{"same label 40 s after the end, no minute: two goals",
			[]Segment{seg(101, 103, "vào lưới", 0.9), seg(146, 148, "vào lưới", 0.9)},
			[]AIClip{{StartTime: 100, EndTime: 105}, {StartTime: 145, EndTime: 150}},
			"Trong 2 pha nổi bật đã xác nhận: 2 bàn thắng (1:40 trong video, 2:25 trong video)."},
	} {
		if d := matchDigest(tc.segments, tc.clips); confirmed(d) != tc.want {
			t.Errorf("%s: %q", tc.name, confirmed(d))
		}
	}
}

// C. Only overlapping or ≤ 2 s apart clips merge, never past 60 s: dense highlights keep their separate goals.
func TestMergeClips(t *testing.T) {
	for _, tc := range []struct {
		name  string
		clips []AIClip
		want  []AIClip
	}{
		{"overlap", []AIClip{{StartTime: 0, EndTime: 10, AverageScore: 1}, {StartTime: 8, EndTime: 15, AverageScore: 3}}, []AIClip{{StartTime: 0, EndTime: 15, AverageScore: 3}}},
		{"2 s gap", []AIClip{{StartTime: 0, EndTime: 10}, {StartTime: 12, EndTime: 15}}, []AIClip{{StartTime: 0, EndTime: 15}}},
		{"3 s gap", []AIClip{{StartTime: 0, EndTime: 10}, {StartTime: 13, EndTime: 15}}, []AIClip{{StartTime: 0, EndTime: 10}, {StartTime: 13, EndTime: 15}}},
		{"cap 60 s", []AIClip{{StartTime: 0, EndTime: 30}, {StartTime: 31, EndTime: 59}, {StartTime: 60, EndTime: 70}},
			[]AIClip{{StartTime: 0, EndTime: 59}, {StartTime: 60, EndTime: 70}}},
	} {
		if got := mergeClips(tc.clips); !reflect.DeepEqual(got, tc.want) {
			t.Errorf("%s: %+v", tc.name, got)
		}
	}
	var clips []AIClip
	for i := 0; i < 10; i++ { // 10 clips 25 s apart; the goals sit in the two top-scored ones
		score := 50.0
		if i == 0 || i == 8 {
			score = 90
		}
		clips = append(clips, AIClip{StartTime: float64(i * 25), EndTime: float64(i*25 + 6), AverageScore: score})
	}
	d := matchDigest([]Segment{seg(0, 6, "phút 10 bóng đã vào lưới", 0.9), seg(200, 206, "phút 40 bóng đã vào lưới", 0.9)}, clips)
	if confirmed(d) != "Trong 3 pha nổi bật đã xác nhận: 2 bàn thắng (phút 10, phút 40), 1 tình huống nổi bật." {
		t.Fatalf("%+v", d)
	}
}

// D. A guarded event denied in the next trusted segment of the same window gets no label and no quote.
func TestMatchDigestNextSegmentNegation(t *testing.T) {
	for _, tc := range []struct{ said, next, want string }{
		{"và bóng đã vào lưới rồi", "nhưng trọng tài biên đã giơ cờ báo việt vị", "Tình huống nổi bật: nhưng trọng tài biên đã giơ cờ báo việt vị"},
		{"bàn thắng cho đội khách", "nhưng VAR đã xóa nó", "Tình huống nổi bật: nhưng VAR đã xóa nó"},
		{"trọng tài chỉ tay vào chấm 11m", "à không, trọng tài đổi quyết định", "Tình huống nổi bật: à không, trọng tài đổi quyết định"},
		{"thẻ vàng cho số 5", "trọng tài hủy quyết định", "Tình huống nổi bật: trọng tài hủy quyết định"},
		{"thủ môn cản phá", "nhưng bóng bị hủy vì việt vị", "Tình huống nổi bật: nhưng bóng bị hủy vì việt vị"},
		{"và bóng đã vào lưới rồi", "các cầu thủ ăn mừng", "Bàn thắng: và bóng đã vào lưới rồi"}, // control
	} {
		d := matchDigest([]Segment{seg(101, 104, tc.said, 0.9), seg(104, 108, tc.next, 0.8)}, []AIClip{{StartTime: 100, EndTime: 108}})
		if len(d.Moments) != 1 || d.Moments[0].Text != tc.want {
			t.Errorf("%q + %q: %+v", tc.said, tc.next, d.Moments)
		}
	}
	// a negation in a segment outside the window does not touch the goal
	d := matchDigest([]Segment{seg(101, 104, "vào lưới", 0.9), seg(200, 204, "không", 0.9)}, []AIClip{{StartTime: 100, EndTime: 105}})
	if d.Moments[0].Text != "Bàn thắng: vào lưới" {
		t.Fatalf("%+v", d.Moments)
	}
}

func TestShortenQuote(t *testing.T) {
	long := strings.Repeat("bóng lăn ", 20)
	got := shorten(long)
	if r := []rune(got); len(r) > maxQuoteRunes+1 || !strings.HasSuffix(got, "…") || strings.Contains(got, " …") {
		t.Fatalf("shorten %q", got)
	}
	if shorten("  ngắn   gọn ") != "ngắn gọn" {
		t.Fatal("short quote must stay")
	}
}

func TestNewsDigest(t *testing.T) {
	words := func(w string, n int) string { return strings.TrimSpace(strings.Repeat(w+" ", n)) }
	var segments []Segment
	at := 0.0
	for _, w := range []string{"giá", "xăng", "mưa", "lũ", "bóng", "học", "thuế"} { // 7 stories separated by pauses
		segments = append(segments, seg(at, at+10, words(w, 25), 0.9))
		at += 20
	}
	segments = append(segments[:1], append([]Segment{seg(13, 14, "qwz xkcd", 0.9)}, segments[1:]...)...) // noise between pauses: own item, dropped
	var prompts []string
	summarize := func(text string, max int) (*SummaryResult, error) {
		prompts = append(prompts, text)
		if max > 64 {
			t.Fatalf("news lines need a small token budget, got %d", max)
		}
		return &SummaryResult{Text: "• Tin " + strings.Fields(text)[0] + " được cập nhật trong ngày. Câu thừa.\nDòng thừa"}, nil
	}
	d, err := BuildDigest(GenreNews, "", segments, nil, summarize)
	if err != nil {
		t.Fatal(err)
	}
	if len(prompts) != maxNewsItems || d.Summary != "Điểm tin:\n• Tin giá được cập nhật trong ngày.\n• Tin xăng được cập nhật trong ngày.\n• Tin mưa được cập nhật trong ngày.\n• Tin lũ được cập nhật trong ngày.\n• Tin bóng được cập nhật trong ngày." {
		t.Fatalf("prompts %d summary %q", len(prompts), d.Summary)
	}
	if len(d.Moments) != 5 || d.Moments[2] != (KeyMoment{Timestamp: 40, Text: "Tin mưa được cập nhật trong ngày.", Quote: "Tin mưa được cập nhật trong ngày."}) {
		t.Fatalf("moments %+v", d.Moments)
	}
}

func TestNewsDigestTruthGates(t *testing.T) {
	segments := []Segment{
		seg(0, 10, strings.Repeat("giá xăng tăng 300 đồng ", 5), 0.9),
		seg(20, 30, strings.Repeat("tin này nghe không rõ ", 5), 0.4), // mean confidence < 0.6: never sent to MiniGPT
		seg(40, 50, strings.Repeat("mưa lũ ở miền trung ", 5), 0.9),
	}
	var prompts []string
	summarize := func(text string, _ int) (*SummaryResult, error) {
		prompts = append(prompts, text)
		if strings.HasPrefix(text, "giá") {
			return &SummaryResult{Text: "Giá xăng tăng 300 đồng mỗi lít từ hôm nay."}, nil
		}
		return &SummaryResult{Text: "Mưa lũ làm 12 người thiệt mạng ở miền Trung."}, nil // 12 is not in the chunk
	}
	d, err := BuildDigest(GenreNews, "", segments, nil, summarize)
	if err != nil || len(prompts) != 2 || d.Summary != "Điểm tin:\n• Giá xăng tăng 300 đồng mỗi lít từ hôm nay." ||
		!reflect.DeepEqual(texts(d.Moments), []string{"Giá xăng tăng 300 đồng mỗi lít từ hôm nay."}) {
		t.Fatalf("%d %+v %v", len(prompts), d, err)
	}
}

// G. Whole number tokens and direction words must come from the chunk.
func TestNewsClaimsFromSource(t *testing.T) {
	for _, tc := range []struct {
		source, line string
		want         bool
	}{
		{"giá vàng tăng 1.000 đồng mỗi lượng", "Giá vàng tăng 1.000 đồng mỗi lượng.", true},
		{"giá vàng tăng 1.000 đồng mỗi lượng", "Giá vàng tăng 1 triệu đồng mỗi lượng.", false},
		{"giá vàng tăng 1.000 đồng mỗi lượng", "Giá vàng tăng 1000 đồng.", false},
		{"lãi suất giảm 2,5 phần trăm", "Lãi suất giảm 2,5%.", true},
		{"lãi suất giảm 2,5 phần trăm", "Lãi suất giảm 2 phần trăm.", false},
		{"họp lúc 15 giờ", "Cuộc họp lúc 15h.", false},
		{"họp lúc 15h chiều nay", "Cuộc họp lúc 15h.", true},
		{"giá xăng giảm 300 đồng", "Giá xăng tăng 300 đồng.", false},
		{"giá xăng giảm 300 đồng", "Giá xăng giảm 300 đồng.", true},
		{"đội nhà thua hai bàn", "Đội nhà thắng đậm.", false},
		{"mực nước dâng cao", "Mực nước lên cao.", false},
		{"mưa lớn ở miền trung", "Mưa lớn kéo dài ở miền Trung.", true},
	} {
		if got := numbersFrom(tc.source, tc.line) && directionsFrom(tc.source, tc.line); got != tc.want {
			t.Errorf("%q → %q: got %v", tc.source, tc.line, got)
		}
	}
}

// G. Lines kept (not chunks tried) count toward 5; a chunk with any segment < 0.4 never reaches MiniGPT.
func TestNewsDigestKeepsTryingAndGatesEverySegment(t *testing.T) {
	words := func(w string, n int) string { return strings.TrimSpace(strings.Repeat(w+" ", n)) }
	var segments []Segment
	at := 0.0
	for _, w := range []string{"giá", "xăng", "mưa", "lũ", "bóng", "học", "thuế"} {
		segments = append(segments, seg(at, at+10, words(w, 25), 0.9))
		at += 20
	}
	// one chunk: mean 0.7 but one segment at 0.3
	segments = append(segments, seg(200, 205, words("điện", 10), 0.9), seg(205, 210, words("điện", 10), 0.9), seg(210, 215, words("điện", 10), 0.3))
	var prompts []string
	summarize := func(text string, _ int) (*SummaryResult, error) {
		prompts = append(prompts, text)
		w := strings.Fields(text)[0]
		if len(prompts) <= 5 {
			return &SummaryResult{Text: "Tin " + w + " có 99 điểm mới trong ngày."}, nil // 99 is invented: dropped
		}
		return &SummaryResult{Text: "Tin " + w + " được cập nhật trong ngày."}, nil
	}
	d, err := BuildDigest(GenreNews, "", segments, nil, summarize)
	if err != nil || len(prompts) != 7 || d.Summary != "Điểm tin:\n• Tin học được cập nhật trong ngày.\n• Tin thuế được cập nhật trong ngày." {
		t.Fatalf("%d %q %v", len(prompts), d.Summary, err)
	}
}

// G. The general paragraph is dropped when it states a number the transcript never said.
func TestGeneralDigestInventedNumber(t *testing.T) {
	transcript := strings.Repeat("ca sĩ hát ", 10)
	for text, want := range map[string]string{
		"Ca sĩ hát 12 bài liên tục.": "",
		"Ca sĩ hát rất hay.":         "Ca sĩ hát rất hay.",
	} {
		say := func(string, int) (*SummaryResult, error) { return &SummaryResult{Text: text}, nil }
		if d, _ := BuildDigest(GenreGeneral, transcript, nil, nil, say); d.Summary != want {
			t.Errorf("%q: %+v", text, d)
		}
	}
}

func TestNewsItemsSplitLongMonologue(t *testing.T) {
	var segments []Segment
	for i := 0; i < 10; i++ { // 10×20 words without pauses → split every ~80 words
		segments = append(segments, seg(float64(i*5), float64(i*5+5), strings.Repeat("tin ", 20), 0.9))
	}
	if items := newsItems(segments); len(items) != 3 || items[1].start != 20 {
		t.Fatalf("items %+v", items)
	}
}

func TestDigestNothingToSummarize(t *testing.T) {
	never := func(string, int) (*SummaryResult, error) { t.Fatal("noise must not reach MiniGPT"); return nil, nil }
	noisy := []Segment{seg(0, 3, "qwz xkcd frappe", 0.9), seg(10, 12, "ờ", 0.9)}
	clips := []AIClip{{StartTime: 1, EndTime: 5, AverageScore: 90}}
	for _, g := range []Genre{GenreNews, GenreGeneral} {
		d, err := BuildDigest(g, "qwz xkcd frappe ờ", noisy, clips, never)
		if err != nil || d.Summary != "" || len(d.Moments) != 0 { // no summary → no moments either
			t.Fatalf("%s: %+v %v", g, d, err)
		}
	}
	empty := func(string, int) (*SummaryResult, error) { return &SummaryResult{Text: " "}, nil }
	if d, _ := BuildDigest(GenreGeneral, strings.Repeat("ca sĩ hát ", 10), nil, clips, empty); d.Summary != "" || len(d.Moments) != 0 {
		t.Fatalf("empty MiniGPT text: %+v", d)
	}
}

func TestGeneralDigest(t *testing.T) {
	transcript := strings.Repeat("ca sĩ hát ", 10)
	segments := []Segment{seg(10, 14, "phút 23 ca sĩ hát rất hay vào lưới", 0.9)}
	summarize := func(text string, max int) (*SummaryResult, error) {
		return &SummaryResult{Text: "Đoạn tóm tắt.", Title: "Tiêu đề"}, nil
	}
	d, err := BuildDigest(GenreGeneral, transcript, segments, []AIClip{{StartTime: 12, EndTime: 13, AverageScore: 50}}, summarize)
	if err != nil || d.Summary != "Đoạn tóm tắt." || d.Title != "Tiêu đề" {
		t.Fatalf("%+v %v", d, err)
	}
	// general (incl. the_thao): no event labels, no match minute
	if !reflect.DeepEqual(d.Moments, []KeyMoment{{Timestamp: 12, Text: "Tình huống nổi bật: phút 23 ca sĩ hát rất hay vào lưới", Label: "Tình huống nổi bật", Quote: "phút 23 ca sĩ hát rất hay vào lưới"}}) {
		t.Fatalf("moments %+v", d.Moments)
	}
}

func TestDigestSummarizerError(t *testing.T) {
	boom := errors.New("ai down")
	fail := func(string, int) (*SummaryResult, error) { return nil, boom }
	news := []Segment{seg(0, 10, strings.Repeat("tin ", 25), 0.9)}
	if _, err := BuildDigest(GenreNews, "", news, nil, fail); !errors.Is(err, boom) {
		t.Fatalf("news: %v", err)
	}
	if _, err := BuildDigest(GenreGeneral, strings.Repeat("tin ", 25), nil, nil, fail); !errors.Is(err, boom) {
		t.Fatalf("general: %v", err)
	}
}

func TestFirstSentence(t *testing.T) {
	for in, want := range map[string]string{
		"- Giá vàng tăng 1.000 đồng. Thêm nữa":                      "Giá vàng tăng 1.000 đồng.",
		"Bộ Y tế họp khẩn tại TP. HCM về dịch sốt xuất huyết. Thêm": "Bộ Y tế họp khẩn tại TP. HCM về dịch sốt xuất huyết.",
		"Phỏng vấn ông Nguyễn Văn A. về giá xăng hôm nay. Thêm":     "Phỏng vấn ông Nguyễn Văn A. về giá xăng hôm nay.",
		"Ngắn. Câu này đủ dài hơn hai mươi ký tự. Thêm":             "Ngắn. Câu này đủ dài hơn hai mươi ký tự.",
		"3 người bị thương\nchi tiết":                               "3 người bị thương",
		"   ":                                                       "",
	} {
		if got := firstSentence(in); got != want {
			t.Errorf("%q: got %q", in, got)
		}
	}
}

// INT-67: football labels are AI suggestions; the editor confirms (or changes) each one, and the summary counts only those.
func TestEditMomentsAndRenderSummary(t *testing.T) {
	label := func(s string) *string { return &s }
	stored := []KeyMoment{
		{Timestamp: 100, SuggestedLabel: "Bàn thắng", Minute: "23", Quote: "phút 23 vào lưới"},
		{Timestamp: 300, SuggestedLabel: "Tình huống nguy hiểm", Quote: "cú sút dội cột dọc"},
		{Timestamp: 500, SuggestedLabel: "Bàn thắng", Minute: "70", Quote: "phút 70 vào lưới"},
	}
	for i := range stored {
		stored[i].Text = RenderMoment(stored[i])
	}
	for _, tc := range []struct {
		name    string
		picks   []MomentPick
		texts   []string
		summary string
	}{
		{"confirm all as suggested", []MomentPick{{100, label("Bàn thắng")}, {300, label("Tình huống nguy hiểm")}, {500, label("Bàn thắng")}},
			[]string{"Bàn thắng (phút 23): phút 23 vào lưới", "Tình huống nguy hiểm: cú sút dội cột dọc", "Bàn thắng (phút 70): phút 70 vào lưới"},
			"Trong 3 pha nổi bật đã xác nhận: 2 bàn thắng (phút 23, phút 70), 1 tình huống nguy hiểm."},
		{"changed label drops the minute", []MomentPick{{100, label("Cứu thua")}, {300, label("Bàn thắng")}},
			[]string{"Cứu thua: phút 23 vào lưới", "Bàn thắng: cú sút dội cột dọc"},
			"Trong 2 pha nổi bật đã xác nhận: 1 bàn thắng (5:00 trong video), 1 pha cứu thua."},
		{"removed moment is not counted", []MomentPick{{500, label("Bàn thắng")}},
			[]string{"Bàn thắng (phút 70): phút 70 vào lưới"},
			"Trong 1 pha nổi bật đã xác nhận: 1 bàn thắng (phút 70)."},
		{"kept but unconfirmed is listed, not counted", []MomentPick{{100, nil}, {300, label("Tình huống nguy hiểm")}},
			[]string{"Bàn thắng (phút 23): phút 23 vào lưới", "Tình huống nguy hiểm: cú sút dội cột dọc"},
			"Trong 1 pha nổi bật đã xác nhận: 1 tình huống nguy hiểm."},
		{"pick order does not matter", []MomentPick{{500, label("Thẻ đỏ")}, {100, label("Bàn thắng")}},
			[]string{"Bàn thắng (phút 23): phút 23 vào lưới", "Thẻ đỏ: phút 70 vào lưới"},
			"Trong 2 pha nổi bật đã xác nhận: 1 bàn thắng (phút 23), 1 thẻ đỏ."},
		{"nothing confirmed: no summary", []MomentPick{{100, nil}}, []string{"Bàn thắng (phút 23): phút 23 vào lưới"}, ""},
	} {
		got, err := EditMoments(GenreMatch, stored, tc.picks)
		if err != nil || !reflect.DeepEqual(texts(got), tc.texts) || RenderSummary(GenreMatch, got) != tc.summary {
			t.Errorf("%s: %v %q %q", tc.name, err, texts(got), RenderSummary(GenreMatch, got))
		}
	}
	for _, tc := range []struct {
		name  string
		genre Genre
		picks []MomentPick
	}{
		{"unknown timestamp", GenreMatch, []MomentPick{{101, nil}}},
		{"duplicate", GenreMatch, []MomentPick{{100, label("Bàn thắng")}, {100, nil}}},
		{"label outside the set", GenreMatch, []MomentPick{{100, label("Việt vị")}}},
		{"empty label", GenreMatch, []MomentPick{{100, label("")}}},
		{"label on a news line", GenreNews, []MomentPick{{100, label("Bàn thắng")}}},
		{"label on a general moment", GenreGeneral, []MomentPick{{100, label("Tình huống nổi bật")}}},
	} {
		if _, err := EditMoments(tc.genre, stored, tc.picks); !errors.Is(err, ErrMomentEdit) {
			t.Errorf("%s: %v", tc.name, err)
		}
	}
}

func TestNewsRemovalRebuildsDigest(t *testing.T) {
	lines := []KeyMoment{{Timestamp: 5, Quote: "Mưa lớn ở miền Trung."}, {Timestamp: 60, Quote: "Giá xăng giảm 300 đồng."}, {Timestamp: 90, Quote: "Bộ Y tế họp báo."}}
	got, err := EditMoments(GenreNews, lines, []MomentPick{{Timestamp: 5}, {Timestamp: 90}})
	if err != nil || RenderSummary(GenreNews, got) != "Điểm tin:\n• Mưa lớn ở miền Trung.\n• Bộ Y tế họp báo." || got[1].Text != "Bộ Y tế họp báo." {
		t.Fatalf("%v %+v", err, got)
	}
	if got, _ := EditMoments(GenreNews, lines, nil); RenderSummary(GenreNews, got) != "" {
		t.Fatalf("all lines removed: %+v", got)
	}
}

func TestMatchDigestQuotesNothingFromLowQualityTranscript(t *testing.T) {
	// INT-72: every word of the quote is a real syllable, but the whole draft is mostly not Vietnamese (quality < 0.7)
	segments := []Segment{
		seg(166, 169, "CÀ SỬ THỦA HÀN RẦN", 0.9),
		seg(170, 172, "qwz xk vbn", 0.9),
	}
	d := matchDigest(segments, []AIClip{{StartTime: 165, EndTime: 170, AverageScore: 60}})
	if q, _ := TranscriptQuality("CÀ SỬ THỦA HÀN RẦN qwz xk vbn"); q >= MinTranscriptQuality {
		t.Fatalf("fixture must be low quality, got %v", q)
	}
	if len(d.Moments) != 1 || d.Moments[0].Text != "Tình huống nổi bật" || d.Moments[0].Quote != "" {
		t.Fatalf("low-quality transcript quoted: %+v", d.Moments)
	}
}
