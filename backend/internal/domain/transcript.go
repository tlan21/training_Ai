package domain

import (
	_ "embed"
	"math"
	"strings"
	"unicode"
	"unicode/utf8"
)

// MinSummaryWords: MiniGPT invents news-style text from near-empty input (e.g. crowd noise, non-Vietnamese speech),
// so a summary is only requested when the transcript has real speech.
// ponytail: fixed word floor; make it a setting if editors need per-category tuning.
const MinSummaryWords = 20

// MinTranscriptQuality: below this share of known Vietnamese syllables the ASR draft is mostly invented words
// (Vietnamese-only ASR on foreign-language or crowd audio), so it is flagged and not summarized.
const MinTranscriptQuality = 0.7

//go:embed vi_syllables.txt
var viSyllablesText string

// viSyllables: lowercase NFC syllable inventory from the VIVOS corpus transcripts.
var viSyllables = func() map[string]bool {
	m := map[string]bool{}
	for _, s := range strings.Fields(viSyllablesText) {
		m[s] = true
	}
	return m
}()

// TranscriptQuality returns the share of words that are known Vietnamese syllables (numbers count as known);
// ok is false when the text has no words.
// ponytail: no Unicode normalization; ASR output and browser input are NFC, add norm.NFC if NFD text shows up.
func TranscriptQuality(text string) (quality float64, ok bool) {
	known, total := 0, 0
	for _, w := range strings.Fields(strings.ToLower(text)) {
		w = strings.TrimFunc(w, func(r rune) bool { return !unicode.IsLetter(r) && !unicode.IsDigit(r) })
		if w == "" {
			continue
		}
		total++
		if viSyllables[w] || strings.IndexFunc(w, unicode.IsLetter) < 0 {
			known++
		}
	}
	if total == 0 {
		return 0, false
	}
	return float64(known) / float64(total), true
}

// QualityText is the text quality checks judge: the acoustic-only draft when the line came from beam + LM decoding, else Text.
func (s Segment) QualityText() string {
	if s.DraftText != "" {
		return s.DraftText
	}
	return s.Text
}

// QualityTranscript: transcript to judge for summarizability — the segments' QualityText when any line carries a draft, else transcript.
func QualityTranscript(transcript string, segments []Segment) string {
	texts, drafts := make([]string, 0, len(segments)), false
	for _, s := range segments {
		texts = append(texts, s.QualityText())
		drafts = drafts || s.DraftText != ""
	}
	if !drafts {
		return transcript
	}
	return strings.Join(texts, " ")
}

func Summarizable(transcript string) bool {
	q, _ := TranscriptQuality(transcript)
	return len(strings.Fields(transcript)) >= MinSummaryWords && q >= MinTranscriptQuality
}

// SpokenSegments drops ASR chunks without speech and renumbers the rest, so editors see no empty rows carrying a
// confidence score. No speech = empty (silence/crowd) or only stray single letters ("N", "Y C": the Vietnamese-only ASR
// on crowd noise or foreign commentary, INT-73).
func SpokenSegments(segments []Segment) []Segment {
	out := make([]Segment, 0, len(segments))
	for _, s := range segments {
		if strayLetters(s.Text) {
			continue
		}
		s.SegmentIndex = len(out)
		out = append(out, s)
	}
	return out
}

// strayLetters: no word longer than one letter or digit (empty text included).
func strayLetters(text string) bool {
	for _, w := range strings.Fields(text) {
		if utf8.RuneCountInString(strings.TrimFunc(w, func(r rune) bool { return !unicode.IsLetter(r) && !unicode.IsDigit(r) })) > 1 {
			return false
		}
	}
	return true
}

// Subtitle cue rules (INT-72): CTC splits at every 200 ms pause and ends a piece on its last letter, so half the pieces flashed
// for < 1 s. ponytail: fixed reading rules; make them settings if editors ask.
const (
	cueMergeGap   = 1.0  // s: pieces closer than this share one line
	cueMaxRunes   = 80   // two short subtitle lines
	cueMaxSeconds = 7.0  // longest single cue
	cueMinSeconds = 1.5  // shortest time on screen
	cueReadCPS    = 15.0 // comfortable reading speed, characters per second
	cueNextGap    = 0.05 // s kept before the next cue
)

// SubtitleCues merges close ASR pieces into readable lines and keeps each on screen long enough to read, never past the next
// line and never shorter than the speech it covers. Machine drafts only; editor-saved subtitles are stored as typed.
func SubtitleCues(segments []Segment) []Segment {
	out := make([]Segment, 0, len(segments))
	weight := 0.0 // runes behind the current cue's confidence
	for _, s := range segments {
		n := float64(utf8.RuneCountInString(s.Text))
		if k := len(out) - 1; k >= 0 && s.StartTime-out[k].EndTime < cueMergeGap &&
			utf8.RuneCountInString(out[k].Text)+1+int(n) <= cueMaxRunes && s.EndTime-out[k].StartTime <= cueMaxSeconds {
			c := &out[k]
			if c.DraftText != "" || s.DraftText != "" {
				c.DraftText = strings.TrimSpace(c.QualityText() + " " + s.QualityText())
			}
			c.Text += " " + s.Text
			c.EndTime = math.Max(c.EndTime, s.EndTime)
			if weight+n > 0 {
				c.Confidence = (c.Confidence*weight + s.Confidence*n) / (weight + n)
			}
			weight += n
			if s.Warning != nil && (c.Warning == nil || *s.Warning == "blacklist") {
				c.Warning = s.Warning
			}
			continue
		}
		s.SegmentIndex = len(out)
		out = append(out, s)
		weight = n
	}
	for i := range out {
		c := &out[i]
		end := c.StartTime + math.Max(cueMinSeconds, float64(utf8.RuneCountInString(c.Text))/cueReadCPS)
		if i+1 < len(out) {
			end = math.Min(end, out[i+1].StartTime-cueNextGap)
		}
		c.EndTime = math.Max(c.EndTime, end)
	}
	return out
}
