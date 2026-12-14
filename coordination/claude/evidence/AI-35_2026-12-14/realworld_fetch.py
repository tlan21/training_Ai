"""AI-35 A: fetch the realworld_v1 test clips (4 × 20 s per video at 20/40/60/80 % of its length) as 16 kHz mono WAV.

  PYTHONUTF8=1 E:/traning_ai/.venv/Scripts/python.exe coordination/claude/evidence/AI-35_2026-12-14/realworld_fetch.py

13 videos, one per channel, hand-picked from realworld_candidates.json for Vietnamese speech across 6 genres (titles only, before
any listening or decoding). Positions are fixed in advance, so the test is not chosen by how well any model does on it.
Licence re-checked at download (must contain "Creative Commons"). Output E:/tmp/ai35/clips/ (D: is full) + realworld_v1_selection.json.
"""
import hashlib, json, subprocess, sys, tempfile
from pathlib import Path

from yt_dlp import YoutubeDL

HERE, OUT = Path(__file__).parent, Path("E:/tmp/ai35/clips")
OUT.mkdir(parents=True, exist_ok=True)
PICK = ["TPbV0igTnZU", "auXLnDCsth4", "Rf7Ll04vI24",  # tin_tuc
        "-7UH5KqE6yU", "gor0gcWARp8",  # noi_chuyen (podcast, interview)
        "er8-jIuSjJc", "JcP8Q5GMydM",  # vlog (life, cooking)
        "u6HlH9UQMeA", "0cCoiupC68I",  # review / screen recording
        "a-E6vERqUtY", "9MKAdiebRrs",  # bai_giang (sermon, talk)
        "_vFAj3rTtCc", "3zbVoNkTwFc"]  # binh_luan (game commentary, livestream replay)
cands = {c["id"]: c for c in json.loads((HERE / "realworld_candidates.json").read_text(encoding="utf-8"))["candidates"]}
assert len({cands[i]["channel"] for i in PICK}) == len(PICK)

ydl = YoutubeDL({"format": "bestaudio/best", "quiet": True, "noprogress": True, "retries": 5,
                 "outtmpl": str(Path(tempfile.gettempdir()) / "ai35_%(id)s.%(ext)s")})
clips, videos = [], []
for vid in PICK:
    c = cands[vid]
    info = ydl.extract_info(f"https://www.youtube.com/watch?v={vid}", download=False)
    lic = info.get("license") or ""
    v = {k: c[k] for k in ("id", "genre", "channel", "title")} | {"license_at_download": lic, "duration_s": info.get("duration")}
    videos.append(v)
    if "Creative Commons" not in lic:
        v["status"] = "skipped: licence"; print("skip licence", vid, flush=True); continue
    src = Path(ydl.prepare_filename(ydl.extract_info(info["webpage_url"], download=True)))
    for k, frac in enumerate((.2, .4, .6, .8)):
        start = int(info["duration"] * frac)
        wav = OUT / f"{vid}_{k}.wav"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", str(start), "-t", "20", "-i", str(src), "-vn", "-ac", "1", "-ar", "16000",
                        "-c:a", "pcm_s16le", str(wav)], check=True)
        clips.append({"id": wav.stem, "video": vid, "genre": c["genre"], "channel": c["channel"], "start_s": start, "seconds": 20,
                      "wav_sha256": hashlib.sha256(wav.read_bytes()).hexdigest()})
    src.unlink(missing_ok=True)
    v["status"] = "ok"
    print("ok", vid, c["genre"], c["channel"], flush=True)
(HERE / "realworld_v1_selection.json").write_text(json.dumps({"videos": videos, "clips": clips}, ensure_ascii=False, indent=1), encoding="utf-8")
print(len(clips), "clips from", sum(v["status"] == "ok" for v in videos), "videos")
