"""AI-36: search YouTube (Creative Commons filter) for everyday Vietnamese speech → candidates.json (training pool for TEACHER_PSEUDO_LABEL).

  PYTHONUTF8=1 E:/traning_ai/.venv/Scripts/python.exe coordination/claude/evidence/AI-36_2026-12-14/candidates.py

Dropped channels: the 13 realworld_v1 test channels (AI-35), the football CC pool (AI-25/28/34) and AI-02 news sources.
Licence is re-checked per video at download (fetch.py).
"""
import json
from pathlib import Path
from urllib.parse import quote

from yt_dlp import YoutubeDL

HERE, REPO = Path(__file__).parent, Path(__file__).resolve().parents[4]
CC = "EgIwAQ%253D%253D"
QUERIES = {
    "tin_tuc": ["bản tin thời sự", "tin tức hôm nay", "bản tin địa phương", "thời sự tối", "bản tin nông nghiệp", "bản tin kinh tế",
                "tin tức pháp luật", "phóng sự"],
    "noi_chuyen": ["podcast tiếng Việt", "phỏng vấn", "tọa đàm", "trò chuyện", "talkshow", "chia sẻ câu chuyện", "tâm sự"],
    "vlog": ["vlog du lịch Việt Nam", "vlog cuộc sống", "nấu ăn tại nhà", "vlog một ngày", "vlog gia đình", "ẩm thực đường phố", "vlog quê"],
    "review_man_hinh": ["hướng dẫn sử dụng phần mềm", "review điện thoại", "hướng dẫn excel", "hướng dẫn word", "review laptop",
                        "hướng dẫn lập trình", "thủ thuật máy tính", "đánh giá sản phẩm"],
    "bai_giang": ["bài giảng", "chia sẻ kinh nghiệm học tập", "bài giảng lịch sử", "học tiếng Việt", "kỹ năng sống", "bài giảng y học",
                  "giảng pháp", "hội thảo"],
    "binh_luan": ["bình luận game tiếng Việt", "livestream bình luận", "bình luận liên quân", "bình luận esport", "phát lại livestream",
                  "bình luận phim"],
}
real = {v["channel"] for v in json.loads((REPO / "coordination/claude/evidence/AI-35_2026-12-14/realworld_v1_selection.json")
                                          .read_text(encoding="utf-8"))["videos"]}  # all 13 picked channels, incl. one whose clips were dropped
football = json.loads(Path("D:/data_training_ai/football_asr_sources/candidates.json").read_text(encoding="utf-8"))
football = football if isinstance(football, list) else football.get("candidates") or football.get("items")
news = json.loads(Path("D:/data_training_ai/minigpt_domain_v1_20261019/sources.json").read_text(encoding="utf-8"))
used = real | {c["channel"] for c in football} | {s["channel"] for s in news}
assert len(real) == 13

ydl = YoutubeDL({"extract_flat": True, "quiet": True, "playlistend": 50})
out, seen = [], set()
for genre, qs in QUERIES.items():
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
            out.append({"id": e["id"], "genre": genre, "query": q, "channel": ch, "title": e.get("title"), "duration_s": d})
        print(genre, q, len(out), flush=True)
(HERE / "candidates.json").write_text(json.dumps({"excluded_channels": len(used), "candidates": out}, ensure_ascii=False, indent=1),
                                      encoding="utf-8")
print(len(out), "candidates,", len({c["channel"] for c in out}), "channels,", round(sum(c["duration_s"] for c in out) / 3600, 1), "h")
