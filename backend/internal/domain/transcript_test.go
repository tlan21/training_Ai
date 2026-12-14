package domain

import (
	"math"
	"strings"
	"testing"
)

func TestTranscriptGuards(t *testing.T) {
	if Summarizable("R I") || Summarizable("  ") || !Summarizable(strings.Repeat("từ ", MinSummaryWords)) {
		t.Fatal("summary word floor")
	}
	if q, ok := TranscriptQuality("Bàn thắng, phút 90+2!"); !ok || q != 1 {
		t.Fatalf("vietnamese quality %v %v", q, ok)
	}
	if q, _ := TranscriptQuality("zidane mbappé magnifique incroyable quelle frappe"); q >= MinTranscriptQuality {
		t.Fatalf("foreign draft scored %v", q)
	}
	if _, ok := TranscriptQuality(" ... "); ok {
		t.Fatal("no words must be not ok")
	}
	if Summarizable(strings.Repeat("qwz ", MinSummaryWords)) {
		t.Fatal("low quality transcript summarized")
	}
	got := SpokenSegments([]Segment{{SegmentIndex: 0, Text: ""}, {SegmentIndex: 1, Text: " R "}, {SegmentIndex: 2, Text: " "}, {SegmentIndex: 3, Text: "bàn thắng"}})
	if len(got) != 2 || got[0].Text != " R " || got[0].SegmentIndex != 0 || got[1].SegmentIndex != 1 {
		t.Fatalf("spoken segments %+v", got)
	}
}

func TestSubtitleCues(t *testing.T) {
	// INT-72: CTC pieces split at every 200 ms pause flashed for < 1 s; cues merge close pieces and stay readable.
	bl, low := "blacklist", "low_confidence"
	long := strings.Repeat("a", 50)
	in := []Segment{
		{StartTime: 0, EndTime: 0.3, Text: "AB", Confidence: 0.5},
		{StartTime: 0.5, EndTime: 0.8, Text: "CD", Confidence: 0.9, Warning: &bl}, // gap 0.2 s → same cue
		{StartTime: 3, EndTime: 3.2, Text: "E", Confidence: 0.7, Warning: &low},
		{StartTime: 4.3, EndTime: 4.5, Text: "F", Confidence: 0.7}, // gap 1.1 s → new cue, caps E
		{StartTime: 10, EndTime: 10.5, Text: long, Confidence: 0.6},
		{StartTime: 10.6, EndTime: 11, Text: long[:40], Confidence: 0.6}, // would exceed 80 runes
		{StartTime: 20, EndTime: 26.5, Text: "G", Confidence: 0.6},
		{StartTime: 26.6, EndTime: 27.5, Text: "H", Confidence: 0.6}, // would exceed 7 s
	}
	got := SubtitleCues(in)
	want := []Segment{
		{SegmentIndex: 0, StartTime: 0, EndTime: 1.5, Text: "AB CD", Confidence: 0.7, Warning: &bl},
		{SegmentIndex: 1, StartTime: 3, EndTime: 4.25, Text: "E", Confidence: 0.7, Warning: &low},
		{SegmentIndex: 2, StartTime: 4.3, EndTime: 5.8, Text: "F", Confidence: 0.7},
		{SegmentIndex: 3, StartTime: 10, EndTime: 10.55, Text: long, Confidence: 0.6},
		{SegmentIndex: 4, StartTime: 10.6, EndTime: 13.27, Text: long[:40], Confidence: 0.6}, // 40 runes / 15 cps = 2.67 s
		{SegmentIndex: 5, StartTime: 20, EndTime: 26.5, Text: "G", Confidence: 0.6},
		{SegmentIndex: 6, StartTime: 26.6, EndTime: 28.1, Text: "H", Confidence: 0.6},
	}
	if len(got) != len(want) {
		t.Fatalf("cues %+v", got)
	}
	for i := range want {
		g, w := got[i], want[i]
		if g.SegmentIndex != w.SegmentIndex || g.Text != w.Text || math.Abs(g.StartTime-w.StartTime) > 1e-9 || math.Abs(g.EndTime-w.EndTime) > 0.01 ||
			math.Abs(g.Confidence-w.Confidence) > 0.01 || (g.Warning == nil) != (w.Warning == nil) || (g.Warning != nil && *g.Warning != *w.Warning) {
			t.Fatalf("cue %d = %+v, want %+v", i, g, w)
		}
	}
	if len(SubtitleCues(nil)) != 0 {
		t.Fatal("empty input")
	}
}
