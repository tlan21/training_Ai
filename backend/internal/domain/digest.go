package domain

import (
	"errors"
	"fmt"
	"math"
	"regexp"
	"sort"
	"strconv"
	"strings"
	"unicode"
	"unicode/utf8"
)

// Genre picks how the AI summary draft is built (INT-67). Every result stays a draft an editor approves in the CMS.
type Genre string

const (
	GenreMatch   Genre = "match"   // football only: key moments from highlight clips + commentary keywords
	GenreNews    Genre = "news"    // news: one MiniGPT line per news item
	GenreGeneral Genre = "general" // other (incl. non-football sports): one MiniGPT paragraph + highlight moments
)

const (
	maxMoments     = 6
	momentPadding  = 5.0  // seconds of commentary read before/after a highlight clip
	mergeGap       = 2.0  // clips overlapping or this close are one play (inference merge_gap splits)
	maxMergedClip  = 60.0 // a merged window never grows past this: dense highlights must not chain into one moment
	collapseWindow = 30.0 // same label again ≤ 30 s after the previous one ended = the same event (replay, celebration)
	minTrustedConf = 0.6
	minSegmentConf = 0.4 // news: no segment of a chunk sent to MiniGPT may be below this
	maxQuoteRunes  = 90
	maxNewsItems   = 5
	newsGapSeconds = 2.5
	newsItemWords  = 80
	negationBytes  = 48 // ~5 Vietnamese words each side of a keyword
	minLineRunes   = 20 // a news line is never cut shorter than this
)

// ResolveGenre: the category assigned on the video wins; the ViT class (bong_da/the_thao/ca_nhac/tin_tuc) is the fallback.
// Only football gets event labels and match minutes; other sports (the_thao) use the general digest.
func ResolveGenre(categoryName, vitSuggestion *string) Genre {
	key := ""
	if categoryName != nil && strings.TrimSpace(*categoryName) != "" {
		key = *categoryName
	} else if vitSuggestion != nil {
		key = *vitSuggestion
	}
	switch strings.ToLower(strings.TrimSpace(key)) {
	case "bóng đá", "bong_da":
		return GenreMatch
	case "tin tức", "tin_tuc":
		return GenreNews
	}
	return GenreGeneral
}

type Digest struct {
	Summary string
	Title   string
	Moments []KeyMoment
}

type SummarizeFunc func(text string, maxTokens int) (*SummaryResult, error)

// BuildDigest never invents facts: suggested labels, minutes and quotes come only from trusted segments; a match minute
// only when the segment naming the event says "phút N". Football: moments only, summary "" until an editor confirms labels
// (RenderSummary); football without highlight clips: a quote draft (quoteSummary). News/general: empty summary = nothing worth drafting, and then no moments either.
func BuildDigest(genre Genre, transcript string, segments []Segment, clips []AIClip, summarize SummarizeFunc) (Digest, error) {
	switch genre {
	case GenreMatch:
		if len(clips) == 0 {
			return Digest{Summary: quoteSummary(transcript, segments)}, nil
		}
		return matchDigest(segments, clips), nil
	case GenreNews:
		return newsDigest(segments, summarize)
	}
	if !Summarizable(QualityTranscript(transcript, segments)) {
		return Digest{}, nil
	}
	res, err := summarize(transcript, 256)
	if err != nil {
		return Digest{}, err
	}
	if strings.TrimSpace(res.Text) == "" || !numbersFrom(transcript, res.Text+" "+res.Title) { // an invented number drops it
		return Digest{}, nil
	}
	return Digest{Summary: res.Text, Title: res.Title, Moments: renderMoments(highlightMoments(segments, clips, false), false)}, nil
}

type matchEvent struct {
	label, noun string // moment label, noun used in the count line
	keywords    []string
	guarded     bool // a negation near the keyword drops the label
}

