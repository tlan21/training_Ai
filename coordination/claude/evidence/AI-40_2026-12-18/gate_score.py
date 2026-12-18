"""AI-40: score active vs candidate v6 (greedy, both) ONCE on the registered tests (gate in TASKS §AI-40, registered 2026-12-18).

  PYTHONUTF8=1 ai-core/.venv/Scripts/python.exe coordination/claude/evidence/AI-40_2026-12-18/gate_score.py <candidate best.pt> → gate_report.json

Tests = AI-39: realworld_v1 (47, frozen sha256 92e5b3b2…), football v3 (57), VIVOS test (760), FLEURS test (857).
Scoring text = lex(verbalize(·)) for the reference and the output of BOTH models (vi_numbers: digits read as words); plain lex also reported.
Gate: (1) clips whose reference contains a digit, pooled over the 4 tests: CER candidate < active and paired bootstrap CI95 (2000, seed 1337)
upper bound of ΔCER < 0; (2) realworld_v1 CER candidate − active ≤ +0.5 pt; (3) football v3 ≤ +1.0 pt, VIVOS and FLEURS ≤ +1.0 pt.
"""
import hashlib, io, json, re, sys, unicodedata, zipfile
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[4]
sys.path[:0] = [str(REPO / 'dist/kaggle/kernel-asr-domain-replay'), str(REPO / 'ai-core')]
from lm_tune import acoustic, score  # noqa: E402
from ai_core.data.vi_numbers import verbalize  # noqa: E402

HERE = Path(__file__).parent
AI35, AI34, EVAL = HERE.parent / 'AI-35_2026-12-14', HERE.parent / 'AI-34_2026-12-10', Path('D:/tmp/ai34/eval_ds')
P = re.compile(r'[^\w\s]')
lex = lambda s: ' '.join(P.sub(' ', unicodedata.normalize('NFC', s).upper()).replace('_', ' ').split())  # noqa: E731
lexv = lambda s: lex(verbalize(s))  # noqa: E731
sha = lambda b: hashlib.sha256(b).hexdigest()  # noqa: E731
MIXED = re.compile(r'(?=\S*\d)(?=\S*[^\W\d_])\S+')  # one token holding letters and digits ("T8M")

candidate = Path(sys.argv[1])
ACTIVE = REPO / 'ai-core/checkpoints/asr_ctc/best.pt'
assert sha(ACTIVE.read_bytes()).startswith('c74f7ede')
test = AI35 / 'realworld_v1_test.json'
assert sha(test.read_bytes()).startswith('92e5b3b2'), 'realworld_v1 changed after freezing'
real = []
for c in json.loads(test.read_text(encoding='utf-8'))['clips']:
    b = (Path('E:/tmp/ai35/clips') / f"{c['id']}.wav").read_bytes()
    assert sha(b) == c['wav_sha256'], c['id']
    real.append({'audio': b, 'ref': c['ref']})
items = [json.loads(l) for l in (EVAL / 'eval_items.jsonl').read_text(encoding='utf-8').splitlines()]
v3 = {c['id']: c['ref'] for c in json.loads((AI34 / 'football_test_v3.json').read_text(encoding='utf-8'))['clips']}
zf = zipfile.ZipFile(EVAL / 'eval_audio.zip')
load = lambda its: [{'audio': zf.read(i['member']), 'ref': i['ref']} for i in its]  # noqa: E731
sets = {'realworld_v1': real,
        'football_v3': load([{**i, 'ref': v3[i['id']]} for i in items if i['set'] == 'football' and i['id'] in v3]),
        'vivos': load([i for i in items if i['set'] == 'vivos_test']), 'fleurs': load([i for i in items if i['set'] == 'fleurs_test'])}
assert [len(v) for v in sets.values()] == [47, 57, 760, 857], [len(v) for v in sets.values()]
has_digit = {name: np.array([any(ch.isdigit() for ch in i['ref']) for i in its]) for name, its in sets.items()}

report = {'active_sha256': sha(ACTIVE.read_bytes()), 'candidate_sha256': sha(candidate.read_bytes()), 'decoder': 'greedy (both)',
          'scoring': 'lex(verbalize(.)) on reference and output of both models', 'sizes': {k: len(v) for k, v in sets.items()},
          'number_clips': {k: int(v.sum()) for k, v in has_digit.items()}}
per = {}
for role, ckpt in (('active', ACTIVE), ('candidate', candidate)):
    rows_of, _ = acoustic(ckpt)
    for name, its in sets.items():
        raw = [rows_of(io.BytesIO(i['audio']))[1] for i in its]
        c, w, cs = score([{'ref': lexv(i['ref'])} for i in its], [lexv(h) for h in raw])
        c0, w0, _ = score([{'ref': lex(i['ref'])} for i in its], [lex(h) for h in raw])
        per[role, name] = np.array(cs)
        report.setdefault(name, {})[role] = {'cer': round(c, 4), 'wer': round(w, 4), 'cer_lex_plain': round(c0, 4), 'wer_lex_plain': round(w0, 4),
                                            'mixed_letter_digit_tokens': sum(len(MIXED.findall(lex(h))) for h in raw),
                                            'digit_chars_emitted': sum(ch.isdigit() for h in raw for ch in h)}
        examples = [k for k in range(len(its)) if has_digit[name][k]][:5]
        report[name].setdefault('number_examples', [{'ref': its[k]['ref'][:160]} for k in examples])
        for e, k in zip(report[name]['number_examples'], examples):
            e[role] = raw[k][:160]
        print(role, name, json.dumps(report[name][role], ensure_ascii=False), flush=True)


def ci95(d):
    rng = np.random.default_rng(1337)
    return [round(float(x), 4) for x in np.quantile([rng.choice(d, len(d)).mean() for _ in range(2000)], [.025, .975])]


for name in sets:
    d = per['candidate', name] - per['active', name]
    report[name].update(delta_cer=round(float(d.mean()), 4), delta_cer_ci95=ci95(d))
num = {role: np.concatenate([per[role, n][has_digit[n]] for n in sets]) for role in ('active', 'candidate')}
d = num['candidate'] - num['active']
report['number_clips_pooled'] = {'n': int(len(d)), 'active_cer': round(float(num['active'].mean()), 4),
                                 'candidate_cer': round(float(num['candidate'].mean()), 4), 'delta_cer': round(float(d.mean()), 4), 'delta_cer_ci95': ci95(d)}
n, r = report['number_clips_pooled'], report['realworld_v1']
report['gate'] = {
    '1_number_clips': n['candidate_cer'] < n['active_cer'] and n['delta_cer_ci95'][1] < 0,
    '2_realworld_noninferior_0.5pt': r['candidate']['cer'] - r['active']['cer'] <= .005,
    '3_football_vivos_fleurs_1pt': all(report[k]['candidate']['cer'] - report[k]['active']['cer'] <= .01 for k in ('football_v3', 'vivos', 'fleurs'))}
report['gate']['PASS'] = all(report['gate'].values())
(HERE / 'gate_report.json').write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding='utf-8')
print(json.dumps(report['number_clips_pooled']), json.dumps(report['gate']))
