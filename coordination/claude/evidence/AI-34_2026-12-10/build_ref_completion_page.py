"""AI-34: completion page for football test references that may miss the end of their 20 s clip (follow-up of the ref check).

  python coordination/claude/evidence/AI-34_2026-12-10/build_ref_completion_page.py
→ D:/tmp/ai34/review/football_ref_completion.html (local, audio embedded).

Clips: answered missing_* in ref_check_received_khoatm.json, the one whose note contradicts its "complete" answer, and every not-yet-checked
clip whose PhoWhisper/reference length ratio > 1.3. The page shows ONLY the current human reference — no machine text — and lets the
annotator mark it complete or type the missing words (start / end / middle), so the corrected test stays 100 % human-transcribed.
"""
import base64, html, json, re, sys, unicodedata, zipfile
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
checked = {a["id"]: a for a in json.loads((HERE / "ref_check_received_khoatm.json").read_text(encoding="utf-8"))["answers"]}
CONTRADICTION = "bản người thiếu"            # note says the reference is missing words although "complete" was picked
picked = [k for k, a in checked.items() if a["answer"].startswith("missing") or CONTRADICTION in a["note"]]
picked += sorted((k for k in items if k not in checked and ratio[k] > 1.3), key=lambda k: items[k]["member"])
zf = zipfile.ZipFile(EVAL / "eval_audio.zip")
cards = []
for n, k in enumerate(picked, 1):
    audio = base64.b64encode(zf.read(items[k]["member"])).decode()
    prior = checked.get(k)
    hint = f'<p class="prior">Lần kiểm trước: {html.escape(prior["answer"])} — {html.escape(prior["note"])}</p>' if prior else ""
    cards.append(f"""<section class="card" data-id="{k}"><h2>Đoạn {n} / {{TOTAL}}</h2>{hint}
<audio controls preload="none" src="data:audio/wav;base64,{audio}"></audio>
<p class="lbl">Bản người chép hiện tại:</p><p class="ref">{html.escape(items[k]['ref'])}</p>
<label><input type="radio" name="{k}" value="complete"> Đã đủ, không cần thêm</label>
<label><input type="radio" name="{k}" value="completed"> Thiếu — gõ phần còn thiếu bên dưới</label>
<label><input type="radio" name="{k}" value="unclear"> Không nghe rõ / bỏ đoạn này khỏi test</label>
<div class="add"><input data-part="start" placeholder="Phần thiếu ở ĐẦU (nếu có)"><input data-part="end" placeholder="Phần thiếu ở CUỐI (nếu có)">
<input data-part="middle" placeholder="Phần thiếu ở GIỮA (nếu có) — ghi cả vị trí, vd: sau chữ 'BÀN THẮNG': ..."></div></section>""")
page = f"""<!doctype html><html lang="vi"><meta charset="utf-8"><title>AI-34 bổ sung bản chép bóng đá</title>
<style>body{{font-family:system-ui,sans-serif;max-width:860px;margin:24px auto;padding:0 16px;color:#222}}.card{{border:1px solid #ddd;border-radius:10px;padding:16px;margin:16px 0}}
audio{{width:100%}}.lbl{{font-size:13px;color:#666;margin:10px 0 2px}}.ref{{background:#eef6ee;padding:8px;border-radius:6px}}.prior{{font-size:13px;color:#a15c00}}
label{{display:block;margin:4px 0}}.add input{{width:100%;margin-top:6px;padding:6px;box-sizing:border-box}}button{{font-size:16px;padding:10px 18px}}</style>
<h1>Bổ sung bản người chép — {len(picked)} đoạn bóng đá (AI-34)</h1>
<p>Nghe đoạn 20 giây. Nếu bản hiện tại đã ghi hết lời bình luận → chọn <b>Đã đủ</b>. Nếu thiếu → chọn <b>Thiếu</b> và <b>gõ đúng phần còn thiếu</b>
(chữ thường hay hoa đều được, số có thể gõ chữ số). Trang này không có bản máy. Xong bấm <b>Xuất kết quả</b>.</p>
<p>Người chép: <input id="rater" placeholder="tên"></p>{''.join(cards).replace('{TOTAL}', str(len(picked)))}
<button onclick="exp()">Xuất kết quả</button> <span id="msg"></span>
<script>
function exp(){{const ans=[...document.querySelectorAll('.card')].map(c=>{{const s=c.querySelector('input[type=radio]:checked'),p={{}};
c.querySelectorAll('[data-part]').forEach(i=>{{if(i.value.trim())p[i.dataset.part]=i.value.trim()}});return {{id:c.dataset.id,answer:s?s.value:null,add:p}}}});
const bad=ans.filter(a=>!a.answer||(a.answer==='completed'&&!Object.keys(a.add).length)).length;
if(bad&&!confirm(bad+' đoạn chưa chọn hoặc chọn "Thiếu" mà chưa gõ phần thiếu. Vẫn xuất?'))return;const r=document.getElementById('rater').value||'unknown';
const blob=new Blob([JSON.stringify({{schema:'ai34-football-ref-completion-v1',rater:r,exported_at:new Date().toISOString(),machine_text_shown:false,answers:ans}},null,1)],{{type:'application/json'}});
const a=document.createElement('a');a.href=URL.createObjectURL(blob);a.download='football_ref_completion_'+r+'.json';a.click();document.getElementById('msg').textContent='Đã xuất.'}}
</script></html>"""
out = Path("D:/tmp/ai34/review/football_ref_completion.html")
out.write_text(page, encoding="utf-8")
(HERE / "ref_completion_selection.json").write_text(json.dumps({"clips": picked}, indent=1), encoding="utf-8")
print(out, len(picked), "clips", round(out.stat().st_size / 1e6, 1), "MB")
