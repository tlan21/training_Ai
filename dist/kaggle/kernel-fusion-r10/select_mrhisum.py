"""AI-33: candidate order + per-second weak labels for Mr.HiSum, exactly as registered in .claude/evaluation_plan.md §2.1 "Vòng 10".

No model, no download here (prepare_mrhisum.py does that). Pure functions so the rule is testable.
  python select_mrhisum.py <metadata.csv> <yt8m_vocabulary.csv>   -> self-check, group sizes, first candidates
"""
import csv
import random
import re
import sys

NEWS_VERTICALS = {"News", "Law & Government", "People & Society"}
FOOTBALL = re.compile(r"association football|indoor soccer", re.I)
SEED, PER_GROUP, TOP_FRACTION = 1337, 500, 0.15
IGNORE = -1


def groups(meta_csv, vocab_csv):
    """-> {'news': [row...], 'football': [row...]} (a video in both -> football), each shuffled with seed 1337."""
    vocab = {int(r["Index"]): r for r in csv.DictReader(open(vocab_csv, encoding="utf-8"))}
    out = {"news": [], "football": []}
    for row in csv.DictReader(open(meta_csv, encoding="utf-8")):
        labels = [vocab[i] for i in map(int, re.findall(r"\d+", row["labels"])) if i in vocab]
        if any(FOOTBALL.search(v["Name"]) for v in labels):
            out["football"].append(row)
        elif any(v["Vertical1"] in NEWS_VERTICALS for v in labels):
            out["news"].append(row)
    for name in out:                                # fixed order -> fixed shuffle
        out[name].sort(key=lambda r: r["youtube_id"])
        random.Random(SEED).shuffle(out[name])
    return out


def candidates(g):
    """Interleave news/football -> (group, row). Caller stops a group at PER_GROUP successes (the other group then fills)."""
    a, b = g["news"], g["football"]
    for i in range(max(len(a), len(b))):
        if i < len(a):
            yield "news", a[i]
        if i < len(b):
            yield "football", b[i]


def heatmap_labels(heatmap, n):
    """Most Replayed bins [{start_time,end_time,value}] -> (per-second labels, per-second score) for n seconds:
    1 if the second's bin value >= the video's 0.85 quantile (top 15 %), else 0; seconds inside the first bin -> IGNORE."""
    bins = sorted(heatmap, key=lambda b: b["start_time"])
    score, j = [], 0
    for t in range(n):
        while j + 1 < len(bins) and t >= bins[j + 1]["start_time"]:
            j += 1
        score.append(bins[j]["value"])
    thr = sorted(score)[min(n - 1, int(n * (1 - TOP_FRACTION)))]
    first_end = bins[0]["end_time"]
    return [IGNORE if t < first_end else int(s >= thr) for t, s in enumerate(score)], score


def _selfcheck():
    hm = [{"start_time": i * 2.0, "end_time": (i + 1) * 2.0, "value": v} for i, v in enumerate([1.0, .1, .2, .9, .3, .1, .2, .1, .1, .1])]
    y, s = heatmap_labels(hm, 20)
    assert y[:2] == [IGNORE, IGNORE] and y[6:8] == [1, 1] and sum(v == 1 for v in y) == 2, y   # bin 3 (0.9) only; bin 0 ignored
    assert s[19] == .1 and len(y) == 20


if __name__ == "__main__":
    _selfcheck()
    g = groups(*sys.argv[1:3])
    print({k: len(v) for k, v in g.items()}, [(grp, r["youtube_id"]) for grp, r in list(candidates(g))[:6]])
