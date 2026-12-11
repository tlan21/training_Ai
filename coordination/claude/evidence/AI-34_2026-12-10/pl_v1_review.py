"""AI-34 phase 2 review: stats of Kaggle kernel asr-pseudo-label-v1 output + a 30-window listening page for the user.

  ai-core/.venv/Scripts/python.exe -I coordination/claude/evidence/AI-34_2026-12-10/pl_v1_review.py
Inputs (downloaded kernel output, untrusted data): D:/tmp/ai34/pl_v1/{summary.json,all_windows.jsonl,pseudo_labels.jsonl},
D:/tmp/ai34/pl_v1/spot30/windows/<id>.flac (only the 30 sampled windows; sha256 checked against provenance).
Outputs: pl_v1_report.json (here), pl_v1_spot_selection.json (here), D:/tmp/ai34/review/pl_v1_spot30.html (local only).

Spot check (fixed before anyone listens): 30 kept windows, random.Random(3434).sample. The page SHOWS the machine label — it judges
label quality, it never creates a reference. Go to phase 3 iff (badly wrong + not commentary) ≤ 6/30 (20%); otherwise tighten the filter first.
"""
import base64, collections, hashlib, html, json, random, statistics, sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
HERE, PL = Path(__file__).parent, Path("D:/tmp/ai34/pl_v1")
summary = json.loads((PL / "summary.json").read_text(encoding="utf-8"))
A = [json.loads(l) for l in (PL / "all_windows.jsonl").read_text(encoding="utf-8").splitlines()]
K = [json.loads(l) for l in (PL / "pseudo_labels.jsonl").read_text(encoding="utf-8").splitlines()]
kept = [a for a in A if not a["reject"]]
assert len(kept) == len(K) == summary["kept"], (len(kept), len(K), summary["kept"])
per_ch = collections.Counter(k["channel"] for k in K)
per_vid = collections.Counter(k["video_id"] for k in K)
report = {"summary": summary, "kept_hours": round(sum(k["end"] - k["start"] for k in K) / 3600, 2),
          "keep_rate": round(len(K) / len(A), 3),
          "reject_combos_top": [[list(c), n] for c, n in collections.Counter(tuple(a["reject"]) for a in A if a["reject"]).most_common(8)],
          "kept_teacher_cer_median": round(statistics.median(a["teacher_cer"] for a in kept), 4),
          "kept_chars_per_s_median": round(statistics.median(a["chars_per_s"] for a in kept), 1),
          "videos_zero_kept": len({a["video_id"] for a in A} - set(per_vid)), "videos": len({a["video_id"] for a in A}),
          "channels_kept": len(per_ch), "top_channels": [[c, n, round(n / len(K), 3)] for c, n in per_ch.most_common(5)],
          "sha256": {f: hashlib.sha256((PL / f).read_bytes()).hexdigest() for f in ("summary.json", "all_windows.jsonl", "pseudo_labels.jsonl")}}
(HERE / "pl_v1_report.json").write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")

spot = random.Random(3434).sample(K, 30)
cards = []
for n, k in enumerate(spot, 1):
    audio = (PL / "spot30/windows" / f"{k['window_id']}.flac").read_bytes()
    assert hashlib.sha256(audio).hexdigest() == k["provenance"]["audio_sha256"], k["window_id"]
    wid = k["window_id"]
    opts = "".join(f'<label><input type="radio" name="{wid}" value="{v}"> {t}</label>' for v, t in (
        ("correct", "Đúng hết (hoặc chỉ sai dấu câu/viết hoa)"), ("minor", "Sai nhẹ — 1–2 từ"), ("major", "Sai nhiều — >2 từ, thiếu/thừa câu"),
        ("not_commentary", "Không phải lời nói tiếng Việt (nhạc, tiếng ồn, tiếng nước ngoài)"), ("unclear", "Không nghe rõ / không chắc")))
    cards.append(f"""<section class="card" data-id="{wid}"><h2>Đoạn {n} / {len(spot)}</h2>
<audio controls preload="none" src="data:audio/flac;base64,{base64.b64encode(audio).decode()}"></audio>
<p class="lbl">Nhãn máy (PhoWhisper, đã qua bộ lọc):</p><p class="hyp">{html.escape(k['text'])}</p>
<div class="opts">{opts}</div><input class="note" data-note="{wid}" placeholder="Ghi chú (tuỳ chọn), vd: 'Quang Hải' bị chép thành 'Quang Hài'"></section>""")
page = f"""<!doctype html><html lang="vi"><meta charset="utf-8"><title>AI-34 kiểm nhãn giả</title>
<style>body{{font-family:system-ui,sans-serif;max-width:860px;margin:24px auto;padding:0 16px;color:#222}}.card{{border:1px solid #ddd;border-radius:10px;padding:16px;margin:16px 0}}
audio{{width:100%}}.lbl{{font-size:13px;color:#666;margin:10px 0 2px}}.hyp{{background:#f4f4f4;padding:8px;border-radius:6px}}
.opts label{{display:block;margin:4px 0}}.note{{width:100%;margin-top:8px;padding:6px}}button{{font-size:16px;padding:10px 18px}}</style>
<h1>Kiểm nhãn giả — 30 đoạn bóng đá (AI-34)</h1>
<p>Nghe từng đoạn 20 giây và so với <b>nhãn máy</b> bên dưới. Không cần chép lại. Xong bấm <b>Xuất kết quả</b> rồi gửi file JSON tải về.</p>
<p>Người kiểm: <input id="rater" placeholder="tên"></p>{''.join(cards)}
<button onclick="exp()">Xuất kết quả</button> <span id="msg"></span>
<script>
function exp(){{const ans=[...document.querySelectorAll('.card')].map(c=>{{const id=c.dataset.id,s=c.querySelector('input[type=radio]:checked');
return {{id,answer:s?s.value:null,note:c.querySelector('.note').value}}}});const miss=ans.filter(a=>!a.answer).length;
if(miss&&!confirm(miss+' đoạn chưa chọn. Vẫn xuất?'))return;const r=document.getElementById('rater').value||'unknown';
const blob=new Blob([JSON.stringify({{schema:'ai34-pseudo-spot-v1',rater:r,exported_at:new Date().toISOString(),answers:ans}},null,1)],{{type:'application/json'}});
const a=document.createElement('a');a.href=URL.createObjectURL(blob);a.download='pl_v1_spot30_'+r+'.json';a.click();document.getElementById('msg').textContent='Đã xuất.'}}
</script></html>"""
out = Path("D:/tmp/ai34/review/pl_v1_spot30.html")
out.parent.mkdir(parents=True, exist_ok=True)
out.write_text(page, encoding="utf-8")
(HERE / "pl_v1_spot_selection.json").write_text(json.dumps({"seed": 3434, "rule": "go to phase 3 iff major + not_commentary <= 6/30",
                                                            "windows": [{"window_id": k["window_id"], "channel": k["channel"]} for k in spot]},
                                                           ensure_ascii=False, indent=1), encoding="utf-8")
print(json.dumps({k: v for k, v in report.items() if k != "sha256"}, ensure_ascii=False))
print(out, round(out.stat().st_size / 1e6, 1), "MB")
