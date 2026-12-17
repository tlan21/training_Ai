"""AI-38: search YouTube (Creative Commons filter) for Vietnamese football speech videos → candidates.json (TEST pool only, football_v4).

  PYTHONUTF8=1 E:/traning_ai/.venv/Scripts/python.exe coordination/claude/evidence/AI-38_2026-12-17/candidates.py

Dropped channels (registered in TASKS §AI-38): football CC pool (AI-25/28/34), AI-34 pseudo-label sources, AI-36 everyday pseudo-label
sources, the 13 realworld_v1 channels, AI-02 news sources. Licence is re-checked per video at download (fetch.py).
"""
import json
from pathlib import Path
from urllib.parse import quote

from yt_dlp import YoutubeDL

HERE, EV = Path(__file__).parent, Path(__file__).parent.parent
CC = "EgIwAQ%253D%253D"
QUERIES = {
    "binh_luan_tran": ["bình luận bóng đá", "trực tiếp bóng đá", "bóng đá phủi", "bóng đá phong trào", "giải bóng đá huyện",
                       "bóng đá sân 7", "futsal Việt Nam", "bóng đá học sinh", "bóng đá nữ Việt Nam", "giải bóng đá công nhân"],
    "ban_tin": ["bản tin thể thao", "tin bóng đá hôm nay", "phóng sự bóng đá", "bản tin V-League", "thể thao địa phương"],
    "phan_tich": ["phân tích bóng đá", "nhận định bóng đá", "tọa đàm bóng đá", "bình luận sau trận", "chiến thuật bóng đá"],
}
real = {v["channel"] for v in json.loads((EV / "AI-35_2026-12-14/realworld_v1_selection.json").read_text(encoding="utf-8"))["videos"]}
football = json.loads(Path("D:/data_training_ai/football_asr_sources/candidates.json").read_text(encoding="utf-8"))
football = football if isinstance(football, list) else football.get("candidates") or football.get("items")
news = json.loads(Path("D:/data_training_ai/minigpt_domain_v1_20261019/sources.json").read_text(encoding="utf-8"))
pl1 = json.loads((EV / "AI-34_2026-12-10/phase2_selection.json").read_text(encoding="utf-8"))["items"]
pl2 = json.loads((EV / "AI-36_2026-12-14/selection.json").read_text(encoding="utf-8"))["items"]
used = real | {c["channel"] for c in football} | {s["channel"] for s in news} | {i["channel"] for i in pl1 + pl2}
assert len(real) == 13

ydl = YoutubeDL({"extract_flat": True, "quiet": True, "playlistend": 50})
out, seen = [], set()
for kind, qs in QUERIES.items():
    for q in qs:
        try:
            info = ydl.extract_info(f"https://www.youtube.com/results?search_query={quote(q)}&sp={CC}", download=False)
        except Exception as e:  # one failed query must not stop the pool
            print("query failed", q, str(e)[:80], flush=True); continue
        for e in info.get("entries") or []:
            ch, d = e.get("channel") or e.get("uploader"), e.get("duration") or 0
            if e.get("id") in seen or not ch or ch in used or not 180 <= d <= 3600:
                continue
            seen.add(e["id"])
            out.append({"id": e["id"], "kind": kind, "query": q, "channel": ch, "title": e.get("title"), "duration_s": d})
        print(kind, q, len(out), flush=True)
(HERE / "candidates.json").write_text(json.dumps({"excluded_channels": len(used), "candidates": out}, ensure_ascii=False, indent=1),
                                      encoding="utf-8")
print(len(out), "candidates,", len({c["channel"] for c in out}), "channels")
