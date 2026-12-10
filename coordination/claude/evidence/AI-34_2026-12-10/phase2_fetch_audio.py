"""AI-34 phase 2: pick ~30 h of CC BY football audio (no test-v3 channel) and fetch it as 16 kHz mono FLAC.

  E:/traning_ai/.venv/Scripts/python.exe coordination/claude/evidence/AI-34_2026-12-10/phase2_fetch_audio.py

Pool: D:/data_training_ai/football_asr_sources/candidates.json (366 CC BY videos). Rules: drop the 9 channels of football test v3; videos
2–40 min; shuffle (seed 34); take a video only while its channel stays ≤ 40 min, until 30 h. Licence re-checked at download time
(must contain "Creative Commons"). Resumable: phase2_selection.json records each item's status + FLAC sha256.
Output: D:/tmp/ai34/pseudo_audio/<id>.flac (training audio for TEACHER_PSEUDO_LABEL — never test).
"""
import hashlib, json, random, subprocess, sys, tempfile
from pathlib import Path

from yt_dlp import YoutubeDL

sys.stdout.reconfigure(encoding="utf-8")
HERE = Path(__file__).parent
OUT = Path("D:/tmp/ai34/pseudo_audio")
OUT.mkdir(parents=True, exist_ok=True)
SEL = HERE / "phase2_selection.json"
TARGET_S, CAP_S, MIN_S, MAX_S = 30 * 3600, 40 * 60, 120, 40 * 60

if SEL.exists():
    sel = json.loads(SEL.read_text(encoding="utf-8"))
else:
    pool = json.loads(Path("D:/data_training_ai/football_asr_sources/candidates.json").read_text(encoding="utf-8"))
    pool = pool if isinstance(pool, list) else pool.get("candidates") or pool.get("items")
    test_channels = {c["group"] for c in json.loads((HERE / "football_test_v3.json").read_text(encoding="utf-8"))["clips"]}
    pool = [c for c in pool if c["channel"] not in test_channels and MIN_S <= (c.get("duration_s") or 0) <= MAX_S]
    random.Random(34).shuffle(pool)
    per, total, items = {}, 0, []
    for c in pool:
        d = c["duration_s"]
        if total >= TARGET_S or per.get(c["channel"], 0) + d > CAP_S:
            continue
        per[c["channel"]] = per.get(c["channel"], 0) + d
        total += d
        items.append({k: c.get(k) for k in ("id", "channel", "title", "duration_s", "license", "url")} | {"status": "todo"})
    sel = {"seed": 34, "cap_per_channel_s": CAP_S, "target_s": TARGET_S, "excluded_test_channels": sorted(test_channels), "items": items}
    print(f"selected {len(items)} videos, {total / 3600:.1f} h, {len(per)} channels", flush=True)
save = lambda: SEL.write_text(json.dumps(sel, ensure_ascii=False, indent=1), encoding="utf-8")
save()

ydl = YoutubeDL({"format": "bestaudio/best", "quiet": True, "noprogress": True, "retries": 5, "fragment_retries": 5,
                 "outtmpl": str(Path(tempfile.gettempdir()) / "ai34_%(id)s.%(ext)s")})
for it in sel["items"]:
    flac = OUT / f"{it['id']}.flac"
    if it["status"] == "ok" and flac.exists():
        continue
    try:
        info = ydl.extract_info(it["url"] or f"https://www.youtube.com/watch?v={it['id']}", download=True)
        if "Creative Commons" not in (info.get("license") or ""):
            it["status"] = f"skipped: licence {info.get('license')!r}"; save(); continue
        src = Path(ydl.prepare_filename(info))
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(src), "-vn", "-ac", "1", "-ar", "16000", "-c:a", "flac", str(flac)], check=True)
        src.unlink(missing_ok=True)
        it.update(status="ok", license_at_download=info.get("license"), flac_sha256=hashlib.sha256(flac.read_bytes()).hexdigest())
    except Exception as e:  # keep going; the item records why
        it["status"] = "error: " + str(e).splitlines()[0][:160]
    save()
    print(it["status"][:40], it["id"], it["channel"], flush=True)
ok = [i for i in sel["items"] if i["status"] == "ok"]
print(f"done: {len(ok)}/{len(sel['items'])} ok, {sum(i['duration_s'] for i in ok) / 3600:.1f} h", flush=True)
