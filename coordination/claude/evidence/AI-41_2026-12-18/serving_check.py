"""AI-41 deployment check (user 2026-12-18 chose quality-on-greedy-draft deployment): the SERVED path — /v2/asr in the running container,
which keeps greedy segment timings and re-decodes each segment with beam + LM — on realworld_v1 (47) and football v3 (57).
The gate decoded each whole 20 s clip at once; per-segment decoding resets LM context at pauses, so it is not identical.
Pass (stated before running): served CER_lex < greedy CER_lex (lm_test_report.json) on both sets. Also: one raw response must carry draft_text.

  PYTHONUTF8=1 ai-core/.venv/Scripts/python.exe coordination/claude/evidence/AI-41_2026-12-18/serving_check.py → serving_check.json
"""
import hashlib, json, re, subprocess, sys, time, unicodedata, zipfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[4]
sys.path[:0] = [str(REPO / 'dist/kaggle/kernel-asr-domain-replay'), str(REPO / 'ai-core')]
from football_intake import CONTAINER, transcribe  # noqa: E402
from lm_tune import score  # noqa: E402

HERE, AI35, AI34, EVAL = Path(__file__).parent, REPO / 'coordination/claude/evidence/AI-35_2026-12-14', \
    REPO / 'coordination/claude/evidence/AI-34_2026-12-10', Path('D:/tmp/ai34/eval_ds')
P = re.compile(r'[^\w\s]')
lex = lambda s: ' '.join(P.sub(' ', unicodedata.normalize('NFC', s).upper()).replace('_', ' ').split())  # noqa: E731
out = Path('E:/tmp/ai41/serving')
out.mkdir(parents=True, exist_ok=True)

test = AI35 / 'realworld_v1_test.json'
assert hashlib.sha256(test.read_bytes()).hexdigest().startswith('92e5b3b2')
real = [(Path('E:/tmp/ai35/clips') / f"{c['id']}.wav", c['ref']) for c in json.loads(test.read_text(encoding='utf-8'))['clips']]
items = {i['id']: i for i in map(json.loads, (EVAL / 'eval_items.jsonl').read_text(encoding='utf-8').splitlines()) if i['set'] == 'football'}
football = []
with zipfile.ZipFile(EVAL / 'eval_audio.zip') as zf:
    for c in json.loads((AI34 / 'football_test_v3.json').read_text(encoding='utf-8'))['clips']:
        p = out / f"{c['id']}.wav"
        p.write_bytes(zf.read(items[c['id']]['member']))
        football.append((p, c['ref']))
gate = json.loads((HERE / 'lm_test_report.json').read_text(encoding='utf-8'))
report = {'container': CONTAINER, 'image': subprocess.run(['docker', 'inspect', CONTAINER, '--format', '{{.Config.Image}}'],
                                                           capture_output=True, text=True, check=True).stdout.strip()}
for name, clips in (('realworld_v1', real), ('football_v3', football)):
    t0 = time.time()
    hyps = transcribe([p for p, _ in clips])
    secs = (time.time() - t0) / len(clips)
    c, w, _ = score([{'ref': lex(r)} for _, r in clips], [lex(h) for h in hyps])
    report[name] = {'served_cer_lex': round(c, 4), 'served_wer_lex': round(w, 4), 'gate_greedy': gate[name]['greedy'],
                    'gate_beam_whole_clip': gate[name]['beam_lm'], 'seconds_per_clip_end_to_end': round(secs, 2),
                    'examples': [{'ref': r[:140], 'served': h[:140]} for (_, r), h in list(zip(clips, hyps))[:4]]}
    print(name, json.dumps({k: v for k, v in report[name].items() if k != 'examples'}, ensure_ascii=False), flush=True)
code = ("import json,os,urllib.request,uuid,sys\nb=sys.stdin.buffer.read();k=uuid.uuid4().hex\n"
        "body=(f'--{k}\\r\\nContent-Disposition: form-data; name=\"file\"; filename=\"c.wav\"\\r\\nContent-Type: audio/wav\\r\\n\\r\\n').encode()+b+f'\\r\\n--{k}--\\r\\n'.encode()\n"
        "r=urllib.request.Request('http://127.0.0.1:8001/v2/asr/completions',data=body,headers={'Authorization':'Bearer '+os.environ['AI_SERVICE_KEY'],'Content-Type':'multipart/form-data; boundary='+k})\n"
        "print(json.dumps(json.load(urllib.request.urlopen(r))['segments'][:3],ensure_ascii=False))")
raw = subprocess.run(['docker', 'exec', '-i', CONTAINER, 'python', '-c', code], input=real[0][0].read_bytes(), capture_output=True, check=True)
report['raw_segments_example'] = json.loads(raw.stdout.decode('utf-8'))
report['draft_text_present'] = all(s.get('draft_text') is not None for s in report['raw_segments_example'])
report['PASS'] = report['draft_text_present'] and all(report[n]['served_cer_lex'] < report[n]['gate_greedy']['cer_lex'] for n in ('realworld_v1', 'football_v3'))
(HERE / 'serving_check.json').write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding='utf-8')
print('draft_text_present', report['draft_text_present'], 'PASS', report['PASS'])
