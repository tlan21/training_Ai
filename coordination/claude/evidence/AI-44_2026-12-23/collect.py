"""AI-44: search (CC filter) → mechanical pick (seed 44) → fetch realworld_v2 clips, 2 × 20 s per video at 1/3 and 2/3 of its length.

  PYTHONUTF8=1 E:/traning_ai/.venv/Scripts/python.exe coordination/claude/evidence/AI-44_2026-12-23/collect.py

Rules registered in TASKS §AI-44 (S 10→13, D 12→15 added after seeing titles only, same shuffled order). Videos already fetched are reused.
 candidates.json is reused when present; selection.json records every attempted video, including skips.
Output: D:/data_training_ai/realworld_v2/{clips/*.wav, mp3/*.mp3}.
"""
import hashlib, json, random, re, subprocess, unicodedata
from pathlib import Path
from urllib.parse import quote

from yt_dlp import YoutubeDL

HERE = Path(__file__).resolve().parent
EV, OUT, TMP = HERE.parent, Path("D:/data_training_ai/realworld_v2"), Path("D:/tmp/ai44_dl")
for d in (OUT / "clips", OUT / "mp3", TMP):
    d.mkdir(parents=True, exist_ok=True)
CC = "EgIwAQ%253D%253D"
VI = re.compile(r"[ăâđêôơưạảấầẩẫậắằẳẵặẹẻẽếềểễệỉịọỏốồổỗộớờởỡợụủứừửữựỳỵỷỹ]", re.I)
GROUPS = {  # videos wanted, duration range, title must contain Vietnamese letters, queries
    "S": (13, 180, 3600, True, ["highlight bóng đá có bình luận", "bình luận trực tiếp bóng đá", "bóng đá phong trào bình luận viên", "tổng hợp bàn thắng bình luận",
                                "bản tin thể thao", "bình luận bóng chuyền", "bình luận cầu lông", "chung kết bóng đá xã", "bóng đá học sinh trực tiếp",
                                "đua thuyền truyền thống trực tiếp", "tin thể thao trong nước", "giải futsal sinh viên"]),
    "D": (15, 180, 3600, True, ["bản tin thời sự huyện", "phóng sự truyền hình", "phỏng vấn nhân vật", "podcast chia sẻ", "tọa đàm trực tuyến", "vlog du lịch",
                                "ẩm thực đường phố", "hướng dẫn nấu ăn", "review sản phẩm", "hướng dẫn phần mềm", "bài giảng trực tuyến", "kinh nghiệm làm vườn"]),
    "N": (8, 120, 1800, False, ["football match highlights english commentary", "soccer highlights commentary", "basketball game highlights",
                                "stadium crowd noise", "football fans singing", "rugby match highlights", "street festival drums", "handball match highlights"])}
norm = lambda s: re.sub(r"[\W_]+", "", unicodedata.normalize("NFKC", s or "").casefold())  # noqa: E731
load = lambda p: json.loads(Path(p).read_text(encoding="utf-8"))  # noqa: E731

rows = []
for path, key in (("AI-35_2026-12-14/realworld_v1_selection.json", "videos"), ("AI-34_2026-12-10/phase2_selection.json", "items"),
                  ("AI-36_2026-12-14/selection.json", "items"), ("AI-38_2026-12-17/football_v4_selection.json", "videos"),
                  ("AI-43_2026-12-21/selection.json", "items")):
    got = load(EV / path)[key]
    assert got, path
    rows += got
pool = load("D:/data_training_ai/football_asr_sources/candidates.json")
rows += pool if isinstance(pool, list) else pool.get("candidates") or pool.get("items")
rows += load("D:/data_training_ai/minigpt_domain_v1_20261019/sources.json")
used = {norm(r["channel"]) for r in rows} | {norm(c) for c in load(EV / "AI-43_2026-12-21/quiet_holdout.json")["channels"]}
used_ids = {r["id"] for r in rows if r.get("id")}

