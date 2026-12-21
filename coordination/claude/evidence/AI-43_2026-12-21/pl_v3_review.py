"""AI-43 review: stats of Kaggle kernel asr-pseudo-label-v3 output + a 50-window listening page (30 kept + 20 quiet; pl_v2_review.py base).

  PYTHONUTF8=1 python -I coordination/claude/evidence/AI-43_2026-12-21/pl_v3_review.py
Inputs (downloaded kernel output, untrusted data): D:/tmp/ai43/kout/{summary.json,all_windows.jsonl,pseudo_labels.jsonl,quiet_labels.jsonl,
windows/<id>.flac} (sha256 of each sampled window checked against provenance). Outputs: pl_v3_report.json, pl_v3_spot_selection.json (here),
C:/Users/PC/Downloads/AI-43_kiem_nhan_gia.html (local only; audio re-encoded to MP3 64 kbps).

Spot check (TASKS §AI-43, registered before anyone listens): random.Random(4343) samples 30 kept windows, then 20 quiet windows. The page SHOWS
the machine label — it judges label quality, it never creates a reference. Go to training iff kept (major + not_speech) <= 6/30 AND
quiet windows with clear Vietnamese speech <= 2/20. Quiet hold-out: source-B channels sorted by name, every 5th (index % 5 == 4).
"""
import base64, collections, hashlib, html, json, random, statistics, subprocess, sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
HERE, PL, MP3 = Path(__file__).parent, Path("D:/tmp/ai43/kout"), Path("D:/tmp/ai43/spot_mp3")
read = lambda name: [json.loads(l) for l in (PL / name).read_text(encoding="utf-8").splitlines()]  # noqa: E731
summary = json.loads((PL / "summary.json").read_text(encoding="utf-8"))
A, K, Q = read("all_windows.jsonl"), read("pseudo_labels.jsonl"), read("quiet_labels.jsonl")
assert len([a for a in A if not a["reject"]]) == len(K) == summary["kept"]
assert len([a for a in A if a["quiet"]]) == len(Q) == summary["quiet"] and all(q["text"] == "" for q in Q)
assert not {k["window_id"] for k in K} & {q["window_id"] for q in Q}

sel = {i["id"]: i for i in json.loads((HERE / "selection.json").read_text(encoding="utf-8"))["items"] if i["status"] == "ok"}
assert {r["video_id"] for r in K + Q} <= set(sel), "label from a video outside selection.json"
b_channels = sorted({i["channel"] for i in sel.values() if i["source"] == "B"})
holdout = [c for n, c in enumerate(b_channels) if n % 5 == 4]
source = lambda r: sel[r["video_id"]]["source"]  # noqa: E731
hours = lambda rows: round(sum(r["end"] - r["start"] for r in rows) / 3600, 2)  # noqa: E731
report = {"summary": summary, "kept_hours_by_source": {s: hours([k for k in K if source(k) == s]) for s in "AB"},
          "quiet_hours_by_source": {s: hours([q for q in Q if source(q) == s]) for s in "AB"},
          "quiet_holdout_channels": holdout, "quiet_holdout_windows": sum(q["channel"] in holdout for q in Q),
          "quiet_by_rule": dict(collections.Counter("p_vi" if q["provenance"]["p_vi"] < .05 else "no_speech" for q in Q)),
          "keep_rate": round(len(K) / len(A), 3),
          "reject_combos_top": [[list(c), n] for c, n in collections.Counter(tuple(a["reject"]) for a in A if a["reject"]).most_common(8)],
          "kept_teacher_cer_median": round(statistics.median(a["teacher_cer"] for a in A if not a["reject"]), 4) if K else None,
          "channels_kept": len({k["channel"] for k in K}), "videos": len({a["video_id"] for a in A}),
          "sha256": {f: hashlib.sha256((PL / f).read_bytes()).hexdigest()
                     for f in ("summary.json", "all_windows.jsonl", "pseudo_labels.jsonl", "quiet_labels.jsonl")}}
(HERE / "pl_v3_report.json").write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")

rng = random.Random(4343)
spot = [("kept", k) for k in rng.sample(K, 30)] + [("quiet", q) for q in rng.sample(Q, 20)]
rng.shuffle(spot)  # the rater does not know which kind comes next
MP3.mkdir(parents=True, exist_ok=True)
KEPT_OPTS = (("correct", "Đúng hết (hoặc chỉ sai dấu câu/viết hoa)"), ("minor", "Sai nhẹ — 1–2 từ"), ("major", "Sai nhiều — >2 từ, thiếu/thừa câu"),
             ("not_speech", "Không phải lời nói tiếng Việt (nhạc, tiếng ồn, tiếng nước ngoài)"), ("unclear", "Không nghe rõ / không chắc"))
