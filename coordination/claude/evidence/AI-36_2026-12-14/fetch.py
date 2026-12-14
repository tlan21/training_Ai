"""AI-36: pick ~30 h of everyday CC BY Vietnamese speech from candidates.json and fetch it as Opus 32 kbps mono 16 kHz.

  PYTHONUTF8=1 E:/traning_ai/.venv/Scripts/python.exe coordination/claude/evidence/AI-36_2026-12-14/fetch.py

Rules (TASKS §AI-36, fixed before download): title must contain Vietnamese letters (cheap language proxy; the teacher filter drops the
rest); shuffle (seed 36); per genre up to 5 h; a video only while its channel stays ≤ 40 min. Licence re-checked at download
(must contain "Creative Commons"). Resumable: selection.json records status + sha256. Output E:/tmp/ai36/audio/<id>.opus (training only).
"""
import hashlib, json, random, re, subprocess, tempfile
from pathlib import Path

from yt_dlp import YoutubeDL

HERE, OUT = Path(__file__).parent, Path("E:/tmp/ai36/audio")
OUT.mkdir(parents=True, exist_ok=True)
SEL = HERE / "selection.json"
GENRE_S, CAP_S = 5 * 3600, 40 * 60
VI = re.compile(r"[ăâđêôơưạảấầẩẫậắằẳẵặẹẻẽếềểễệỉịọỏốồổỗộớờởỡợụủứừửữựỳỵỷỹ]", re.I)

if SEL.exists():
    sel = json.loads(SEL.read_text(encoding="utf-8"))
else:
    pool = [c for c in json.loads((HERE / "candidates.json").read_text(encoding="utf-8"))["candidates"] if VI.search(c["title"] or "")]
    random.Random(36).shuffle(pool)
    per_ch, per_g, items = {}, {}, []
    for c in pool:
        d = c["duration_s"]
        if per_g.get(c["genre"], 0) >= GENRE_S or per_ch.get(c["channel"], 0) + d > CAP_S:
            continue
        per_ch[c["channel"]] = per_ch.get(c["channel"], 0) + d
        per_g[c["genre"]] = per_g.get(c["genre"], 0) + d
        items.append({k: c[k] for k in ("id", "genre", "channel", "title", "duration_s")} | {"status": "todo"})
    sel = {"seed": 36, "genre_cap_s": GENRE_S, "channel_cap_s": CAP_S, "items": items}
    print(len(items), "videos", round(sum(per_g.values()) / 3600, 1), "h", len(per_ch), "channels",
          {g: round(s / 3600, 1) for g, s in per_g.items()}, flush=True)
save = lambda: SEL.write_text(json.dumps(sel, ensure_ascii=False, indent=1), encoding="utf-8")  # noqa: E731
save()

ydl = YoutubeDL({"format": "bestaudio/best", "quiet": True, "noprogress": True, "retries": 5, "fragment_retries": 5,
                 "outtmpl": str(Path(tempfile.gettempdir()) / "ai36_%(id)s.%(ext)s")})
for it in sel["items"]:
    dst = OUT / f"{it['id']}.opus"
    if it["status"] == "ok" and dst.exists():
        continue
    try:
        info = ydl.extract_info(f"https://www.youtube.com/watch?v={it['id']}", download=False)
        if "Creative Commons" not in (info.get("license") or ""):
            it["status"] = f"skipped: licence {info.get('license')!r}"; save(); continue
        src = Path(ydl.prepare_filename(ydl.extract_info(info["webpage_url"], download=True)))
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(src), "-vn", "-ac", "1", "-ar", "16000", "-c:a", "libopus", "-b:a", "32k",
                        str(dst)], check=True)
        src.unlink(missing_ok=True)
        it.update(status="ok", license_at_download=info.get("license"), sha256=hashlib.sha256(dst.read_bytes()).hexdigest())
    except Exception as e:  # keep going; the item records why
        it["status"] = "error: " + str(e).splitlines()[0][:160]
    save()
    print(it["status"][:30], it["id"], it["genre"], it["channel"], flush=True)
ok = [i for i in sel["items"] if i["status"] == "ok"]
print("done", len(ok), "videos", round(sum(i["duration_s"] for i in ok) / 3600, 1), "h")
