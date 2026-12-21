"""AI-43: search YouTube (Creative Commons filter) → candidates.json for the v7 pseudo-label pool (TASKS §AI-43, registered a507bf0).

  PYTHONUTF8=1 E:/traning_ai/.venv/Scripts/python.exe coordination/claude/evidence/AI-43_2026-12-21/candidates.py

A = Vietnamese sports speech (3–60 min), B = non-Vietnamese / no speech (2–30 min). Dropped channels (assert): 13 realworld_v1 test channels,
football CC pool AI-25/28/34, AI-34 phase-2, AI-36, AI-38 selections, AI-02 news sources. Licence is re-checked per video at download.
"""
import json
from pathlib import Path
from urllib.parse import quote

from yt_dlp import YoutubeDL

HERE, REPO = Path(__file__).parent, Path(__file__).resolve().parents[4]
EV = REPO / "coordination/claude/evidence"
CC = "EgIwAQ%253D%253D"
QUERIES = {
    "A": (180, 3600, ["bình luận bóng đá", "highlight bóng đá bình luận", "bản tin thể thao", "tin bóng đá", "nhận định trước trận",
                      "phân tích chiến thuật bóng đá", "tọa đàm bóng đá", "bình luận V-League", "bóng đá phủi bình luận", "futsal bình luận",
                      "bình luận bóng chuyền", "bản tin thể thao tối"]),
    "B": (120, 1800, ["football highlights commentary", "premier league highlights", "match highlights extended",
                      "football crowd atmosphere", "stadium chants"]),
}


def channels(path, key):
    return {v["channel"] for v in json.loads((EV / path).read_text(encoding="utf-8"))[key]}


real = channels("AI-35_2026-12-14/realworld_v1_selection.json", "videos")
assert len(real) == 13
pool = json.loads(Path("D:/data_training_ai/football_asr_sources/candidates.json").read_text(encoding="utf-8"))
pool = pool if isinstance(pool, list) else pool.get("candidates") or pool.get("items")
news = json.loads(Path("D:/data_training_ai/minigpt_domain_v1_20261019/sources.json").read_text(encoding="utf-8"))
used = (real | {c["channel"] for c in pool} | {s["channel"] for s in news} | channels("AI-34_2026-12-10/phase2_selection.json", "items")
        | channels("AI-36_2026-12-14/selection.json", "items") | channels("AI-38_2026-12-17/football_v4_selection.json", "videos"))

ydl = YoutubeDL({"extract_flat": True, "quiet": True, "playlistend": 60})
out, seen = [], set()
for source, (lo, hi, qs) in QUERIES.items():
    for q in qs:
        try:
            info = ydl.extract_info(f"https://www.youtube.com/results?search_query={quote(q)}&sp={CC}", download=False)
        except Exception as e:  # one failed query must not stop the pool
            print("query failed", q, str(e)[:80], flush=True)
            continue
        for e in info.get("entries") or []:
            ch, d = e.get("channel") or e.get("uploader"), e.get("duration") or 0
            if e.get("id") in seen or not ch or ch in used or not lo <= d <= hi:
                continue
            seen.add(e["id"])
            out.append({"id": e["id"], "source": source, "query": q, "channel": ch, "title": e.get("title"), "duration_s": d})
        print(source, q, len(out), flush=True)
assert not {c["channel"] for c in out} & used
(HERE / "candidates.json").write_text(json.dumps({"excluded_channels": len(used), "candidates": out}, ensure_ascii=False, indent=1),
                                      encoding="utf-8")
for s in QUERIES:
    c = [x for x in out if x["source"] == s]
    print(s, len(c), "candidates,", len({x["channel"] for x in c}), "channels,", round(sum(x["duration_s"] for x in c) / 3600, 1), "h")