// Order = priority when one window has several keywords. Last entry is the no-keyword default.
var matchEvents = []matchEvent{
	{"Bàn thắng", "bàn thắng", []string{"vào lưới", "bàn thắng", "ghi bàn", "lập công", "gỡ hòa", "gỡ hoà", "nâng tỉ số", "nâng tỷ số", "mở tỉ số", "mở tỷ số", "rút ngắn tỉ số", "rút ngắn tỷ số", "bàn gỡ"}, true},
	{"Phạt đền", "quả phạt đền", []string{"phạt đền", "penalty", "chấm 11m", "chấm 11 mét"}, true},
	{"Thẻ đỏ", "thẻ đỏ", []string{"thẻ đỏ"}, true},
	{"Thẻ vàng", "thẻ vàng", []string{"thẻ vàng"}, true},
	{"Cứu thua", "pha cứu thua", []string{"cứu thua", "cản phá", "thủ môn đẩy", "đẩy bóng ra", "đấm bóng"}, true},
	{"Tình huống nguy hiểm", "tình huống nguy hiểm", []string{"dứt điểm", "cú sút", "cột dọc", "xà ngang", "cơ hội", "nguy hiểm", "đánh đầu", "sút xa"}, false},
	{"Tình huống nổi bật", "tình huống nổi bật", nil, false},
}

var defaultEvent = len(matchEvents) - 1

// negations near a guarded keyword (same segment, or anywhere in the next trusted segment of the clip window):
// "bàn thắng không được công nhận", "VAR hủy", "từ chối quả phạt đền", "lẽ ra phải nhận thẻ đỏ", "bỏ lỡ cơ hội ghi bàn",
// "giơ cờ", "bàn thắng bị xóa"; wishes and stats ("cần một bàn thắng", "ghi bàn nhiều nhất", "vua phá lưới") and card
// recaps ("đã có thẻ vàng từ hiệp một"). A missed or denied event can still be a dangerous moment.
// ponytail: phrase list in a byte window, no parsing; "không thể tin nổi, bàn thắng" is under-labelled (safe side).
var negations = []string{"không", "chưa", "từ chối", "hủy", "huỷ", "bị hủy", "bị huỷ", "xóa", "xoá", "gạch", "giơ cờ", "việt vị",
	"lẽ ra", "suýt", "tìm kiếm", "bỏ lỡ", "đi chệch", "ra ngoài", "cơ hội", "cần", "chờ đợi", "nhiều nhất", "vua phá lưới", "đã có thẻ"}

// Phrases that contain an event keyword but never name that event ("khu phạt đền" = penalty area); removed before matching.
var notEvents = strings.NewReplacer("khu vực phạt đền", " ", "khu phạt đền", " ", "vòng phạt đền", " ", "vòng cấm", " ")

// A segment recapping an earlier play labels nothing: the clip it sits in is not that event.
var recapCues = []string{"xem lại", "pha lặp lại", "quay chậm", "trước đó", "sau bàn thắng", "đã ghi", "từ phút"}

type moment struct {
	at, end       float64
	event         int
	minute, quote string
}

// matchDigest: AI suggestions only. Labels stay "" and unconfirmed, so the summary is "" until an editor confirms.
// ponytail: the keyword heuristics below are only a hint for the editor now, not a published claim.
func matchDigest(segments []Segment, clips []AIClip) Digest {
	// INT-72: per-segment checks pass strings of real syllables that mean nothing ("CÀ SỬ THỦA HÀN RẦN") when the whole draft is
	// mostly invented words, so a low-quality transcript (the transcript_quality editors see) quotes and labels nothing.
	texts := make([]string, 0, len(segments))
	for _, s := range segments {
		texts = append(texts, s.QualityText())
	}
	if q, ok := TranscriptQuality(strings.Join(texts, " ")); !ok || q < MinTranscriptQuality {
		segments = nil
	}
	return Digest{Moments: renderMoments(highlightMoments(segments, clips, true), true)}
}

const (
	quotePrefix   = "Trích phụ đề:\n• "
	maxQuoteLines = 4
	minQuoteWords = 8
)

