"""AI-34 phase 3: score active vs candidate ONCE on the registered tests (gate in TASKS §AI-34, registered 2026-12-10).

  ai-core/.venv/Scripts/python.exe coordination/claude/evidence/AI-34_2026-12-10/phase3_score.py <candidate best.pt | --self-check>
Tests: football v3 (57 clips, refs from football_test_v3.json), VIVOS test 760, FLEURS test 857 — audio from the phase-1 eval dataset
(D:/tmp/ai34/eval_ds). Same greedy decode as inference-service (lm_tune.acoustic); scorers as score_teachers.py / football_test_v3.py.
Gate: (a) football lexical CER(candidate) < active and paired bootstrap CI95 (2000, seed 1337) upper bound of ΔCER < 0;
      (b) VIVOS and FLEURS lexical CER(candidate) − active ≤ +1.0 pt.
--self-check decodes only the active model and must reproduce the phase-1 football v3 active CER (football_v3_report.json).
"""
import io, json, re, sys, unicodedata, zipfile
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[4]
sys.path[:0] = [str(REPO / 'dist/kaggle/kernel-asr-domain-replay'), str(REPO / 'ai-core')]
from lm_tune import acoustic, score  # noqa: E402

sys.stdout.reconfigure(encoding='utf-8')
HERE, EVAL = Path(__file__).parent, Path('D:/tmp/ai34/eval_ds')
ACTIVE = REPO / 'ai-core/checkpoints/asr_ctc/best.pt'
P = re.compile(r'[^\w\s]')
lex = lambda s: ' '.join(P.sub(' ', unicodedata.normalize('NFC', s).upper()).replace('_', ' ').split())  # noqa: E731

items = [json.loads(l) for l in (EVAL / 'eval_items.jsonl').read_text(encoding='utf-8').splitlines()]
v3 = {c['id']: c['ref'] for c in json.loads((HERE / 'football_test_v3.json').read_text(encoding='utf-8'))['clips']}
sets = {'football_v3': [{**i, 'ref': v3[i['id']]} for i in items if i['set'] == 'football' and i['id'] in v3],
        'vivos': [i for i in items if i['set'] == 'vivos_test'], 'fleurs': [i for i in items if i['set'] == 'fleurs_test']}
assert [len(v) for v in sets.values()] == [57, 760, 857], [len(v) for v in sets.values()]
zf = zipfile.ZipFile(EVAL / 'eval_audio.zip')
self_check = sys.argv[1] == '--self-check'
models = {'active': ACTIVE} if self_check else {'active': ACTIVE, 'candidate': Path(sys.argv[1])}
report, per = {'models': {k: str(v) for k, v in models.items()}, 'sizes': {k: len(v) for k, v in sets.items()}}, {}
for role, ckpt in models.items():
    rows_of, _ = acoustic(ckpt)
    for name, its in sets.items():
        hyps = [rows_of(io.BytesIO(zf.read(i['member'])))[1] for i in its]
        c, w, _ = score(its, hyps)
        cl, wl, csl = score([{**i, 'ref': lex(i['ref'])} for i in its], [lex(h) for h in hyps])
        per[(role, name)] = np.array(csl)
        report.setdefault(name, {})[role] = {'cer': round(c, 4), 'wer': round(w, 4), 'cer_lex': round(cl, 4), 'wer_lex': round(wl, 4)}
        print(role, name, report[name][role], flush=True)
if self_check:
    want = json.loads((HERE / 'football_v3_report.json').read_text(encoding='utf-8'))['active_asr_ctc_7c497d43']['cer_lex']
    got = report['football_v3']['active']['cer_lex']
    print('SELF-CHECK', 'PASS' if abs(got - want) < 1e-3 else 'FAIL', got, want)
    sys.exit(0 if abs(got - want) < 1e-3 else 1)
for name in sets:
    d = per[('candidate', name)] - per[('active', name)]
    rng = np.random.default_rng(1337)
    report[name]['delta_cer_lex'] = round(float(d.mean()), 4)
    report[name]['delta_cer_lex_ci95'] = [round(float(x), 4) for x in np.quantile([rng.choice(d, len(d)).mean() for _ in range(2000)], [.025, .975])]
fb = report['football_v3']
report['gate'] = {'a_football': fb['candidate']['cer_lex'] < fb['active']['cer_lex'] and fb['delta_cer_lex_ci95'][1] < 0,
                  'b_vivos': report['vivos']['candidate']['cer_lex'] - report['vivos']['active']['cer_lex'] <= .01,
                  'b_fleurs': report['fleurs']['candidate']['cer_lex'] - report['fleurs']['active']['cer_lex'] <= .01}
report['gate']['PASS'] = all(report['gate'].values())
(HERE / 'phase3_test_report.json').write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding='utf-8')
print(json.dumps(report, ensure_ascii=False, indent=1))
