"""AI-39: score active vs candidate (greedy, both) ONCE on the registered tests (gate in TASKS §AI-39 = AI-36 gate, registered 2026-12-18).

  PYTHONUTF8=1 ai-core/.venv/Scripts/python.exe coordination/claude/evidence/AI-39_2026-12-18/gate_score.py <candidate best.pt> → gate_report.json

Tests and lexical scorer = AI-35 lm_score.py: realworld_v1 (47, frozen sha256 92e5b3b2…), football v3 (57), VIVOS test (760), FLEURS test (857).
Gate: (1) realworld_v1 CER_lex candidate < active and paired bootstrap CI95 (2000, seed 1337) upper bound of ΔCER < 0;
      (2) football v3 CER_lex candidate − active ≤ +1.0 pt; (3) VIVOS and FLEURS CER_lex candidate − active ≤ +1.0 pt.
"""
import hashlib, json, re, sys, unicodedata, zipfile, io
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[4]
sys.path[:0] = [str(REPO / 'dist/kaggle/kernel-asr-domain-replay'), str(REPO / 'ai-core')]
from lm_tune import acoustic, score  # noqa: E402

HERE = Path(__file__).parent
AI35, AI34, EVAL = HERE.parent / 'AI-35_2026-12-14', HERE.parent / 'AI-34_2026-12-10', Path('D:/tmp/ai34/eval_ds')
P = re.compile(r'[^\w\s]')
lex = lambda s: ' '.join(P.sub(' ', unicodedata.normalize('NFC', s).upper()).replace('_', ' ').split())  # noqa: E731
sha = lambda b: hashlib.sha256(b).hexdigest()  # noqa: E731

candidate = Path(sys.argv[1])
ACTIVE = REPO / 'ai-core/checkpoints/asr_ctc/best.pt'
assert sha(ACTIVE.read_bytes()).startswith('a0e54b66')
test = AI35 / 'realworld_v1_test.json'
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

report = {'active_sha256': sha(ACTIVE.read_bytes()), 'candidate_sha256': sha(candidate.read_bytes()), 'decoder': 'greedy (both)',
          'sizes': {k: len(v) for k, v in sets.items()}}
per = {}
for role, ckpt in (('active', ACTIVE), ('candidate', candidate)):
    rows_of, _ = acoustic(ckpt)
    for name, its in sets.items():
        ref_items = [{'ref': lex(i['ref'])} for i in its]
        hyps = [lex(rows_of(io.BytesIO(i['audio']))[1]) for i in its]
        c, w, cs = score(ref_items, hyps)
        per[role, name] = np.array(cs)
        report.setdefault(name, {})[role] = {'cer_lex': round(c, 4), 'wer_lex': round(w, 4)}
        report[name].setdefault('examples', [{'ref': r['ref'][:160]} for r in ref_items[:6]])
        for e, h in zip(report[name]['examples'], hyps):
            e[role] = h[:160]
        if name == 'realworld_v1':
            report[name][role]['per_genre_cer'] = {g: round(float(np.mean([x for x, i in zip(cs, its) if i['genre'] == g])), 4)
                                                  for g in sorted({i['genre'] for i in its})}
        print(role, name, json.dumps(report[name][role], ensure_ascii=False), flush=True)
for name in sets:
    d = per['candidate', name] - per['active', name]
    rng = np.random.default_rng(1337)
    ci = np.quantile([rng.choice(d, len(d)).mean() for _ in range(2000)], [.025, .975])
    report[name].update(delta_cer=round(float(d.mean()), 4), delta_cer_ci95=[round(float(x), 4) for x in ci])
r = report['realworld_v1']
report['gate'] = {
    '1_realworld': r['candidate']['cer_lex'] < r['active']['cer_lex'] and r['delta_cer_ci95'][1] < 0,
    '2_football': report['football_v3']['candidate']['cer_lex'] - report['football_v3']['active']['cer_lex'] <= .01,
    '3_vivos_fleurs': all(report[k]['candidate']['cer_lex'] - report[k]['active']['cer_lex'] <= .01 for k in ('vivos', 'fleurs'))}
report['gate']['PASS'] = all(report['gate'].values())
(HERE / 'gate_report.json').write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding='utf-8')
print(json.dumps(report['gate']))