// quoteSummary (INT-73): football with no highlight clip (talk show, pre-match analysis) has no moment to confirm, so the
// draft is up to 4 trusted subtitle lines, one per quarter of the speech (most real syllables, then longest), in video
// order. Quotes only: MiniGPT invented teams and scores on such a video, so no model writes here.
func quoteSummary(transcript string, segments []Segment) string {
	if len(segments) == 0 || !Summarizable(QualityTranscript(transcript, segments)) {
		return ""
	}
	type pick struct {
		text    string
		quality float64
		words   int
	}
	start, span := segments[0].StartTime, math.Max(segments[len(segments)-1].EndTime-segments[0].StartTime, 1)
	picks := make([]pick, maxQuoteLines)
	for _, s := range segments {
		p := pick{text: strings.Join(strings.Fields(s.Text), " ")}
		p.words = len(strings.Fields(p.text))
		p.quality, _ = TranscriptQuality(s.QualityText())
		if p.words < minQuoteWords || !trusted(s) {
			continue
		}
		k := min(maxQuoteLines-1, int(maxQuoteLines*(s.StartTime-start)/span))
		if b := picks[k]; p.quality > b.quality || (p.quality == b.quality && p.words > b.words) {
			picks[k] = p
		}
	}
	var lines []string
	for _, p := range picks {
		if p.text != "" {
			lines = append(lines, p.text)
		}
	}
	if len(lines) == 0 {
		return ""
	}
	return quotePrefix + strings.Join(lines, "\n• ")
}

// IsQuoteSummary: the summary is a quote draft (football without moments), so there are no moments to rebuild it from.
func IsQuoteSummary(summary string) bool { return strings.HasPrefix(summary, quotePrefix) }

// highlightMoments: merged clips, top by score, in video order, read with the trusted commentary around each one.
func highlightMoments(segments []Segment, clips []AIClip, match bool) []moment {
	top := mergeClips(clips)
	sort.SliceStable(top, func(i, j int) bool { return top[i].AverageScore > top[j].AverageScore })
	if len(top) > maxMoments {
		top = top[:maxMoments]
	}
	sort.SliceStable(top, func(i, j int) bool { return top[i].StartTime < top[j].StartTime })
	out := make([]moment, 0, len(top))
	for _, c := range top {
		m := moment{at: c.StartTime, end: c.EndTime, event: defaultEvent}
		var in []int // trusted segments whose midpoint is in the padded window, in order
		for i, s := range segments {
			if mid := (s.StartTime + s.EndTime) / 2; mid >= c.StartTime-momentPadding && mid <= c.EndTime+momentPadding && trusted(s) {
				in = append(in, i)
			}
		}
		var best *Segment
		for k, i := range in {
			s := segments[i]
			if match {
				e := eventFor(s.Text)
				if e < defaultEvent && matchEvents[e].guarded && k+1 < len(in) && negated(strings.ToLower(segments[in[k+1]].Text)) {
					continue // "vào lưới rồi" + "nhưng trọng tài biên giơ cờ": no label, and no quote hiding the denial
				}
				if e < m.event { // label, minute and quote all from the segment naming the event
					m.event, m.minute, best = e, matchMinute(s.Text), &segments[i]
					continue
				}
			}
			if m.event == defaultEvent && (best == nil || s.Confidence > best.Confidence) {
				best = &segments[i]
			}
		}
		if best != nil {
			m.quote = shorten(best.Text)
		}
		out = append(out, m)
	}
	return collapse(out)
}

// mergeClips joins clips that overlap or are ≤ mergeGap apart (one play, one moment), up to maxMergedClip long.
func mergeClips(clips []AIClip) []AIClip {
	sorted := append([]AIClip(nil), clips...)
	sort.SliceStable(sorted, func(i, j int) bool { return sorted[i].StartTime < sorted[j].StartTime })
	var out []AIClip
	for _, c := range sorted {
		if n := len(out); n > 0 && c.StartTime-out[n-1].EndTime <= mergeGap && math.Max(out[n-1].EndTime, c.EndTime)-out[n-1].StartTime <= maxMergedClip {
			out[n-1].EndTime = math.Max(out[n-1].EndTime, c.EndTime)
			out[n-1].AverageScore = math.Max(out[n-1].AverageScore, c.AverageScore)
			continue
		}
		out = append(out, c)
	}
	return out
}

