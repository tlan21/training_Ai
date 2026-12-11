import io, json, sys, zipfile
from pathlib import Path
REPO = Path('E:/traning_ai')
sys.path[:0] = [str(REPO / 'dist/kaggle/kernel-asr-domain-replay'), str(REPO / 'ai-core')]
from lm_tune import acoustic, score
sys.stdout.reconfigure(encoding='utf-8')
D = Path('D:/data_training_ai/asr_pseudo_distill_v1_20261211/kaggle_dataset')
items = [i for i in json.loads((D / 'asr_domain_manifest.json').read_text(encoding='utf-8'))['items'] if i['extra']['source'] == 'football_human']
for i in items: i['ref'] = i['extra']['transcript']
zf = zipfile.ZipFile(D / 'domain_audio.zip')
out = {}
for role, ck in (('active', REPO / 'ai-core/checkpoints/asr_ctc/best.pt'), ('cand4000', Path('C:/tmp/ai34/p3/asr_domain_replay_run/asr_ctc/last.pt'))):
    rows_of, _ = acoustic(ck)
    hyps = [rows_of(io.BytesIO(zf.read(i['path'])))[1] for i in items]
    c, w, cs = score(items, hyps)
    out[role] = {'cer': c, 'wer': w, 'hyps': hyps, 'cers': cs}
    print(role, round(c, 4), round(w, 4), 'mean hyp chars', sum(map(len, hyps)) / len(hyps), flush=True)
print('mean ref chars', sum(len(i['ref']) for i in items) / len(items), 'mean sec', sum(i['extra']['num_samples'] for i in items) / 16000 / len(items))
rows = []
for k, i in enumerate(items):
    rows.append({'id': i['path'], 'channel': i['extra']['channel'], 'sec': round(i['extra']['num_samples'] / 16000, 1), 'ref': i['ref'],
                 'active': out['active']['hyps'][k], 'cand': out['cand4000']['hyps'][k],
                 'cer_active': round(out['active']['cers'][k], 3), 'cer_cand': round(out['cand4000']['cers'][k], 3)})
Path('C:/tmp/ai34/p3/diag/val_diag.json').write_text(json.dumps({'summary': {r: {'cer': out[r]['cer'], 'wer': out[r]['wer']} for r in out}, 'rows': rows}, ensure_ascii=False, indent=1), encoding='utf-8')
for r in sorted(rows, key=lambda r: r['cer_active'] - r['cer_cand'])[:28]:
    print(f"{r['cer_active']:.2f} -> {r['cer_cand']:.2f} {r['sec']}s len ref/act/cand {len(r['ref'])}/{len(r['active'])}/{len(r['cand'])} {r['channel']}")
