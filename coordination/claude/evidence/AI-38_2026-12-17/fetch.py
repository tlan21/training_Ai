"""AI-38: fetch football_v4 test clips (4 × 20 s per video at 20/40/60/80 % of its length) as 16 kHz mono WAV (+ 32 kbps MP3 for the page).

  PYTHONUTF8=1 E:/traning_ai/.venv/Scripts/python.exe coordination/claude/evidence/AI-38_2026-12-17/fetch.py

32 videos, one per channel, hand-picked from candidates.json by title only (before any listening or decoding): match commentary 13,
sports news / reports 11, analysis / post-match talk 8. Skipped by title: betting-tip channels, eFootball/FC Online gameplay, music-only
highlights, non-football. Positions fixed in advance. Licence re-checked at download (must contain "Creative Commons").
"""
import hashlib, json, subprocess, tempfile
from pathlib import Path

from yt_dlp import YoutubeDL

HERE, OUT = Path(__file__).parent, Path("E:/tmp/ai38")
(OUT / "clips").mkdir(parents=True, exist_ok=True)
(OUT / "mp3").mkdir(exist_ok=True)
PICK = ["UuLdIB0D5O8", "aALMGs7PBgU", "9SkdJYOp2_s", "Gy66oip-NNE", "F28gahfkF3g", "Y7YG6OltUwI", "Q76i5Cal0Gs",  # match commentary
        "446Cg0tq83o", "zdPup4nSXKc", "pyLERohNmjo", "iYniN-OLykc", "7TmGB1OBERk", "OREcWktbSSY",
        "9XtP-iuxOyA", "J8CNNd9hIBQ", "tApKxFYA2A4", "PVT5rV6nu1A", "seWYk9TSiTI", "5lNatzxyTtY",  # news / reports
        "vSSjTCbYmbw", "Bu5BaEgD_s4", "VksRVFOKrnc", "DEBpjUMnJSg", "72wEcTvtKJA",
        "6cWOZrc-Rhw", "ZUHYEDt3Pd4", "jI61LpRGXaM", "FxDyKMcAs90", "pD4G_PshnsE", "CWYnF7RHghM",  # analysis / post-match
        "l1pOvNc83GI", "ocJq6nJFCSg"]
cands = {c["id"]: c for c in json.loads((HERE / "candidates.json").read_text(encoding="utf-8"))["candidates"]}
assert len(PICK) == len(set(PICK)) == len({cands[i]["channel"] for i in PICK}) == 32

ydl = YoutubeDL({"format": "bestaudio/best", "quiet": True, "noprogress": True, "retries": 5, "sleep_interval_requests": 2,
                 "js_runtimes": {"node": {}},  # without a JS runtime YouTube media URLs return 403 (yt-dlp 2026.10)
                 "outtmpl": str(Path(tempfile.gettempdir()) / "ai38_%(id)s.%(ext)s")})
clips, videos = [], []
for vid in PICK:
    c = cands[vid]
    v = {k: c[k] for k in ("id", "kind", "channel", "title")}
    videos.append(v)
    try:
        info = ydl.extract_info(f"https://www.youtube.com/watch?v={vid}", download=False)
    except Exception as e:  # unavailable video: recorded, not replaced (selection stays fixed)
        v["status"] = f"skipped: {str(e)[:80]}"; print("skip", vid, v["status"], flush=True); continue
    lic = info.get("license") or ""
    v |= {"license_at_download": lic, "duration_s": info.get("duration")}
    if "Creative Commons" not in lic:
        v["status"] = "skipped: licence"; print("skip licence", vid, flush=True); continue
    try:
        src = Path(ydl.prepare_filename(ydl.extract_info(info["webpage_url"], download=True)))
    except Exception as e:
        v["status"] = f"skipped: download {str(e)[:80]}"; print("skip", vid, v["status"], flush=True); continue
    for k, frac in enumerate((.2, .4, .6, .8)):
        start = int(info["duration"] * frac)
        wav = OUT / "clips" / f"{vid}_{k}.wav"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", str(start), "-t", "20", "-i", str(src), "-vn", "-ac", "1", "-ar", "16000",
                        "-c:a", "pcm_s16le", str(wav)], check=True)
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(wav), "-b:a", "32k", str(OUT / "mp3" / f"{wav.stem}.mp3")], check=True)
        clips.append({"id": wav.stem, "video": vid, "kind": c["kind"], "channel": c["channel"], "start_s": start, "seconds": 20,
                      "wav_sha256": hashlib.sha256(wav.read_bytes()).hexdigest()})
    src.unlink(missing_ok=True)
    v["status"] = "ok"
    print("ok", vid, c["kind"], c["channel"], flush=True)
(HERE / "football_v4_selection.json").write_text(json.dumps({"videos": videos, "clips": clips}, ensure_ascii=False, indent=1), encoding="utf-8")
print(len(clips), "clips from", sum(v["status"] == "ok" for v in videos), "videos")