// collapse drops a moment repeating an earlier label (replay, celebration): ≤ collapseWindow after the earlier one ended,
// or the same stated minute at any distance (a recap at half time). Two different stated minutes are never merged.
// The earlier timestamp stays; minute+quote come from whichever of the two has more evidence.
// Two moments never share a timestamp (it is the moment's id in the CMS): the one with more evidence, then the more
// specific label, is kept.
func collapse(moments []moment) []moment {
	evidence := func(m moment) int {
		n := 0
		if m.minute != "" {
			n += 2
		}
		if m.quote != "" {
			n++
		}
		return n
	}
	var out []moment
next:
	for _, m := range moments {
		if n := len(out); n > 0 && out[n-1].at == m.at { // input is in start order, so a shared start is the last kept one
			o := &out[n-1]
			if e, oe := evidence(m), evidence(*o); e > oe || (e == oe && m.event < o.event) {
				o.event, o.minute, o.quote = m.event, m.minute, m.quote
			}
			o.end = math.Max(o.end, m.end)
			continue
		}
		for i := len(out) - 1; i >= 0; i-- {
			o := &out[i]
			if o.event != m.event || (o.minute != "" && m.minute != "" && o.minute != m.minute) {
				continue
			}
			if m.at-o.end <= collapseWindow || (m.minute != "" && m.minute == o.minute) {
				if evidence(m) > evidence(*o) {
					o.minute, o.quote = m.minute, m.quote
				}
				o.end = math.Max(o.end, m.end)
				continue next
			}
		}
		out = append(out, m)
	}
	return out
}

func renderMoments(moments []moment, match bool) []KeyMoment {
	out := make([]KeyMoment, 0, len(moments))
	for _, m := range moments {
		k := KeyMoment{Timestamp: m.at, Quote: m.quote}
		if match {
			k.SuggestedLabel, k.Minute = matchEvents[m.event].label, m.minute
		} else {
			k.Label = matchEvents[defaultEvent].label // general: a fixed, non-event label, nothing to confirm
		}
		k.Text = RenderMoment(k)
		out = append(out, k)
	}
	return out
}

// RenderMoment: label (the AI suggestion while unconfirmed) + " (phút X)" + ": quote"; a news line is its quote.
// The minute belongs to the segment that suggested the label, so it is shown only while the label is that suggestion.
func RenderMoment(m KeyMoment) string {
	label := m.Label
	if label == "" {
		label = m.SuggestedLabel
	}
	if label == "" {
		return m.Quote
	}
	if m.Minute != "" && label == m.SuggestedLabel {
		label += " (phút " + m.Minute + ")"
	}
	if m.Quote != "" {
		label += ": " + m.Quote
	}
	return label
}

// RenderSummary rebuilds the summary from moments. Football counts confirmed moments only, with their confirmed labels;
// news lists the remaining lines; general (MiniGPT paragraph) has nothing to rebuild from and returns "".
func RenderSummary(genre Genre, moments []KeyMoment) string {
	switch genre {
	case GenreNews:
		var lines []string
		for _, m := range moments {
			lines = append(lines, m.Quote)
		}
		if len(lines) == 0 {
			return ""
		}
		return "Điểm tin:\n• " + strings.Join(lines, "\n• ")
	case GenreMatch:
		counts := map[string]int{}
		var goals []string
		n := 0
		for _, m := range moments {
			if !m.Confirmed {
				continue
			}
			n++
			counts[m.Label]++
			if m.Label == matchEvents[0].label {
				if m.Minute != "" && m.Label == m.SuggestedLabel {
					goals = append(goals, "phút "+m.Minute)
				} else {
					goals = append(goals, videoTime(m.Timestamp)+" trong video") // video time, never presented as match minute
				}
			}
		}
		if n == 0 {
			return ""
		}
		var parts []string
		for i, e := range matchEvents {
			if counts[e.label] == 0 {
				continue
			}
			part := fmt.Sprintf("%d %s", counts[e.label], e.noun)
			if i == 0 {
				part += " (" + strings.Join(goals, ", ") + ")"
			}
			parts = append(parts, part)
		}
		// Scope stated up front: the counts cover the highlights shown, never the whole match.
		return fmt.Sprintf("Trong %d pha nổi bật đã xác nhận: %s.", n, strings.Join(parts, ", "))
	}
	return ""
}

