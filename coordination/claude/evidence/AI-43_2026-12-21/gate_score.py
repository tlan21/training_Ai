"""AI-43: score active v6 vs candidate v7 (greedy, both) ONCE on the registered tests (gate in TASKS §AI-43, registered a507bf0).

  PYTHONUTF8=1 ai-core/.venv/Scripts/python.exe coordination/claude/evidence/AI-43_2026-12-21/gate_score.py <candidate best.pt> → gate_report.json

Tests: realworld_v1 (47, frozen sha256 92e5b3b2…), football v3 (57), VIVOS test (760), FLEURS test (857), quiet_holdout (quiet windows of the
source-B hold-out channels, never trained; sha256 per file). Scoring text = lex(verbalize(·)) for reference and output of both models.
Gate: (1) realworld_v1 CER v7 < v6 and paired bootstrap CI95 (2000, seed 1337) upper bound of ΔCER < 0; (2) football v3 ≤ v6 + 1.0 pt;
(3) VIVOS, FLEURS ≤ v6 + 1.0 pt; (4) quiet_holdout: total characters emitted by v7 ≤ 0.5 × v6. Also reported: WER, foreign reference words
recovered (words outside the VIVOS syllable list).
"""
import hashlib, io, json, re, sys, unicodedata, zipfile
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[4]
sys.path[:0] = [str(REPO / 'dist/kaggle/kernel-asr-domain-replay'), str(REPO / 'ai-core')]
from lm_tune import acoustic, score  # noqa: E402
from ai_core.data.vi_numbers import verbalize  # noqa: E402

HERE = Path(__file__).parent
AI35, AI34, EVAL, KOUT = HERE.parent / 'AI-35_2026-12-14', HERE.parent / 'AI-34_2026-12-10', Path('D:/tmp/ai34/eval_ds'), Path('D:/tmp/ai43/kout')
P = re.compile(r'[^\w\s]')
lex = lambda s: ' '.join(P.sub(' ', unicodedata.normalize('NFC', s).upper()).replace('_', ' ').split())  # noqa: E731
lexv = lambda s: lex(verbalize(s))  # noqa: E731
sha = lambda b: hashlib.sha256(b).hexdigest()  # noqa: E731
VI = {w.upper() for w in (REPO / 'backend/internal/domain/vi_syllables.txt').read_text(encoding='utf-8').split()}

candidate = Path(sys.argv[1])
ACTIVE = REPO / 'ai-core/checkpoints/asr_ctc/best.pt'
assert sha(ACTIVE.read_bytes()).startswith('4d2c35df'), 'active is not v6'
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
quiet = []
for w in json.loads((HERE / 'quiet_holdout.json').read_text(encoding='utf-8'))['windows']:
    b = (KOUT / 'windows' / f"{w['window_id']}.flac").read_bytes()
    assert sha(b) == w['audio_sha256'], w['window_id']
    quiet.append(b)

report = {'active_sha256': sha(ACTIVE.read_bytes()), 'candidate_sha256': sha(candidate.read_bytes()), 'decoder': 'greedy (both)',
          'scoring': 'lex(verbalize(.)) on reference and output of both models', 'sizes': {**{k: len(v) for k, v in sets.items()},
                                                                                          'quiet_holdout': len(quiet)}}
per = {}
for role, ckpt in (('active', ACTIVE), ('candidate', candidate)):
    rows_of, _ = acoustic(ckpt)
    for name, its in sets.items():
        raw = [rows_of(io.BytesIO(i['audio']))[1] for i in its]
        c, w, cs = score([{'ref': lexv(i['ref'])} for i in its], [lexv(h) for h in raw])
        per[role, name] = np.array(cs)
        foreign = [(set(lexv(i['ref']).split()) - VI, set(lexv(h).split())) for i, h in zip(its, raw)]
        report.setdefault(name, {})[role] = {'cer': round(c, 4), 'wer': round(w, 4),
                                            'foreign_ref_words': sum(len(f) for f, _ in foreign),
                                            'foreign_ref_words_recovered': sum(len(f & h) for f, h in foreign)}
        if name == 'football_v3':
            report[name].setdefault('examples', [{'ref': i['ref'][:140]} for i in its[:5]])
            for e, h in zip(report[name]['examples'], raw):
                e[role] = h[:140]
        print(role, name, json.dumps(report[name][role], ensure_ascii=False), flush=True)
    out = [rows_of(io.BytesIO(b))[1] for b in quiet]
    report.setdefault('quiet_holdout', {})[role] = {'chars_emitted': sum(len(h.replace(' ', '')) for h in out),
                                                    'windows_with_output': sum(bool(h.strip()) for h in out), 'examples': [h[:80] for h in out if h.strip()][:5]}
    print(role, 'quiet_holdout', json.dumps(report['quiet_holdout'][role], ensure_ascii=False), flush=True)


def ci95(d):
    rng = np.random.default_rng(1337)
    return [round(float(x), 4) for x in np.quantile([rng.choice(d, len(d)).mean() for _ in range(2000)], [.025, .975])]


for name in sets:
    d = per['candidate', name] - per['active', name]
    report[name].update(delta_cer=round(float(d.mean()), 4), delta_cer_ci95=ci95(d))
r, q = report['realworld_v1'], report['quiet_holdout']
report['gate'] = {
    '1_realworld_better_ci': r['candidate']['cer'] < r['active']['cer'] and r['delta_cer_ci95'][1] < 0,
    '2_football_1pt': report['football_v3']['candidate']['cer'] - report['football_v3']['active']['cer'] <= .01,
    '3_vivos_fleurs_1pt': all(report[k]['candidate']['cer'] - report[k]['active']['cer'] <= .01 for k in ('vivos', 'fleurs')),
    '4_quiet_half_chars': q['candidate']['chars_emitted'] <= .5 * q['active']['chars_emitted']}
report['gate']['PASS'] = all(report['gate'].values())
(HERE / 'gate_report.json').write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding='utf-8')
print(json.dumps(report['gate']))