cand_file = HERE / "candidates.json"
if not cand_file.exists():
    flat, out, seen = YoutubeDL({"extract_flat": True, "quiet": True, "playlistend": 40}), [], set()
    for g, (_, lo, hi, vi, qs) in GROUPS.items():
        for q in qs:
            try:
                info = flat.extract_info(f"https://www.youtube.com/results?search_query={quote(q)}&sp={CC}", download=False)
            except Exception as e:  # one failed query must not stop the search
                print("query failed", q, str(e)[:80], flush=True)
                continue
            for e in info.get("entries") or []:
                ch, d = e.get("channel") or e.get("uploader"), e.get("duration") or 0
                if not norm(ch) or norm(ch) in used or e["id"] in used_ids | seen or not lo <= d <= hi or bool(VI.search(e.get("title") or "")) != vi:
                    continue
                seen.add(e["id"])
                out.append({"id": e["id"], "group": g, "query": q, "channel": ch, "title": e["title"], "duration_s": d})
        c = [x for x in out if x["group"] == g]
        print(g, len(c), "candidates", len({norm(x["channel"]) for x in c}), "channels", flush=True)
    cand_file.write_text(json.dumps({"excluded_channels": len(used), "candidates": out}, ensure_ascii=False, indent=1), encoding="utf-8")

ydl = YoutubeDL({"format": "bestaudio/best", "quiet": True, "noprogress": True, "retries": 5, "sleep_interval_requests": 1,
                 "js_runtimes": {"node": {}}, "outtmpl": str(TMP / "%(id)s.%(ext)s")})
prev = load(HERE / "selection.json") if (HERE / "selection.json").exists() else {"videos": [], "clips": []}
prev_v = {v["id"]: v for v in prev["videos"]}
videos, clips, taken = [], [], set()
for g, (want, *_ ) in GROUPS.items():
    order = [c for c in load(cand_file)["candidates"] if c["group"] == g]
    random.Random(44).shuffle(order)
    ok = 0
    for c in order:
        if ok == want:
            break
        if norm(c["channel"]) in taken:
            continue
        assert norm(c["channel"]) not in used and c["id"] not in used_ids
        if c["id"] in prev_v:
            videos.append(prev_v[c["id"]])
            if videos[-1]["status"] == "ok":
                clips += sorted((x for x in prev["clips"] if x["video"] == c["id"]), key=lambda x: x["id"])
                taken.add(norm(c["channel"]))
                ok += 1
            continue
        v = {k: c[k] for k in ("id", "group", "channel", "title")}
        videos.append(v)
        try:
            info = ydl.extract_info(f"https://www.youtube.com/watch?v={c['id']}", download=False)
            v |= {"channel_id": info.get("channel_id"), "license_at_download": info.get("license"), "duration_s": info.get("duration")}
            if "Creative Commons" not in (info.get("license") or ""):
                v["status"] = "skipped: licence"
                continue
            src = Path(ydl.prepare_filename(ydl.extract_info(info["webpage_url"], download=True)))
            made = []
            for k in (1, 2):
                start, wav = info["duration"] * k // 3, OUT / "clips" / f"{c['id']}_{k}.wav"
                subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", str(start), "-t", "20", "-i", str(src), "-vn", "-ac", "1", "-ar", "16000",
                                "-c:a", "pcm_s16le", str(wav)], check=True)
                assert wav.stat().st_size > 19 * 32000, "short clip"
                subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(wav), "-b:a", "32k", str(OUT / "mp3" / f"{wav.stem}.mp3")], check=True)
                made.append({"id": wav.stem, "video": c["id"], "group": g, "start_s": start, "wav_sha256": hashlib.sha256(wav.read_bytes()).hexdigest()})
            src.unlink(missing_ok=True)
        except Exception as e:  # recorded; the next video in the shuffled order takes its place
            v["status"] = "skipped: " + str(e).splitlines()[0][:140]
            print("skip", c["id"], v["status"], flush=True)
            continue
        v["status"] = "ok"
        taken.add(norm(c["channel"]))
        clips += made
        ok += 1
        print("ok", g, ok, c["id"], c["channel"], "|", c["title"][:70], flush=True)
    print(g, ok, "/", want, flush=True)
random.Random(44).shuffle(clips)  # page order mixes the groups
(HERE / "selection.json").write_text(json.dumps({"videos": videos, "clips": clips}, ensure_ascii=False, indent=1), encoding="utf-8")
print(len(clips), "clips,", len(taken), "channels")