// IsMatchLabel: the labels an editor may confirm on a football moment.
func IsMatchLabel(label string) bool {
	for _, e := range matchEvents {
		if e.label == label {
			return true
		}
	}
	return false
}

// MomentPick is one moment the editor keeps (by its stored timestamp), optionally confirming its football label.
type MomentPick struct {
	Timestamp float64
	Label     *string
}

var ErrMomentEdit = errors.New("key_moments may only keep stored moments once; labels only on football moments, from the allowed set")

// EditMoments keeps the picked stored moments (video order), confirms the given labels and re-renders each text.
// Unknown or repeated timestamps, a label outside the set, or a label on a non-football moment → ErrMomentEdit.
// A pick without a label keeps that moment as it is.
func EditMoments(genre Genre, stored []KeyMoment, picks []MomentPick) ([]KeyMoment, error) {
	known := map[float64]bool{}
	for _, m := range stored {
		known[m.Timestamp] = true
	}
	picked := map[float64]*string{}
	for _, p := range picks {
		if _, dup := picked[p.Timestamp]; dup || !known[p.Timestamp] || (p.Label != nil && (genre != GenreMatch || !IsMatchLabel(*p.Label))) {
			return nil, ErrMomentEdit
		}
		picked[p.Timestamp] = p.Label
	}
	out := make([]KeyMoment, 0, len(picks))
	for _, m := range stored {
		label, ok := picked[m.Timestamp]
		if !ok {
			continue
		}
		if label != nil {
			m.Label, m.Confirmed = *label, true
		}
		m.Text = RenderMoment(m)
		out = append(out, m)
	}
	return out, nil
}

// eventFor labels one segment: the first event whose keyword is said with no negation nearby; a recap labels nothing.
func eventFor(text string) int {
	text = notEvents.Replace(strings.ToLower(text))
	if containsAny(text, recapCues) {
		return defaultEvent
	}
	for i, e := range matchEvents[:defaultEvent] {
		if said(text, e) {
			return i
		}
	}
	return defaultEvent
}

func said(text string, e matchEvent) bool {
	found := false
	for _, k := range e.keywords {
		for at := 0; ; {
			i := strings.Index(text[at:], k)
			if i < 0 {
				break
			}
			i += at
			at = i + len(k)
			if e.guarded && negated(text[max(0, i-negationBytes):min(len(text), at+negationBytes)]) {
				return false
			}
			found = true
		}
	}
	return found
}

func negated(near string) bool { return containsAny(near, negations) }

func containsAny(text string, phrases []string) bool {
	for _, p := range phrases {
		if strings.Contains(text, p) {
			return true
		}
	}
	return false
}

// ponytail: confidence + syllable check per segment; a misheard digit in a confident segment still slips through.
func trusted(s Segment) bool {
	q, ok := TranscriptQuality(s.QualityText())
	return s.Confidence >= minTrustedConf && ok && q >= MinTranscriptQuality
}

var minuteRe = regexp.MustCompile(`(?:^|[^\p{L}\d])phút(?:\s+thứ)?\s+(\d+)(?:\s*\+\s*(\d+))?`)

