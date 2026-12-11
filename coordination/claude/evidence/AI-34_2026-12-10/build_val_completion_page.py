"""AI-34 phase 3 v2: completion page for the 28 human football VAL clips (the val refs omit commentary, see TASKS §AI-34 phase 3 result).

  ai-core/.venv/Scripts/python.exe coordination/claude/evidence/AI-34_2026-12-10/build_val_completion_page.py
→ D:/tmp/ai34/review/football_val_completion.html (local, audio embedded) + val_completion_selection.json.

Unlike build_ref_completion_page.py (start/end/middle fields; 2 middle additions had no position and were lost) each card has ONE text box
pre-filled with the annotator's own previous transcription (raw_transcription, human) that is edited in place into the full transcript.
No machine text is shown, so the completed val stays 100 % human-transcribed.
"""
import base64, html, json, sys, zipfile
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
HERE = Path(__file__).parent
DATA = Path("D:/data_training_ai/asr_pseudo_distill_v1_20261211/kaggle_dataset")
items = [i for i in json.loads((DATA / "asr_domain_manifest.json").read_text(encoding="utf-8"))["items"] if i["extra"]["source"] == "football_human"]
assert len(items) == 28
zf = zipfile.ZipFile(DATA / "domain_audio.zip")
cards = []
for n, it in enumerate(items, 1):
    k, ref = Path(it["path"]).stem, it["extra"]["raw_transcription"]
    audio = base64.b64encode(zf.read(it["path"])).decode()
    cards.append(f"""<section class="card" data-id="{k}" data-orig="{html.escape(ref)}"><h2>Đoạn {n} / {len(items)} <small>{html.escape(it['group'])}</small></h2>
<audio controls preload="none" src="data:audio/wav;base64,{audio}"></audio>
<p class="lbl">Bản người chép hiện tại (sửa trực tiếp thành bản ĐẦY ĐỦ của cả 20 giây):</p>
<textarea rows="4">{html.escape(ref)}</textarea>
<label><input type="radio" name="{k}" value="complete"> Bản trên đã đủ (đã nghe hết 20 giây)</label>
<label><input type="radio" name="{k}" value="edited"> Đã sửa / bổ sung trong ô trên</label>
<label><input type="radio" name="{k}" value="unclear"> Không nghe rõ / bỏ đoạn này khỏi val</label></section>""")
page = f"""<!doctype html><html lang="vi"><meta charset="utf-8"><title>AI-34 bổ sung bản chép val bóng đá</title>
<style>body{{font-family:system-ui,sans-serif;max-width:860px;margin:24px auto;padding:0 16px;color:#222}}.card{{border:1px solid #ddd;border-radius:10px;padding:16px;margin:16px 0}}
audio{{width:100%}}.lbl{{font-size:13px;color:#666;margin:10px 0 2px}}textarea{{width:100%;box-sizing:border-box;font-size:15px;padding:8px;background:#eef6ee}}
label{{display:block;margin:4px 0}}button{{font-size:16px;padding:10px 18px}}small{{color:#888;font-weight:normal}}</style>
<h1>Bổ sung bản người chép — 28 đoạn val bóng đá (AI-34)</h1>
<p>Nghe <b>hết</b> đoạn 20 giây. Ô xanh là bản bạn chép trước đây; nhiều đoạn chỉ ghi phần đầu hoặc có chữ bị cắt.
Sửa trực tiếp trong ô để có <b>toàn bộ lời bình luận</b> của đoạn (đầu, giữa, cuối; chữ bị cắt ở mép đoạn ghi đúng phần nghe được).
Chữ hoa/thường, dấu câu, chữ số đều được. Trang không có bản máy. Xong bấm <b>Xuất kết quả</b>.</p>
<p>Người chép: <input id="rater" placeholder="tên"></p>{''.join(cards)}
<button onclick="exp()">Xuất kết quả</button> <span id="msg"></span>
<script>
document.querySelectorAll('.card textarea').forEach(t=>t.addEventListener('input',()=>{{const r=t.closest('.card').querySelector('input[value=edited]');r.checked=true}}));
function exp(){{const ans=[...document.querySelectorAll('.card')].map(c=>{{const s=c.querySelector('input[type=radio]:checked');
const text=c.querySelector('textarea').value.trim();return {{id:c.dataset.id,answer:s?s.value:null,text:text,changed:text!==c.dataset.orig.trim()}}}});
const bad=ans.filter(a=>!a.answer).length;
if(bad&&!confirm(bad+' đoạn chưa chọn. Vẫn xuất?'))return;const r=document.getElementById('rater').value||'unknown';
const blob=new Blob([JSON.stringify({{schema:'ai34-football-val-completion-v1',rater:r,exported_at:new Date().toISOString(),machine_text_shown:false,answers:ans}},null,1)],{{type:'application/json'}});
const a=document.createElement('a');a.href=URL.createObjectURL(blob);a.download='football_val_completion_'+r+'.json';a.click();document.getElementById('msg').textContent='Đã xuất.'}}
</script></html>"""
out = Path("D:/tmp/ai34/review/football_val_completion.html")
out.write_text(page, encoding="utf-8")
(HERE / "val_completion_selection.json").write_text(json.dumps({"clips": [Path(i["path"]).stem for i in items]}, indent=1), encoding="utf-8")
print(out, len(items), "clips", round(out.stat().st_size / 1e6, 1), "MB")