QUIET_OPTS = (("no_vietnamese", "Đúng là không có lời nói tiếng Việt (im lặng, nhạc, ồn, tiếng nước ngoài)"),
              ("vi_speech", "CÓ lời nói tiếng Việt nghe rõ"), ("unclear", "Không nghe rõ / không chắc"))
cards = []
for n, (kind, r) in enumerate(spot, 1):
    wid = r["window_id"]
    src = PL / "windows" / f"{wid}.flac"
    assert hashlib.sha256(src.read_bytes()).hexdigest() == r["provenance"]["audio_sha256"], wid
    mp3 = MP3 / f"{wid}.mp3"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(src), "-ac", "1", "-b:a", "64k", str(mp3)], check=True)
    opts = "".join(f'<label><input type="radio" name="{wid}" value="{v}"> {t}</label>' for v, t in (KEPT_OPTS if kind == "kept" else QUIET_OPTS))
    label = (f'<p class="lbl">Nhãn máy (PhoWhisper, đã qua bộ lọc):</p><p class="hyp">{html.escape(r["text"])}</p>' if kind == "kept" else
             '<p class="lbl">Máy cho rằng đoạn này <b>không có lời nói tiếng Việt</b> (nhãn rỗng). Đúng không?</p>')
    cards.append(f"""<section class="card" data-id="{wid}" data-kind="{kind}"><h2>Đoạn {n} / {len(spot)}</h2>
<audio controls preload="none" src="data:audio/mpeg;base64,{base64.b64encode(mp3.read_bytes()).decode()}"></audio>
{label}<div class="opts">{opts}</div><input class="note" data-note="{wid}" placeholder="Ghi chú (tuỳ chọn)"></section>""")
page = f"""<!doctype html><html lang="vi"><meta charset="utf-8"><title>AI-43 kiểm nhãn giả</title>
<style>body{{font-family:system-ui,sans-serif;max-width:860px;margin:24px auto;padding:0 16px;color:#222}}.card{{border:1px solid #ddd;border-radius:10px;padding:16px;margin:16px 0}}
audio{{width:100%}}.lbl{{font-size:13px;color:#666;margin:10px 0 2px}}.hyp{{background:#f4f4f4;padding:8px;border-radius:6px}}
.opts label{{display:block;margin:4px 0}}.note{{width:100%;margin-top:8px;padding:6px}}button{{font-size:16px;padding:10px 18px}}</style>
<h1>Kiểm nhãn giả — 50 đoạn thể thao / tiếng nước ngoài (AI-43)</h1>
<p>Nghe từng đoạn 20 giây. Đoạn có <b>nhãn máy</b>: so với lời nói. Đoạn <b>nhãn rỗng</b>: xem có lời nói tiếng Việt không. Không cần chép lại.
Xong bấm <b>Xuất kết quả</b> rồi gửi file JSON tải về.</p>
<p>Người kiểm: <input id="rater" placeholder="tên"></p>{''.join(cards)}
<button onclick="exp()">Xuất kết quả</button> <span id="msg"></span>
<script>
function exp(){{const ans=[...document.querySelectorAll('.card')].map(c=>{{const id=c.dataset.id,s=c.querySelector('input[type=radio]:checked');
return {{id,kind:c.dataset.kind,answer:s?s.value:null,note:c.querySelector('.note').value}}}});const miss=ans.filter(a=>!a.answer).length;
if(miss&&!confirm(miss+' đoạn chưa chọn. Vẫn xuất?'))return;const r=document.getElementById('rater').value||'unknown';
const blob=new Blob([JSON.stringify({{schema:'ai43-pseudo-spot-v1',rater:r,machine_text_shown:true,exported_at:new Date().toISOString(),answers:ans}},null,1)],{{type:'application/json'}});
const a=document.createElement('a');a.href=URL.createObjectURL(blob);a.download='pl_v3_spot50_'+r+'.json';a.click();document.getElementById('msg').textContent='Đã xuất.'}}
</script></html>"""
out = Path("C:/Users/PC/Downloads/AI-43_kiem_nhan_gia.html")
out.write_text(page, encoding="utf-8")
(HERE / "pl_v3_spot_selection.json").write_text(json.dumps({
    "seed": 4343, "rule": "go to training iff kept major + not_speech <= 6/30 and quiet vi_speech <= 2/20",
    "windows": [{"window_id": r["window_id"], "kind": kind, "channel": r["channel"], "source": source(r)} for kind, r in spot]},
    ensure_ascii=False, indent=1), encoding="utf-8")
print(json.dumps({k: v for k, v in report.items() if k != "sha256"}, ensure_ascii=False))
print(out, round(out.stat().st_size / 1e6, 1), "MB")