// Words right before "phút N" that make it a duration, an estimate, a range or a relative time, not the minute of an
// event; also number words ("sau chín mươi phút 2 đội...": "mươi phút" is a duration and "2" is not a minute).
var notMinute = map[string]bool{"còn": true, "thêm": true, "hơn": true, "khoảng": true, "từ": true, "đến": true, "tới": true,
	"trước": true, "sau": true, "một": true, "hai": true, "ba": true, "bốn": true, "tư": true, "năm": true, "lăm": true,
	"sáu": true, "bảy": true, "tám": true, "chín": true, "mười": true, "mươi": true, "mốt": true, "trăm": true, "linh": true,
	"lẻ": true, "rưỡi": true}

// After "phút N": seconds, a period-relative minute ("phút 15 của hiệp hai") or a range end ("phút 23 đến 25").
var notMinuteAfter = regexp.MustCompile(`^(?:giây|hiệp|của hiệp|(?:đến|tới)\s+(?:phút\s+)?(?:thứ\s+)?\d)`)

// matchMinute returns "23" or "90+2" only when the segment states exactly one match minute explicitly.
func matchMinute(text string) string {
	text = strings.ToLower(text)
	found := ""
	for _, loc := range minuteRe.FindAllStringSubmatchIndex(text, -1) {
		if before := strings.Fields(text[:loc[0]]); len(before) > 0 {
			w := strings.TrimFunc(before[len(before)-1], func(r rune) bool { return !unicode.IsLetter(r) && !unicode.IsDigit(r) })
			if notMinute[w] || (w != "" && strings.IndexFunc(w, unicode.IsLetter) < 0) { // "2 phút 30" = duration
				continue
			}
		}
		if notMinuteAfter.MatchString(strings.TrimSpace(text[loc[1]:])) {
			continue
		}
		n, err := strconv.Atoi(text[loc[2]:loc[3]])
		if err != nil || n < 1 || n > 130 {
			continue
		}
		m := strconv.Itoa(n)
		if loc[4] >= 0 {
			extra, err := strconv.Atoi(text[loc[4]:loc[5]])
			if err != nil || extra < 1 || extra > 30 {
				continue // "phút 90+45": not a stoppage-time minute, so not "phút 90" either
			}
			m += "+" + strconv.Itoa(extra)
		}
		if found != "" && found != m {
			return "" // two different minutes in one segment: cannot tell which one is the event
		}
		found = m
	}
	return found
}

func shorten(text string) string {
	text = strings.Join(strings.Fields(text), " ")
	r := []rune(text)
	if len(r) <= maxQuoteRunes {
		return text
	}
	cut := string(r[:maxQuoteRunes])
	if i := strings.LastIndexByte(cut, ' '); i > 0 {
		cut = cut[:i]
	}
	return strings.TrimRight(cut, " ,;:.-") + "…"
}

func videoTime(seconds float64) string {
	s := int(seconds)
	if s >= 3600 {
		return fmt.Sprintf("%d:%02d:%02d", s/3600, s/60%60, s%60)
	}
	return fmt.Sprintf("%d:%02d", s/60, s%60)
}

type newsItem struct {
	start            float64
	text             string
	draft            string // quality text (AI-API v3.6): acoustic-only draft of the lines, = text without beam + LM
	confSum, minConf float64
	n                int
}

func newsDigest(segments []Segment, summarize SummarizeFunc) (Digest, error) {
	var moments []KeyMoment
	// ponytail: tries chunks until 5 lines are kept, so a long video whose lines all fail costs one MiniGPT call per chunk.
	for _, item := range newsItems(segments) {
		if len(moments) == maxNewsItems {
			break
		}
		if item.confSum/float64(item.n) < minTrustedConf || item.minConf < minSegmentConf || !Summarizable(item.draft) {
			continue
		}
		res, err := summarize(item.text, 64)
		if err != nil {
			return Digest{}, err
		}
		if line := firstSentence(res.Text); line != "" && numbersFrom(item.text, line) && directionsFrom(item.text, line) {
			moments = append(moments, KeyMoment{Timestamp: item.start, Text: line, Quote: line})
		}
	}
	return Digest{Summary: RenderSummary(GenreNews, moments), Moments: moments}, nil
}

