"""AI-42: compare the SERVED ASR path for A = v5 c74f7ede + running lm_decoder.json vs B = v6 4d2c35df + AI-42 dev setting, ONCE
(gate in TASKS §AI-42, registered 2026-12-18). Served path = inference-service/app/worker.asr itself (greedy segments, beam + LM per
segment), local CPU. Scoring lex(verbalize(.)) for both. Writes served_compare.json (+ B's per-clip football texts for the parity check).

  PYTHONUTF8=1 ai-core/.venv/Scripts/python.exe coordination/claude/evidence/AI-42_2026-12-18/served_compare.py
"""
import hashlib, io, json, re, sys, time, unicodedata, zipfile
from pathlib import Path

import numpy as np
import soundfile as sf

REPO = Path(__file__).resolve().parents[4]
sys.path[:0] = [str(REPO / 'inference-service'), str(REPO / 'dist/kaggle/kernel-asr-domain-replay'), str(REPO / 'ai-core')]
from app import worker  # noqa: E402
from app.registry import registry  # noqa: E402
from lm_tune import score  # noqa: E402
from ai_core.data.vi_numbers import verbalize  # noqa: E402
from ai_core.models.ctc_lm import SyllableLM  # noqa: E402

HERE, AI35, AI34, EVAL = Path(__file__).parent, REPO / 'coordination/claude/evidence/AI-35_2026-12-14', \
    REPO / 'coordination/claude/evidence/AI-34_2026-12-10', Path('D:/tmp/ai34/eval_ds')
P = re.compile(r'[^\w\s]')
lex = lambda s: ' '.join(P.sub(' ', unicodedata.normalize('NFC', verbalize(s)).upper()).replace('_', ' ').split())  # noqa: E731
sha = lambda b: hashlib.sha256(b).hexdigest()  # noqa: E731
MIXED = re.compile(r'(?=\S*\d)(?=\S*[^\W\d_])\S+')

running = json.loads((REPO / 'ai-core/checkpoints/asr_ctc/lm_decoder.json').read_text(encoding='utf-8'))
assert running['lm_sha256'] == sha((REPO / 'ai-core/checkpoints/asr_ctc/lm.json').read_bytes())
dev = json.loads((HERE / 'lm_dev_report.json').read_text(encoding='utf-8'))
assert dev['chosen'], 'dev rule found no setting → stop (TASKS §AI-42)'
a, b, p, o = map(float, dev['chosen'].split(','))
models = {'A': (REPO / 'ai-core/checkpoints/asr_ctc/best.pt', 'c74f7ede', {k: running[k] for k in ('alpha', 'beta', 'partial', 'oov', 'beam')}),
          'B': (Path('D:/data_training_ai/asr_pseudo_distill_v6_20261218/candidate/best.pt'), '4d2c35df',
                {'alpha': a, 'beta': b, 'partial': p, 'oov': o, 'beam': 16})}

test = AI35 / 'realworld_v1_test.json'
assert sha(test.read_bytes()).startswith('92e5b3b2')
real = []
for c in json.loads(test.read_text(encoding='utf-8'))['clips']:
    data = (Path('E:/tmp/ai35/clips') / f"{c['id']}.wav").read_bytes()
    assert sha(data) == c['wav_sha256'], c['id']
    real.append({'id': c['id'], 'audio': data, 'ref': c['ref']})
items = {i['id']: i for i in map(json.loads, (EVAL / 'eval_items.jsonl').read_text(encoding='utf-8').splitlines()) if i['set'] == 'football'}
with zipfile.ZipFile(EVAL / 'eval_audio.zip') as zf:
    football = [{'id': c['id'], 'audio': zf.read(items[c['id']]['member']), 'ref': c['ref']}
                for c in json.loads((AI34 / 'football_test_v3.json').read_text(encoding='utf-8'))['clips']]
sets = {'realworld_v1': real, 'football_v3': football}

lm = SyllableLM.load(str(REPO / 'ai-core/checkpoints/asr_ctc/lm.json'))
registry.device = 'cpu'
report, per, texts = {k: {'checkpoint_sha256_prefix': v[1], 'setting': v[2]} for k, v in models.items()}, {}, {}
for role, (path, prefix, setting) in models.items():
    assert sha(path.read_bytes()).startswith(prefix), role
    ckpt, model = registry._build(str(path))
    registry.models, registry.asr_vocab = {'asr_ctc': model}, ckpt.get('char_vocab') or ckpt['metadata']['char_vocab']
    registry.asr_lm, registry.asr_lm_settings = lm, setting
    for name, clips in sets.items():
        hyps, secs = [], []
        for c in clips:
            signal, sr = sf.read(io.BytesIO(c['audio']), dtype='float32')
            assert sr == 16000 and signal.ndim == 1
            t0 = time.time()
            hyps.append(worker.asr(signal.tobytes())[0])
            secs.append(time.time() - t0)
        cer, wer, cs = score([{'ref': lex(c['ref'])} for c in clips], [lex(h) for h in hyps])
        per[role, name] = np.array(cs)
        texts[role, name] = hyps
        report.setdefault(name, {})[role] = {'cer': round(cer, 4), 'wer': round(wer, 4), 'mixed_letter_digit_tokens': sum(len(MIXED.findall(h)) for h in hyps),
                                             'secs_mean': round(float(np.mean(secs)), 3), 'secs_max': round(float(np.max(secs)), 3)}
        print(role, name, json.dumps(report[name][role]), flush=True)
for name in sets:
    d = per['B', name] - per['A', name]
    rng = np.random.default_rng(1337)
    report[name]['delta_cer'] = round(float(d.mean()), 4)
    report[name]['delta_cer_ci95'] = [round(float(x), 4) for x in np.quantile([rng.choice(d, len(d)).mean() for _ in range(2000)], [.025, .975])]
    report[name]['examples'] = [{'ref': c['ref'][:140], 'A': x[:140], 'B': y[:140]} for c, x, y in list(zip(sets[name], texts['A', name], texts['B', name]))[:5]]
b_secs = [report[n]['B'] for n in sets]
mean_b = sum(r['secs_mean'] * len(sets[n]) for r, n in zip(b_secs, sets)) / sum(len(v) for v in sets.values())
report['gate'] = {'a_realworld_noninferior_0.5pt': report['realworld_v1']['B']['cer'] - report['realworld_v1']['A']['cer'] <= .005,
                  'b_football_noninferior_1pt': report['football_v3']['B']['cer'] - report['football_v3']['A']['cer'] <= .01,
                  'c_speed_mean2_max5': mean_b <= 2.0 and max(r['secs_max'] for r in b_secs) <= 5.0}
report['gate']['PASS'] = all(report['gate'].values())
report['B_speed_mean_s'] = round(mean_b, 3)
(HERE / 'served_compare.json').write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding='utf-8')
(HERE / 'served_B_football_texts.json').write_text(json.dumps(dict(zip([c['id'] for c in football], texts['B', 'football_v3'])),
                                                              ensure_ascii=False, indent=1), encoding='utf-8')
print(json.dumps(report['gate']))
