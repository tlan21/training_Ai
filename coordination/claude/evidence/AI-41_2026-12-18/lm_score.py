"""AI-41: score greedy vs beam+LM (dev-chosen setting, lm_dev_report.json) ONCE on the registered tests (gate in TASKS §AI-41).

  PYTHONUTF8=1 ai-core/.venv/Scripts/python.exe coordination/claude/evidence/AI-41_2026-12-18/lm_score.py → lm_test_report.json

Tests: realworld_v1 (47, frozen realworld_v1_test.json sha256 92e5b3b2…, WAV clips E:/tmp/ai35/clips checked by sha256),
football v3 (57), VIVOS test (760), FLEURS test (857) — same items, refs and lexical scorer as AI-34 phase3_score.py.
Same checkpoint (active c74f7ede) for both decoders; greedy = what production serves today.
"""
import hashlib, io, json, re, sys, time, unicodedata, zipfile
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[4]
sys.path[:0] = [str(REPO / 'dist/kaggle/kernel-asr-domain-replay'), str(REPO / 'ai-core')]
from lm_tune import acoustic, score  # noqa: E402
from ai_core.models.ctc_lm import SyllableLM, ctc_lm_decode  # noqa: E402

HERE, AI34, EVAL = Path(__file__).parent, REPO / 'coordination/claude/evidence/AI-34_2026-12-10', Path('D:/tmp/ai34/eval_ds')
P = re.compile(r'[^\w\s]')
lex = lambda s: ' '.join(P.sub(' ', unicodedata.normalize('NFC', s).upper()).replace('_', ' ').split())  # noqa: E731
sha = lambda b: hashlib.sha256(b).hexdigest()  # noqa: E731

test = HERE.parent / 'AI-35_2026-12-14' / 'realworld_v1_test.json'
assert sha(test.read_bytes()).startswith('92e5b3b2'), 'realworld_v1 changed after freezing'
real = []
for c in json.loads(test.read_text(encoding='utf-8'))['clips']:
    b = (Path('E:/tmp/ai35/clips') / f"{c['id']}.wav").read_bytes()
    assert sha(b) == c['wav_sha256'], c['id']
    real.append({'audio': b, 'ref': c['ref'], 'genre': c['genre']})
items = [json.loads(l) for l in (EVAL / 'eval_items.jsonl').read_text(encoding='utf-8').splitlines()]
v3 = {c['id']: c['ref'] for c in json.loads((AI34 / 'football_test_v3.json').read_text(encoding='utf-8'))['clips']}
zf = zipfile.ZipFile(EVAL / 'eval_audio.zip')
load = lambda its: [{'audio': zf.read(i['member']), 'ref': i['ref']} for i in its]  # noqa: E731
sets = {'realworld_v1': real,
        'football_v3': load([{**i, 'ref': v3[i['id']]} for i in items if i['set'] == 'football' and i['id'] in v3]),
        'vivos': load([i for i in items if i['set'] == 'vivos_test']), 'fleurs': load([i for i in items if i['set'] == 'fleurs_test'])}
assert [len(v) for v in sets.values()] == [47, 57, 760, 857], [len(v) for v in sets.values()]

dev = json.loads((HERE / 'lm_dev_report.json').read_text(encoding='utf-8'))
a, b, p, o = map(float, dev['chosen'].split(','))
lm_path = Path('D:/data_training_ai/asr_lm_v1/lm.json')
assert sha(lm_path.read_bytes()).startswith('f521a3cd')
lm = SyllableLM.load(str(lm_path))
ACTIVE = REPO / 'ai-core/checkpoints/asr_ctc/best.pt'
assert sha(ACTIVE.read_bytes()).startswith('c74f7ede'), 'active ASR changed'
rows_of, vocab = acoustic(ACTIVE)
speed = []
report = {'setting': {'alpha': a, 'beta': b, 'partial': p, 'oov': o, 'beam': 16}, 'sizes': {k: len(v) for k, v in sets.items()}}
for name, its in sets.items():
    ref_items = [{'ref': lex(i['ref'])} for i in its]
    greedy, beam, secs = [], [], []
    for i in its:
        rows, g = rows_of(io.BytesIO(i['audio']))
        t0 = time.time()
        beam.append(lex(ctc_lm_decode(rows, vocab, lm, alpha=a, beta=b, partial=p, oov=o)[0]))
        secs.append(time.time() - t0)
        if name in ('realworld_v1', 'football_v3'):
            speed.append(secs[-1])
        greedy.append(lex(g))
    gc, gw, gcs = score(ref_items, greedy)
    bc, bw, bcs = score(ref_items, beam)
    d = np.array(bcs) - np.array(gcs)
    rng = np.random.default_rng(1337)
    ci = np.quantile([rng.choice(d, len(d)).mean() for _ in range(2000)], [.025, .975])
    report[name] = {'greedy': {'cer_lex': round(gc, 4), 'wer_lex': round(gw, 4)}, 'beam_lm': {'cer_lex': round(bc, 4), 'wer_lex': round(bw, 4)},
                    'delta_cer_lex': round(float(d.mean()), 4), 'delta_cer_lex_ci95': [round(float(x), 4) for x in ci],
                    'decode_s_mean': round(float(np.mean(secs)), 3), 'decode_s_max': round(float(np.max(secs)), 3),
                    'examples': [{'ref': r['ref'][:160], 'greedy': g[:160], 'beam_lm': h[:160]} for r, g, h in list(zip(ref_items, greedy, beam))[:6]]}
    if name == 'realworld_v1':
        report[name]['per_genre_greedy_cer'] = {gn: round(float(np.mean([c for c, i in zip(gcs, its) if i['genre'] == gn])), 4)
                                                for gn in sorted({i['genre'] for i in its})}
    print(name, json.dumps({k: v for k, v in report[name].items() if k != 'examples'}, ensure_ascii=False), flush=True)
r, fb = report['realworld_v1'], report['football_v3']
report['gate'] = {
    '1_realworld': r['beam_lm']['cer_lex'] < r['greedy']['cer_lex'] and r['delta_cer_lex_ci95'][1] < 0 and r['beam_lm']['wer_lex'] <= r['greedy']['wer_lex'],
    '2_football': fb['beam_lm']['cer_lex'] - fb['greedy']['cer_lex'] <= .01 and fb['beam_lm']['wer_lex'] - fb['greedy']['wer_lex'] <= .01,
    '3_vivos_fleurs': all(report[k]['beam_lm']['cer_lex'] - report[k]['greedy']['cer_lex'] <= .01 for k in ('vivos', 'fleurs')),
    '4_speed_20s_clip_mean2_max5': float(np.mean(speed)) <= 2.0 and float(np.max(speed)) <= 5.0}  # AI-41: relaxed (user 2026-12-18)
report['speed_realworld_football'] = {'n': len(speed), 'mean_s': round(float(np.mean(speed)), 3), 'max_s': round(float(np.max(speed)), 3)}
report['gate']['PASS'] = all(report['gate'].values())
(HERE / 'lm_test_report.json').write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding='utf-8')
print(json.dumps(report['gate']))