// newsItems splits speech on pauses ≥ 2.5 s, or every ~80 words when the anchor does not pause.
// ponytail: pause/length heuristic, no topic segmentation; add one if items keep mixing two stories.
func newsItems(segments []Segment) []newsItem {
	var items []newsItem
	words, prevEnd := 0, 0.0
	for _, s := range segments {
		text := strings.TrimSpace(s.Text)
		if text == "" {
			continue
		}
		if len(items) == 0 || s.StartTime-prevEnd >= newsGapSeconds || words >= newsItemWords {
			items = append(items, newsItem{start: s.StartTime, minConf: s.Confidence})
			words = 0
		}
		last := &items[len(items)-1]
		last.minConf = math.Min(last.minConf, s.Confidence)
		last.text = strings.TrimSpace(last.text + " " + text)
		last.draft = strings.TrimSpace(last.draft + " " + s.QualityText())
		last.confSum += s.Confidence
		last.n++
		words += len(strings.Fields(text))
		prevEnd = s.EndTime
	}
	return items
}

// Whole number tokens: "1.000", "2,5", "15h" (separators and a unit stuck to the digits stay in the token).
var numberToken = regexp.MustCompile(`\d+(?:[.,]\d+)*\p{L}*`)

// numbersFrom: every whole number token in the MiniGPT text must appear as a whole token in the source.
// ponytail: exact tokens only; "ba trăm" in speech vs "300" in the line drops the line (safe side).
func numbersFrom(source, line string) bool {
	return allIn(numberToken.FindAllString(strings.ToLower(line), -1), numberToken.FindAllString(strings.ToLower(source), -1))
}

var directionWords = map[string]bool{"tăng": true, "giảm": true, "lên": true, "xuống": true, "thắng": true, "thua": true}

// directionsFrom: a direction word in the line must be said in the chunk ("giảm 300" never becomes "tăng 300").
// ponytail: word presence, not which subject it belongs to; a chunk saying both "tăng" and "giảm" passes either.
func directionsFrom(source, line string) bool {
	var said []string
	for _, w := range wordsOf(line) {
		if directionWords[w] {
			said = append(said, w)
		}
	}
	return allIn(said, wordsOf(source))
}

func wordsOf(text string) []string {
	return strings.FieldsFunc(strings.ToLower(text), func(r rune) bool { return !unicode.IsLetter(r) })
}

func allIn(want, have []string) bool {
	set := map[string]bool{}
	for _, h := range have {
		set[h] = true
	}
	for _, w := range want {
		if !set[w] {
			return false
		}
	}
	return true
}

var abbreviations = map[string]bool{"tp": true, "ông": true, "bà": true, "ts": true, "ths": true, "gs": true, "pgs": true, "bs": true}

// firstSentence keeps the first line up to the first sentence end that is not an abbreviation ("TP.", "Q.", "ông.")
// and leaves at least minLineRunes runes.
func firstSentence(text string) string {
	text = strings.TrimSpace(text)
	if i := strings.IndexByte(text, '\n'); i >= 0 {
		text = text[:i]
	}
	text = strings.TrimSpace(strings.TrimLeft(text, "-•* \t"))
	for i := 0; i < len(text); i++ {
		if strings.IndexByte(".!?", text[i]) < 0 || (i+1 < len(text) && text[i+1] != ' ') || utf8.RuneCountInString(text[:i]) < minLineRunes {
			continue
		}
		if text[i] == '.' {
			word := text[strings.LastIndexByte(text[:i], ' ')+1 : i]
			if r, size := utf8.DecodeRuneInString(word); abbreviations[strings.ToLower(word)] || (size == len(word) && unicode.IsUpper(r)) {
				continue
			}
		}
		return text[:i+1]
	}
	return text
}
