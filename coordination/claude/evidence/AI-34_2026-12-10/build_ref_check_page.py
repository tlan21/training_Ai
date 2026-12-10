"""AI-34: listening page to check whether football test references cover their whole 20 s clip (phase-1 diagnosis).

  python coordination/claude/evidence/AI-34_2026-12-10/build_ref_check_page.py
→ D:/tmp/ai34/review/football_ref_check.html (self-contained, audio embedded; local only).

12 clips: the 9 with the largest PhoWhisper/reference length ratio + 3 controls with ratio closest to 1, shuffled (seed 34); the ratio
is not shown. The page only asks whether the reference is complete — it is NOT a transcription page (test labels must never be typed
over a machine draft); if references turn out incomplete, re-transcription happens on a separate page without machine text.
"""
import base64, html, json, random, re, sys, unicodedata, zipfile
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
HERE = Path(__file__).parent
EVAL = Path("D:/tmp/ai34/eval_ds")
P = re.compile(r"[^\w\s]")
lex = lambda s: " ".join(P.sub(" ", unicodedata.normalize("NFC", s).upper()).split())
items = {i["id"]: i for i in map(json.loads, (EVAL / "eval_items.jsonl").read_text(encoding="utf-8").splitlines()) if i["set"] == "football"}
pho = {r["id"]: r["text"] for r in map(json.loads, (HERE / "kaggle_v3/hyps_phowhisper_large.jsonl").read_text(encoding="utf-8").splitlines())
       if r["set"] == "football"}
ratio = {k: len(lex(pho[k])) / max(1, len(lex(i["ref"]))) for k, i in items.items()}
ranked = sorted(ratio, key=ratio.get)
picked = ranked[-9:] + sorted(ranked, key=lambda k: abs(ratio[k] - 1))[:3]
random.Random(34).shuffle(picked)
zf = zipfile.ZipFile(EVAL / "eval_audio.zip")
cards = []
for n, k in enumerate(picked, 1):
    audio = base64.b64encode(zf.read(items[k]["member"])).decode()
    opts = "".join(f'<label><input type="radio" name="{k}" value="{v}"> {t}</label>' for v, t in (
        ("complete", "Đủ — ghi hết lời nói trong đoạn"), ("missing_start", "Thiếu phần đầu"), ("missing_end", "Thiếu phần cuối"),
        ("missing_middle", "Thiếu ở giữa"), ("wrong", "Sai nội dung (không chỉ thiếu)"), ("unclear", "Không nghe rõ / không chắc")))
    cards.append(f"""<section class="card" data-id="{k}"><h2>Đoạn {n} / {len(picked)}</h2>
<audio controls preload="none" src="data:audio/wav;base64,{audio}"></audio>
<p class="lbl">Bản người chép (đang dùng làm chuẩn để chấm):</p><p class="ref">{html.escape(items[k]['ref'])}</p>
<p class="lbl">Bản máy PhoWhisper (chỉ để so, có thể sai):</p><p class="hyp">{html.escape(pho[k])}</p>
<p class="q">Bản người chép có ghi <b>đủ</b> lời nói trong 20 giây này không?</p><div class="opts">{opts}</div>
<input class="note" data-note="{k}" placeholder="Ghi chú (tuỳ chọn), vd: thiếu câu cuối 'một cầu thủ...'"></section>""")
page = f"""<!doctype html><html lang="vi"><meta charset="utf-8"><title>AI-34 kiểm bản chép bóng đá</title>
<style>body{{font-family:system-ui,sans-serif;max-width:860px;margin:24px auto;padding:0 16px;color:#222}}.card{{border:1px solid #ddd;border-radius:10px;padding:16px;margin:16px 0}}
audio{{width:100%}}.lbl{{font-size:13px;color:#666;margin:10px 0 2px}}.ref{{background:#eef6ee;padding:8px;border-radius:6px}}.hyp{{background:#f4f4f4;padding:8px;border-radius:6px;color:#555}}
.opts label{{display:block;margin:4px 0}}.note{{width:100%;margin-top:8px;padding:6px}}button{{font-size:16px;padding:10px 18px}}</style>
<h1>Kiểm bản người chép — 12 đoạn bóng đá (AI-34)</h1>
<p>Nghe từng đoạn (20 giây) và cho biết <b>bản người chép</b> có ghi đủ lời bình luận không. Không cần chép lại. Bản máy chỉ để tham khảo.
Xong bấm <b>Xuất kết quả</b> rồi gửi file JSON tải về.</p>
<p>Người kiểm: <input id="rater" placeholder="tên"></p>{''.join(cards)}
<button onclick="exp()">Xuất kết quả</button> <span id="msg"></span>
<script>
function exp(){{const ans=[...document.querySelectorAll('.card')].map(c=>{{const id=c.dataset.id,s=c.querySelector('input[type=radio]:checked');
return {{id,answer:s?s.value:null,note:c.querySelector('.note').value}}}});const miss=ans.filter(a=>!a.answer).length;
if(miss&&!confirm(miss+' đoạn chưa chọn. Vẫn xuất?'))return;const r=document.getElementById('rater').value||'unknown';
const blob=new Blob([JSON.stringify({{schema:'ai34-football-ref-check-v1',rater:r,exported_at:new Date().toISOString(),answers:ans}},null,1)],{{type:'application/json'}});
const a=document.createElement('a');a.href=URL.createObjectURL(blob);a.download='football_ref_check_'+r+'.json';a.click();document.getElementById('msg').textContent='Đã xuất.'}}
</script></html>"""
out = Path("D:/tmp/ai34/review/football_ref_check.html")
out.parent.mkdir(parents=True, exist_ok=True)
out.write_text(page, encoding="utf-8")
(HERE / "ref_check_selection.json").write_text(json.dumps({"seed": 34, "clips": [{"id": k, "pho_ref_length_ratio": round(ratio[k], 2)} for k in picked]},
                                                          indent=1), encoding="utf-8")
print(out, round(out.stat().st_size / 1e6, 1), "MB", [round(ratio[k], 2) for k in picked])
