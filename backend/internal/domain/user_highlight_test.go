package domain

import (
	"testing"
	"time"
)

func TestHighlightSegmentsKeepsBestWithinLimitInSourceOrder(t *testing.T) {
	proposals := []AIClip{
		{StartTime: 0, EndTime: 100, AverageScore: 60},
		{StartTime: 200, EndTime: 290, AverageScore: 90},
		{StartTime: 400, EndTime: 480, AverageScore: 80},
		{StartTime: 500, EndTime: 510, AverageScore: 70},
	}
	got := HighlightSegments(proposals, 600, 180)
	// 90 (90 s) + 80 (80 s) = 170; 70 (10 s) fits -> 180; 60 (100 s) does not.
	want := []ClipSourceSegment{{200, 290}, {400, 480}, {500, 510}}
	if len(got) != len(want) {
		t.Fatalf("got %v want %v", got, want)
	}
	for i := range want {
		if got[i] != want[i] {
			t.Fatalf("got %v want %v", got, want)
		}
	}
}

func TestHighlightSegmentsTrimsSingleLongProposalAndClampsDuration(t *testing.T) {
	got := HighlightSegments([]AIClip{{StartTime: 10, EndTime: 1000, AverageScore: 50}, {StartTime: 5, EndTime: 5}}, 400, 180)
	if len(got) != 1 || got[0] != (ClipSourceSegment{10, 190}) {
		t.Fatalf("got %v", got)
	}
	if got := HighlightSegments(nil, 400, 180); len(got) != 0 {
		t.Fatalf("empty proposals -> %v", got)
	}
}

func TestHighlightState(t *testing.T) {
	now := time.Now()
	clipID, code := "clp_1", "NO_AI_HIGHLIGHTS"
	tooLong, invalid, other := VideoTooLongPrefix+": 2000s", "preprocess: invalid video: x", "stage=embedding: boom"
	started := &UserHighlight{StartedAt: &now}
	withClip := &UserHighlight{StartedAt: &now, ClipID: &clipID}
	cases := []struct {
		name   string
		h      *UserHighlight
		job    *ProcessingJob
		clip   *Clip
		status string
		code   string
	}{
		{"awaiting", &UserHighlight{}, nil, nil, HighlightAwaitingUpload, ""},
		{"own error wins", &UserHighlight{StartedAt: &now, ErrorCode: &code}, &ProcessingJob{Status: JobCompleted}, nil, HighlightFailed, code},
		{"queued", started, nil, nil, HighlightProcessing, ""},
		{"running", started, &ProcessingJob{Status: JobRunning, Progress: 50}, nil, HighlightProcessing, ""},
		{"too long", started, &ProcessingJob{Status: JobFailed, ErrorLog: &tooLong}, nil, HighlightFailed, "VIDEO_TOO_LONG"},
		{"unsupported", started, &ProcessingJob{Status: JobFailed, ErrorLog: &invalid}, nil, HighlightFailed, "VIDEO_UNSUPPORTED"},
		{"other failure", started, &ProcessingJob{Status: JobFailed, ErrorLog: &other}, nil, HighlightFailed, "PROCESSING_FAILED"},
		{"job done, no clip yet", started, &ProcessingJob{Status: JobCompleted}, nil, HighlightCompiling, ""},
		{"cutting", withClip, &ProcessingJob{Status: JobCompleted}, &Clip{Status: ClipProcessing}, HighlightCompiling, ""},
		{"ready", withClip, &ProcessingJob{Status: JobCompleted}, &Clip{Status: ClipDraft}, HighlightReady, ""},
		{"cut failed", withClip, &ProcessingJob{Status: JobCompleted}, &Clip{Status: ClipRejected}, HighlightFailed, "CLIP_FAILED"},
		{"clip gone", withClip, &ProcessingJob{Status: JobCompleted}, nil, HighlightFailed, "CLIP_FAILED"},
	}
	for _, c := range cases {
		got := HighlightState(c.h, c.job, c.clip)
		gotCode := ""
		if got.ErrorCode != nil {
			gotCode = *got.ErrorCode
		}
		if got.Status != c.status || gotCode != c.code {
			t.Errorf("%s: got %s/%s want %s/%s", c.name, got.Status, gotCode, c.status, c.code)
		}
	}
	if p := HighlightState(started, &ProcessingJob{Status: JobRunning, Progress: 50}, nil).Progress; p != 45 {
		t.Errorf("progress scaled to 90%%: got %d", p)
	}
}

func TestFillHighlight(t *testing.T) {
	scores := make([]SecondScore, 300)
	for i := range scores {
		scores[i] = SecondScore{Second: i, Score: 10}
	}
	for i, s := range map[int]float64{176: 99, 20: 90, 100: 80, 250: 70, 299: 60, 5: 55, 200: 50, 60: 45} {
		scores[i].Score = s
	}
	total := func(s []ClipSourceSegment) (t float64) {
		for _, r := range s {
			t += r.EndTime - r.StartTime
		}
		return t
	}
	seed := []ClipSourceSegment{{174, 181}}
	got := FillHighlight(seed, scores, 300, 60, 10)
	// 176 is already covered (7 s); windows around 20, 100, 250 (+30), 299 clamped to 300 (+5.5), 5 (+10) = 52.5 s,
	// then 200 (+10) = 62.5 s >= 60 -> stop before 60 (score 45).
	want := []ClipSourceSegment{{0.5, 10.5}, {15.5, 25.5}, {95.5, 105.5}, {174, 181}, {195.5, 205.5}, {245.5, 255.5}, {294.5, 300}}
	if len(got) != len(want) {
		t.Fatalf("got %v want %v", got, want)
	}
	for i := range want {
		if got[i] != want[i] {
			t.Fatalf("got %v want %v", got, want)
		}
	}
	if tt := total(got); tt < 60 || tt > 70 || !ValidSourceSegments(got, 300) {
		t.Fatalf("total %.1f valid=%v", tt, ValidSourceSegments(got, 300))
	}
	long := []ClipSourceSegment{{0, 70}}
	if got := FillHighlight(long, scores, 300, 60, 10); len(got) != 1 || got[0] != long[0] {
		t.Fatalf("long enough must stay: %v", got)
	}
	if got := FillHighlight(nil, scores, 300, 60, 10); len(got) != 0 {
		t.Fatalf("no AI segment must stay empty: %v", got)
	}
	short := FillHighlight([]ClipSourceSegment{{2, 5}}, scores[:40], 40, 60, 10)
	if tt := total(short); tt > 40 || !ValidSourceSegments(short, 40) {
		t.Fatalf("40 s video: %v (%.1f s)", short, tt)
	}
	zero := FillHighlight([]ClipSourceSegment{{2, 5}}, []SecondScore{{Second: 30, Score: 0}}, 100, 60, 10)
	if len(zero) != 1 {
		t.Fatalf("zero scores must not be added: %v", zero)
	}
}
