"""AI-36 review: stats of Kaggle kernel asr-pseudo-label-v2 output + a 30-window listening page (copy of AI-34 pl_v1_review.py).

  PYTHONUTF8=1 python -I coordination/claude/evidence/AI-36_2026-12-14/pl_v2_review.py
Inputs (downloaded kernel output, untrusted data): E:/tmp/ai36/kout_v3/{summary.json,all_windows.jsonl,pseudo_labels.jsonl,windows/<id>.flac}
(sha256 of each sampled window checked against provenance). Outputs: pl_v2_report.json, pl_v2_spot_selection.json (here),
C:/Users/PC/Downloads/AI-36_kiem_nhan_gia.html (local only; audio re-encoded to MP3 64 kbps to keep the page small).

Spot check (registered in TASKS §AI-36 before anyone listens): 30 kept windows, random.Random(3636).sample. The page SHOWS the machine
label — it judges label quality, it never creates a reference. Go to training iff (major + not_speech) <= 6/30; otherwise tighten filter first.
"""
import base64, collections, hashlib, html, json, random, statistics, subprocess, sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
HERE, PL, MP3 = Path(__file__).parent, Path("E:/tmp/ai36/kout_v3"), Path("E:/tmp/ai36/spot_mp3")
summary = json.loads((PL / "summary.json").read_text(encoding="utf-8"))
A = [json.loads(l) for l in (PL / "all_windows.jsonl").read_text(encoding="utf-8").splitlines()]
K = [json.loads(l) for l in (PL / "pseudo_labels.jsonl").read_text(encoding="utf-8").splitlines()]
kept = [a for a in A if not a["reject"]]
assert len(kept) == len(K) == summary["kept"], (len(kept), len(K), summary["kept"])

sel = {i["id"]: i for i in json.loads((HERE / "selection.json").read_text(encoding="utf-8"))["items"] if i["status"] == "ok"}
rw = json.loads((HERE.parent / "AI-35_2026-12-14/realworld_v1_selection.json").read_text(encoding="utf-8"))["videos"]
assert {k["video_id"] for k in K} <= set(sel), "label from a video outside selection.json"
assert not {sel[k["video_id"]]["channel"] for k in K} & {v["channel"] for v in rw}, "test channel leaked into pseudo labels"

per_ch = collections.Counter(k["channel"] for k in K)
per_vid = collections.Counter(k["video_id"] for k in K)
genre_s = collections.Counter()
for k in K:
    genre_s[sel[k["video_id"]]["genre"]] += k["end"] - k["start"]
report = {"summary": summary, "kept_hours": round(sum(k["end"] - k["start"] for k in K) / 3600, 2),
          "keep_rate": round(len(K) / len(A), 3),
          "kept_hours_by_genre": {g: round(s / 3600, 2) for g, s in genre_s.most_common()},
          "reject_combos_top": [[list(c), n] for c, n in collections.Counter(tuple(a["reject"]) for a in A if a["reject"]).most_common(8)],
          "kept_teacher_cer_median": round(statistics.median(a["teacher_cer"] for a in kept), 4),
          "kept_chars_per_s_median": round(statistics.median(a["chars_per_s"] for a in kept), 1),
          "videos_zero_kept": len({a["video_id"] for a in A} - set(per_vid)), "videos": len({a["video_id"] for a in A}),
          "channels_kept": len(per_ch), "top_channels": [[c, n, round(n / len(K), 3)] for c, n in per_ch.most_common(5)],
          "sha256": {f: hashlib.sha256((PL / f).read_bytes()).hexdigest() for f in ("summary.json", "all_windows.jsonl", "pseudo_labels.jsonl")}}
(HERE / "pl_v2_report.json").write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")

