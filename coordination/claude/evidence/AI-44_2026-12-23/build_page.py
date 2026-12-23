"""AI-44: transcription page for realworld_v2 (empty boxes, no machine text). The export is the only source of the test refs.

  PYTHONUTF8=1 ai-core/.venv/Scripts/python.exe coordination/claude/evidence/AI-44_2026-12-23/build_page.py
→ C:/Users/PC/Downloads/AI-44_chep_video_that.html
"""
import base64, json
from pathlib import Path

HERE, MP3 = Path(__file__).resolve().parent, Path("D:/data_training_ai/realworld_v2/mp3")
clips = json.loads((HERE / "selection.json").read_text(encoding="utf-8"))["clips"]
N = len(clips)
OPTS = (("done", "Đã chép xong (nghe hết 20 giây)"), ("no_vi", "Không có lời nói tiếng Việt (chỉ nhạc / tiếng ồn / tiếng nước ngoài / bài hát)"),
        ("unclear", "Có người nói tiếng Việt nhưng không nghe rõ để chép"))
cards = []
for n, c in enumerate(clips, 1):
    audio = base64.b64encode((MP3 / f"{c['id']}.mp3").read_bytes()).decode()
    radios = "".join(f'<label><input type="radio" name="{c["id"]}" value="{v}"> {t}</label>' for v, t in OPTS)
    cards.append(f"""<section class="card" data-id="{c['id']}"><h2>Đoạn {n} / {N}</h2><audio controls preload="none" src="data:audio/mpeg;base64,{audio}"></audio>
<textarea rows="4" spellcheck="false" placeholder="Chép lời nói tiếng Việt nghe được trong 20 giây"></textarea>{radios}</section>""")
JS = """
const K='ai44_realworld_v2',N=__N__,saved=JSON.parse(localStorage.getItem(K)||'{}'),$=i=>document.getElementById(i);
const cards=[...document.querySelectorAll('.card')];
const count=()=>{$('cnt').textContent=cards.filter(c=>saved[c.dataset.id]&&saved[c.dataset.id].answer).length+' / '+N+' đoạn đã chọn'};
cards.forEach(c=>{const t=c.querySelector('textarea'),s=saved[c.dataset.id];
if(s){t.value=s.text||'';if(s.answer)c.querySelector('input[value='+s.answer+']').checked=true}
const keep=()=>{const r=c.querySelector('input:checked');saved[c.dataset.id]={text:t.value,answer:r?r.value:null};localStorage.setItem(K,JSON.stringify(saved));count()};
t.addEventListener('input',keep);c.querySelectorAll('input').forEach(r=>r.addEventListener('change',keep))});count();
$('exp').onclick=()=>{const ans=cards.map(c=>{const r=c.querySelector('input:checked');return{id:c.dataset.id,answer:r?r.value:null,text:c.querySelector('textarea').value.trim()}});
if(!$('rater').value.trim()){$('msg').textContent='Ghi tên người chép trước.';return}
const bad=ans.filter(a=>!a.answer||(a.answer==='done'&&!a.text)).length;if(bad&&!confirm(bad+' đoạn chưa chọn hoặc ô trống. Vẫn xuất?'))return;
const r=$('rater').value.trim(),out={schema:'ai44-realworld-v2-transcripts',rater:r,exported_at:new Date().toISOString(),page_shows_machine_text:false,rater_attests_no_ai:$('noai').checked,answers:ans};
const a=document.createElement('a');a.href=URL.createObjectURL(new Blob([JSON.stringify(out,null,1)],{type:'application/json'}));a.download='realworld_v2_'+r+'.json';a.click();$('msg').textContent='Đã xuất.'};
""".replace("__N__", str(N))
page = f"""<!doctype html><html lang="vi"><meta charset="utf-8"><title>AI-44 chép lời video thật</title>
<style>body{{font-family:system-ui,sans-serif;max-width:860px;margin:24px auto;padding:0 16px;color:#222}}.card{{border:1px solid #ddd;border-radius:10px;padding:16px;margin:16px 0}}
audio{{width:100%}}textarea{{width:100%;box-sizing:border-box;font-size:15px;padding:8px;margin:8px 0}}label{{display:block;margin:4px 0}}button{{font-size:16px;padding:8px 16px}}
#bar{{position:sticky;top:0;background:#fff;padding:8px 0;border-bottom:1px solid #ddd}}</style>
<h1>Chép lời: {N} đoạn video thật (AI-44, tập test)</h1>
<p>Nghe <b>hết</b> mỗi đoạn 20 giây và chép <b>toàn bộ lời nói tiếng Việt</b> theo thứ tự. Chữ bị cắt ở đầu hoặc cuối đoạn: ghi phần nghe được. Nhiều người nói: ghi nối tiếp.
Lời bài hát, tiếng hò reo: không ghi. Chữ hoa, dấu câu, chữ số: viết sao cũng được. Tên riêng và từ tiếng Anh nằm trong câu tiếng Việt: viết đúng chính tả nếu biết, không thì ghi như nghe.</p>
<p><b>Không dùng AI, phụ đề YouTube hay công cụ chép tự động</b>, kể cả để chép nháp rồi sửa. Nếu có dùng thì kết quả so sánh sẽ sai và cả tập này phải bỏ.
Đoạn nào khó quá thì chọn "không nghe rõ". Tiến độ được lưu trong trình duyệt, có thể nghỉ giữa chừng.</p>
<div id="bar">Người chép: <input id="rater" placeholder="tên"> <label style="display:inline"><input type="checkbox" id="noai"> Tôi tự nghe và gõ, không dùng AI</label>
<button id="exp">Xuất kết quả</button> <span id="msg"></span> <span id="cnt"></span></div>
{''.join(cards)}<script>{JS}</script></html>"""
out = Path("C:/Users/PC/Downloads/AI-44_chep_video_that.html")
out.write_text(page, encoding="utf-8")
print(out, N, "clips", round(out.stat().st_size / 1e6, 1), "MB")
