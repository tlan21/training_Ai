"""AI-35 A: search YouTube (Creative Commons filter) for Vietnamese speech videos of everyday genres → realworld_candidates.json.

  PYTHONUTF8=1 E:/traning_ai/.venv/Scripts/python.exe coordination/claude/evidence/AI-35_2026-12-14/realworld_candidates.py

Channels already used anywhere in ASR data are dropped: football CC pool (AI-25/28/34, 142 channels) and AI-02 news sources.
Licence is only a search filter here; it is re-checked per video at download (realworld_fetch.py).
"""
import json, sys
from pathlib import Path
from urllib.parse import quote

from yt_dlp import YoutubeDL

HERE = Path(__file__).parent
CC = "EgIwAQ%253D%253D"  # YouTube search filter "Creative Commons"
QUERIES = {
    "tin_tuc": ["bản tin thời sự", "tin tức hôm nay", "bản tin địa phương"],
    "noi_chuyen": ["podcast tiếng Việt", "phỏng vấn", "tọa đàm"],
    "vlog": ["vlog du lịch Việt Nam", "vlog cuộc sống", "nấu ăn tại nhà"],
    "review_man_hinh": ["hướng dẫn sử dụng phần mềm", "review điện thoại", "hướng dẫn excel"],
    "bai_giang": ["bài giảng", "chia sẻ kinh nghiệm học tập"],
    "binh_luan": ["bình luận game tiếng Việt", "livestream bình luận"],
}
football = json.loads(Path("D:/data_training_ai/football_asr_sources/candidates.json").read_text(encoding="utf-8"))
football = football if isinstance(football, list) else football.get("candidates") or football.get("items")
news = json.loads(Path("D:/data_training_ai/minigpt_domain_v1_20261019/sources.json").read_text(encoding="utf-8"))
used = {c["channel"] for c in football} | {s["channel"] for s in news}

ydl = YoutubeDL({"extract_flat": True, "quiet": True, "playlistend": 25})
out, seen = [], set()
for genre, qs in QUERIES.items():
    for q in qs:
        info = ydl.extract_info(f"https://www.youtube.com/results?search_query={quote(q)}&sp={CC}", download=False)
        for e in info.get("entries") or []:
            ch, d = e.get("channel") or e.get("uploader"), e.get("duration") or 0
            if e.get("id") in seen or ch in used or not 180 <= d <= 3600:
                continue
            seen.add(e["id"])
            out.append({"id": e["id"], "genre": genre, "query": q, "channel": ch, "title": e.get("title"), "duration_s": d})
        print(genre, q, len(out), flush=True)
(HERE / "realworld_candidates.json").write_text(json.dumps({"excluded_channels": len(used), "candidates": out}, ensure_ascii=False, indent=1),
                                                 encoding="utf-8")
print(len(out), "candidates,", len({c["channel"] for c in out}), "channels")
