"""AI-38: transcription page for the football_v4 test clips (empty boxes, no machine text → HUMAN_VERIFIED test refs).

  PYTHONUTF8=1 ai-core/.venv/Scripts/python.exe coordination/claude/evidence/AI-38_2026-12-17/build_page.py
→ C:/Users/PC/Downloads/AI-38_chep_bong_da.html (audio embedded, 32 kbps MP3 copies). The export is the only source of the test refs.
"""
import base64, json
from pathlib import Path

HERE, MP3 = Path(__file__).parent, Path("E:/tmp/ai38/mp3")
KIND = {"binh_luan_tran": "bình luận trận", "ban_tin": "bản tin / phóng sự", "phan_tich": "phân tích / sau trận"}
clips = json.loads((HERE / "football_v4_selection.json").read_text(encoding="utf-8"))["clips"]
cards = []
for n, c in enumerate(clips, 1):
    audio = base64.b64encode((MP3 / f"{c['id']}.mp3").read_bytes()).decode()
    cards.append(f"""<section class="card" data-id="{c['id']}"><h2>Đoạn {n} / {len(clips)} <small>{KIND[c['kind']]}</small></h2>
<audio controls preload="none" src="data:audio/mpeg;base64,{audio}"></audio>
<textarea rows="4" placeholder="Chép lời nói nghe được trong 20 giây"></textarea>
<label><input type="radio" name="{c['id']}" value="done"> Đã chép xong (nghe hết 20 giây)</label>
<label><input type="radio" name="{c['id']}" value="drop"> Bỏ đoạn này: không có lời nói / chỉ có nhạc hoặc tiếng sân / không phải tiếng Việt / không nghe rõ</label></section>""")
page = f"""<!doctype html><html lang="vi"><meta charset="utf-8"><title>AI-38 chép lời bóng đá</title>
<style>body{{font-family:system-ui,sans-serif;max-width:860px;margin:24px auto;padding:0 16px;color:#222}}.card{{border:1px solid #ddd;border-radius:10px;padding:16px;margin:16px 0}}
audio{{width:100%}}textarea{{width:100%;box-sizing:border-box;font-size:15px;padding:8px;margin:8px 0}}label{{display:block;margin:4px 0}}
button{{font-size:16px;padding:10px 18px}}small{{color:#888;font-weight:normal}}#bar{{position:sticky;top:0;background:#fff;padding:8px 0;border-bottom:1px solid #eee}}</style>
<h1>Chép lời — {len(clips)} đoạn bóng đá (AI-38, tập test)</h1>
<p>Đây là tập <b>test</b> mới đo phụ đề tự động trên video bóng đá (bình luận trận, bản tin, phân tích).
Nghe <b>hết</b> mỗi đoạn 20 giây và chép <b>toàn bộ lời nói</b> theo thứ tự. Chữ bị cắt ở đầu/cuối đoạn: ghi phần nghe được.
Nhiều người nói: ghi nối tiếp. Tiếng hò reo, nhạc nền: không ghi. Chữ hoa/thường, dấu câu, chữ số đều được. Tên cầu thủ/tiếng Anh: ghi như nghe.
Đoạn chỉ có nhạc / tiếng sân / không nghe rõ lời: chọn <b>Bỏ</b>. Trang không có chữ máy. Tiến độ lưu trong trình duyệt; có thể xuất nhiều lần.</p>
<div id="bar">Người chép: <input id="rater" placeholder="tên"> <button onclick="exp()">Xuất kết quả</button> <span id="msg"></span> <span id="cnt"></span></div>
{''.join(cards)}
<script>
const K='ai38_football_v4';const saved=JSON.parse(localStorage.getItem(K)||'{{}}');
const count=()=>{{document.getElementById('cnt').textContent=Object.values(saved).filter(s=>s.answer).length+' / {len(clips)} đoạn đã chọn'}};
document.querySelectorAll('.card').forEach(c=>{{const t=c.querySelector('textarea'),s=saved[c.dataset.id];
if(s){{t.value=s.text||'';if(s.answer)c.querySelector('input[value='+s.answer+']').checked=true}}
const keep=()=>{{const r=c.querySelector('input[type=radio]:checked');saved[c.dataset.id]={{text:t.value,answer:r?r.value:null}};localStorage.setItem(K,JSON.stringify(saved));count()}};
t.addEventListener('input',keep);c.querySelectorAll('input[type=radio]').forEach(r=>r.addEventListener('change',keep))}});count();
function exp(){{const ans=[...document.querySelectorAll('.card')].map(c=>{{const s=c.querySelector('input[type=radio]:checked');
return {{id:c.dataset.id,answer:s?s.value:null,text:c.querySelector('textarea').value.trim()}}}});
const bad=ans.filter(a=>!a.answer||(a.answer==='done'&&!a.text)).length;
if(bad&&!confirm(bad+' đoạn chưa chọn hoặc ô trống. Vẫn xuất?'))return;const r=document.getElementById('rater').value||'unknown';
const blob=new Blob([JSON.stringify({{schema:'ai38-football-v4-transcripts',rater:r,exported_at:new Date().toISOString(),machine_text_shown:false,answers:ans}},null,1)],{{type:'application/json'}});
const a=document.createElement('a');a.href=URL.createObjectURL(blob);a.download='football_v4_'+r+'.json';a.click();document.getElementById('msg').textContent='Đã xuất.'}}
</script></html>"""
out = Path("C:/Users/PC/Downloads/AI-38_chep_bong_da.html")
out.write_text(page, encoding="utf-8")
print(out, len(clips), "clips", round(out.stat().st_size / 1e6, 1), "MB")