spot = random.Random(3636).sample(K, 30)
MP3.mkdir(parents=True, exist_ok=True)
cards = []
for n, k in enumerate(spot, 1):
    wid = k["window_id"]
    src = PL / "windows" / f"{wid}.flac"
    assert hashlib.sha256(src.read_bytes()).hexdigest() == k["provenance"]["audio_sha256"], wid
    mp3 = MP3 / f"{wid}.mp3"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(src), "-ac", "1", "-b:a", "64k", str(mp3)], check=True)
    opts = "".join(f'<label><input type="radio" name="{wid}" value="{v}"> {t}</label>' for v, t in (
        ("correct", "Đúng hết (hoặc chỉ sai dấu câu/viết hoa)"), ("minor", "Sai nhẹ — 1–2 từ"), ("major", "Sai nhiều — >2 từ, thiếu/thừa câu"),
        ("not_speech", "Không phải lời nói tiếng Việt (nhạc, tiếng ồn, tiếng nước ngoài)"), ("unclear", "Không nghe rõ / không chắc")))
    cards.append(f"""<section class="card" data-id="{wid}"><h2>Đoạn {n} / {len(spot)}</h2>
<audio controls preload="none" src="data:audio/mpeg;base64,{base64.b64encode(mp3.read_bytes()).decode()}"></audio>
<p class="lbl">Nhãn máy (PhoWhisper, đã qua bộ lọc):</p><p class="hyp">{html.escape(k['text'])}</p>
<div class="opts">{opts}</div><input class="note" data-note="{wid}" placeholder="Ghi chú (tuỳ chọn), vd: tên riêng bị chép sai"></section>""")
page = f"""<!doctype html><html lang="vi"><meta charset="utf-8"><title>AI-36 kiểm nhãn giả</title>
<style>body{{font-family:system-ui,sans-serif;max-width:860px;margin:24px auto;padding:0 16px;color:#222}}.card{{border:1px solid #ddd;border-radius:10px;padding:16px;margin:16px 0}}
audio{{width:100%}}.lbl{{font-size:13px;color:#666;margin:10px 0 2px}}.hyp{{background:#f4f4f4;padding:8px;border-radius:6px}}
.opts label{{display:block;margin:4px 0}}.note{{width:100%;margin-top:8px;padding:6px}}button{{font-size:16px;padding:10px 18px}}</style>
<h1>Kiểm nhãn giả — 30 đoạn video đời thường (AI-36)</h1>
<p>Nghe từng đoạn 20 giây và so với <b>nhãn máy</b> bên dưới. Không cần chép lại. Xong bấm <b>Xuất kết quả</b> rồi gửi file JSON tải về.</p>
<p>Người kiểm: <input id="rater" placeholder="tên"></p>{''.join(cards)}
<button onclick="exp()">Xuất kết quả</button> <span id="msg"></span>
<script>
function exp(){{const ans=[...document.querySelectorAll('.card')].map(c=>{{const id=c.dataset.id,s=c.querySelector('input[type=radio]:checked');
return {{id,answer:s?s.value:null,note:c.querySelector('.note').value}}}});const miss=ans.filter(a=>!a.answer).length;
if(miss&&!confirm(miss+' đoạn chưa chọn. Vẫn xuất?'))return;const r=document.getElementById('rater').value||'unknown';
const blob=new Blob([JSON.stringify({{schema:'ai36-pseudo-spot-v1',rater:r,exported_at:new Date().toISOString(),answers:ans}},null,1)],{{type:'application/json'}});
const a=document.createElement('a');a.href=URL.createObjectURL(blob);a.download='pl_v2_spot30_'+r+'.json';a.click();document.getElementById('msg').textContent='Đã xuất.'}}
</script></html>"""
out = Path("C:/Users/PC/Downloads/AI-36_kiem_nhan_gia.html")
out.write_text(page, encoding="utf-8")
(HERE / "pl_v2_spot_selection.json").write_text(json.dumps({"seed": 3636, "rule": "go to training iff major + not_speech <= 6/30",
                                                            "windows": [{"window_id": k["window_id"], "channel": k["channel"],
                                                                         "genre": sel[k["video_id"]]["genre"]} for k in spot]},
                                                           ensure_ascii=False, indent=1), encoding="utf-8")
print(json.dumps({k: v for k, v in report.items() if k != "sha256"}, ensure_ascii=False))
print(out, round(out.stat().st_size / 1e6, 1), "MB")
