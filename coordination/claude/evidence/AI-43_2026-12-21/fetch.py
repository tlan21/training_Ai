"""AI-43: pick sources A (≤ 30 h) and B (≤ 5 h) from candidates.json and fetch them as Opus 32 kbps mono 16 kHz (training only).

  PYTHONUTF8=1 E:/traning_ai/.venv/Scripts/python.exe coordination/claude/evidence/AI-43_2026-12-21/fetch.py

Rules (TASKS §AI-43, fixed before download): A = title with Vietnamese letters, shuffle seed 43, ≤ 40 min/channel, ≤ 30 h;
B = title WITHOUT Vietnamese letters, shuffle seed 4343, ≤ 20 min/channel, ≤ 5 h. Licence re-checked at download (must contain
"Creative Commons"). Resumable: selection.json records status + sha256. Output D:/data_training_ai/ai43_audio/<id>.opus.
"""
import hashlib, json, random, re, subprocess
from pathlib import Path

from yt_dlp import YoutubeDL

HERE, OUT, TMP = Path(__file__).parent, Path("D:/data_training_ai/ai43_audio"), Path("D:/tmp/ai43_dl")
OUT.mkdir(parents=True, exist_ok=True)
TMP.mkdir(parents=True, exist_ok=True)
SEL = HERE / "selection.json"
RULES = {"A": dict(seed=43, vi=True, channel_cap_s=40 * 60, total_cap_s=30 * 3600),
         "B": dict(seed=4343, vi=False, channel_cap_s=20 * 60, total_cap_s=5 * 3600)}
VI = re.compile(r"[ăâđêôơưạảấầẩẫậắằẳẵặẹẻẽếềểễệỉịọỏốồổỗộớờởỡợụủứừửữựỳỵỷỹ]", re.I)

if SEL.exists():
    sel = json.loads(SEL.read_text(encoding="utf-8"))
else:
    cands, items = json.loads((HERE / "candidates.json").read_text(encoding="utf-8"))["candidates"], []
    for source, r in RULES.items():
        pool = [c for c in cands if c["source"] == source and bool(VI.search(c["title"] or "")) == r["vi"]]
        random.Random(r["seed"]).shuffle(pool)
        per_ch, total = {}, 0
        for c in pool:
            d = c["duration_s"]
            if total + d > r["total_cap_s"] or per_ch.get(c["channel"], 0) + d > r["channel_cap_s"]:
                continue
            per_ch[c["channel"]] = per_ch.get(c["channel"], 0) + d
            total += d
            items.append({k: c[k] for k in ("id", "source", "channel", "title", "duration_s")} | {"status": "todo"})
        print(source, sum(i["source"] == source for i in items), "videos", round(total / 3600, 1), "h", len(per_ch), "channels", flush=True)
    sel = {"rules": RULES, "items": items}
save = lambda: SEL.write_text(json.dumps(sel, ensure_ascii=False, indent=1), encoding="utf-8")  # noqa: E731
save()

ydl = YoutubeDL({"format": "bestaudio/best", "quiet": True, "noprogress": True, "retries": 5, "fragment_retries": 5,
                 "outtmpl": str(TMP / "ai43_%(id)s.%(ext)s")})
for it in sel["items"]:
    dst = OUT / f"{it['id']}.opus"
    if it["status"] == "ok" and dst.exists():
        continue
    try:
        info = ydl.extract_info(f"https://www.youtube.com/watch?v={it['id']}", download=False)
        if "Creative Commons" not in (info.get("license") or ""):
            it["status"] = f"skipped: licence {info.get('license')!r}"
            save()
            continue
        src = Path(ydl.prepare_filename(ydl.extract_info(info["webpage_url"], download=True)))
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(src), "-vn", "-ac", "1", "-ar", "16000", "-c:a", "libopus", "-b:a", "32k",
                        str(dst)], check=True)
        src.unlink(missing_ok=True)
        it.update(status="ok", license_at_download=info.get("license"), sha256=hashlib.sha256(dst.read_bytes()).hexdigest())
    except Exception as e:  # keep going; the item records why
        it["status"] = "error: " + str(e).splitlines()[0][:160]
    save()
    print(it["status"][:30], it["id"], it["source"], it["channel"], flush=True)
for s in RULES:
    ok = [i for i in sel["items"] if i["status"] == "ok" and i["source"] == s]
    print("done", s, len(ok), "videos", round(sum(i["duration_s"] for i in ok) / 3600, 1), "h", len({i["channel"] for i in ok}), "channels")
