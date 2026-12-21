"""AI-42: re-tune the AI-26 lexicon + bigram decoder for ASR v6 4d2c35df on DEV ONLY (rule in TASKS §AI-42 = AI-41), scored lex(verbalize(.)).

  PYTHONUTF8=1 ai-core/.venv/Scripts/python.exe coordination/claude/evidence/AI-42_2026-12-18/lm_dev.py → lm_dev_report.json

dev = 28 football val clips (refs = annotator-completed text, val_completion_received_khoatm.json) + 10 frozen news val clips (AI-02).
Rule: lowest lexical CER among settings whose lexical WER ≤ greedy; none → stop (no test). Never touches a test set.
"""
import io, json, re, sys, time, unicodedata, zipfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[4]
sys.path[:0] = [str(REPO / 'dist/kaggle/kernel-asr-domain-replay'), str(REPO / 'ai-core')]
from lm_tune import acoustic, score  # noqa: E402
from ai_core.models.ctc_lm import SyllableLM, ctc_lm_decode  # noqa: E402
from ai_core.data.vi_numbers import verbalize  # noqa: E402

HERE = Path(__file__).parent
ACTIVE = Path('D:/data_training_ai/asr_pseudo_distill_v6_20261218/candidate/best.pt')  # v6 candidate (name kept from AI-41)
assert __import__('hashlib').sha256(ACTIVE.read_bytes()).hexdigest().startswith('4d2c35df'), 'v6 candidate changed'
LM = Path('D:/data_training_ai/asr_lm_v1/lm.json')
DATA = Path('D:/data_training_ai/asr_pseudo_distill_v1_20261211/kaggle_dataset')
NEWS = Path('D:/data_training_ai/minigpt_domain_v1_20261019/asr_verbatim_v1')
GRID = [(a, b, p, o) for a in (.1, .2, .3, .5) for b in (0., .5, 1., 2., 3.) for p in (0., -1.) for o in (-5., -10.)]
P = re.compile(r'[^\w\s]')
_lex = lambda s: ' '.join(P.sub(' ', unicodedata.normalize('NFC', s).upper()).replace('_', ' ').split())  # noqa: E731 (= phase3_score)
lex = lambda s: _lex(verbalize(s))  # noqa: E731 — AI-42: digits read as words on refs and hypotheses (v6 speaks numbers)

done = {a['id']: a['text'] for a in json.loads((REPO / 'coordination/claude/evidence/AI-34_2026-12-10/val_completion_received_khoatm.json')
                                               .read_text(encoding='utf-8'))['answers'] if a['answer'] in ('complete', 'edited')}
zf = zipfile.ZipFile(DATA / 'domain_audio.zip')
items = [{'audio': io.BytesIO(zf.read(i['path'])), 'ref': lex(done[Path(i['path']).stem])}
         for i in json.loads((DATA / 'asr_domain_manifest.json').read_text(encoding='utf-8'))['items']
         if i['extra']['source'] == 'football_human' and Path(i['path']).stem in done]
items += [{'audio': str(NEWS.parent / 'audio' / f"{f['sample_id']}.wav"), 'ref': lex(f['transcript'])}
          for f in json.loads((NEWS / 'frozen_validation.json').read_text(encoding='utf-8'))]
assert len(items) == 38, len(items)

rows_of, vocab = acoustic(ACTIVE)
cache = [rows_of(i['audio']) for i in items]
lm = SyllableLM.load(str(LM))
greedy = score(items, [lex(g) for _, g in cache])[:2]
report = {'dev_size': len(items), 'greedy': greedy, 'grid': {}}
saved = HERE / 'lm_dev_report.json'
if saved.exists():  # resume after the background job was killed (2026-12-18, 30/80); decodes are deterministic
    old = json.loads(saved.read_text(encoding='utf-8'))
    if old['dev_size'] == len(items) and old['greedy'] == list(greedy):
        report['grid'] = old['grid']
print('greedy', greedy, 'resumed', len(report['grid']), flush=True)
for a, b, p, o in GRID:
    if f'{a},{b},{p},{o}' in report['grid']:
        continue
    t0 = time.time()
    hyps = [lex(ctc_lm_decode(r, vocab, lm, alpha=a, beta=b, partial=p, oov=o)[0]) for r, _ in cache]
    report['grid'][f'{a},{b},{p},{o}'] = c, w = score(items, hyps)[:2]
    print(a, b, p, o, round(c, 4), round(w, 4), f'{(time.time() - t0) / len(items):.2f}s/clip', flush=True)
    (HERE / 'lm_dev_report.json').write_text(json.dumps(report, indent=1), encoding='utf-8')
ok = {k: v for k, v in report['grid'].items() if v[1] <= greedy[1]}
report['chosen'] = min(ok, key=lambda k: ok[k][0]) if ok else None
(HERE / 'lm_dev_report.json').write_text(json.dumps(report, indent=1), encoding='utf-8')
print('CHOSEN', report['chosen'], ok.get(report['chosen']), 'greedy', greedy)
