"""AI-35 A: transcription page for the realworld_v1 test clips (empty boxes, no machine text → HUMAN_VERIFIED test refs).

  PYTHONUTF8=1 ai-core/.venv/Scripts/python.exe coordination/claude/evidence/AI-35_2026-12-14/build_realworld_page.py
→ C:/Users/PC/Downloads/AI-35_chep_video_that.html (audio embedded). The export is the only source of the test refs.
"""
import base64, html, json
from pathlib import Path

HERE, CLIPS = Path(__file__).parent, Path("E:/tmp/ai35/clips")
GENRE = {"tin_tuc": "tin tức", "noi_chuyen": "nói chuyện", "vlog": "vlog", "review_man_hinh": "review / quay màn hình",
         "bai_giang": "bài giảng", "binh_luan": "bình luận"}
clips = json.loads((HERE / "realworld_v1_selection.json").read_text(encoding="utf-8"))["clips"]
cards = []
for n, c in enumerate(clips, 1):
    # page copy only: 32 kbps MP3 (E:/tmp/ai35/mp3, ffmpeg -ac 1 -ar 16000 -b:a 32k) → ~5 MB page; scoring uses the WAV clips
    audio = base64.b64encode((CLIPS.parent / "mp3" / f"{c['id']}.mp3").read_bytes()).decode()
    cards.append(f"""<section class="card" data-id="{c['id']}"><h2>Đoạn {n} / {len(clips)} <small>{GENRE[c['genre']]}</small></h2>
<audio controls preload="none" src="data:audio/mpeg;base64,{audio}"></audio>
<textarea rows="4" placeholder="Chép lời nói nghe được trong 20 giây"></textarea>
<label><input type="radio" name="{c['id']}" value="done"> Đã chép xong (nghe hết 20 giây)</label>
<label><input type="radio" name="{c['id']}" value="drop"> Bỏ đoạn này: không có lời nói / chỉ có nhạc / không phải tiếng Việt / không nghe rõ</label></section>""")
page = f"""<!doctype html><html lang="vi"><meta charset="utf-8"><title>AI-35 chép lời video thật</title>
<style>body{{font-family:system-ui,sans-serif;max-width:860px;margin:24px auto;padding:0 16px;color:#222}}.card{{border:1px solid #ddd;border-radius:10px;padding:16px;margin:16px 0}}
audio{{width:100%}}textarea{{width:100%;box-sizing:border-box;font-size:15px;padding:8px;margin:8px 0}}label{{display:block;margin:4px 0}}
button{{font-size:16px;padding:10px 18px}}small{{color:#888;font-weight:normal}}</style>
<h1>Chép lời — {len(clips)} đoạn video thật (AI-35, tập test)</h1>
<p>Đây là tập <b>test</b> đo phụ đề tự động trên video đời thường (tin tức, nói chuyện, vlog, quay màn hình, bài giảng, bình luận).
Nghe <b>hết</b> mỗi đoạn 20 giây và chép <b>toàn bộ lời nói</b> theo thứ tự. Chữ bị cắt ở đầu/cuối đoạn: ghi phần nghe được.
Nhiều người nói: ghi nối tiếp. Lời bài hát nền: không ghi. Chữ hoa/thường, dấu câu, chữ số đều được. Tiếng Anh/tên riêng: ghi như nghe.
Trang không có chữ máy. Có thể xuất nhiều lần; tiến độ lưu trong trình duyệt. Xong bấm <b>Xuất kết quả</b>.</p>
<p>Người chép: <input id="rater" placeholder="tên"></p>{''.join(cards)}
<button onclick="exp()">Xuất kết quả</button> <span id="msg"></span>
<script>
const K='ai35_realworld_v1';const saved=JSON.parse(localStorage.getItem(K)||'{{}}');
document.querySelectorAll('.card').forEach(c=>{{const t=c.querySelector('textarea'),s=saved[c.dataset.id];
if(s){{t.value=s.text||'';if(s.answer)c.querySelector('input[value='+s.answer+']').checked=true}}
const keep=()=>{{const r=c.querySelector('input[type=radio]:checked');saved[c.dataset.id]={{text:t.value,answer:r?r.value:null}};localStorage.setItem(K,JSON.stringify(saved))}};
t.addEventListener('input',keep);c.querySelectorAll('input[type=radio]').forEach(r=>r.addEventListener('change',keep))}});
function exp(){{const ans=[...document.querySelectorAll('.card')].map(c=>{{const s=c.querySelector('input[type=radio]:checked');
return {{id:c.dataset.id,answer:s?s.value:null,text:c.querySelector('textarea').value.trim()}}}});
const bad=ans.filter(a=>!a.answer||(a.answer==='done'&&!a.text)).length;
if(bad&&!confirm(bad+' đoạn chưa chọn hoặc ô trống. Vẫn xuất?'))return;const r=document.getElementById('rater').value||'unknown';
const blob=new Blob([JSON.stringify({{schema:'ai35-realworld-v1-transcripts',rater:r,exported_at:new Date().toISOString(),machine_text_shown:false,answers:ans}},null,1)],{{type:'application/json'}});
const a=document.createElement('a');a.href=URL.createObjectURL(blob);a.download='realworld_v1_'+r+'.json';a.click();document.getElementById('msg').textContent='Đã xuất.'}}
</script></html>"""
out = Path("C:/Users/PC/Downloads/AI-35_chep_video_that.html")
out.write_text(page, encoding="utf-8")
print(out, len(clips), "clips", round(out.stat().st_size / 1e6, 1), "MB")
