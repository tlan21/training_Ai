"""AI-08 round 4: cleanup manifest for D:/data_training_ai (read-only). Groups A-E; nothing is deleted here.
A duplicates are checked byte-for-byte (sha256) against the kept copy -> exits on any mismatch.
SoccerNet PNG keyframes (group D, 770k files): file list + sizes + per-half frame-name match with the kept JPG set (no sha)."""
import hashlib
import json
import os
import sys

D = 'D:/data_training_ai'
P = f'{D}/data/processed'


def sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''):
            h.update(b)
    return h.hexdigest()


def files(path):
    if os.path.isfile(path):
        return [path]
    return sorted(os.path.join(r, f) for r, _, fs in os.walk(path) for f in fs)


TOK = ['train.bin', 'val.bin', 'bpe_vocab.json', 'meta.json']
groups = {
    'A': ('REGENERABLE', 'Byte-identical duplicate of a file that stays (Kaggle upload staging copy).',
          [(f'{D}/kaggle_fusion_v2_ds/highlight_features_v2.pt', f'{P}/highlight_features_80_v2.pt')] +
          [(f'{D}/kaggle_viwiki_tokens_ds/{t}', f'{P}/viwiki_tokens/{t}') for t in TOK]),
    'B': ('REGENERABLE', 'Kaggle upload packages of closed experiments (remote dataset exists) + raw public downloads already '
          'processed (VIVOS tar contents, FOSD/CV19 parquet/tar, Wikipedia JSON dump). Rebuild = pack_*.py / re-download.',
          [(f'{D}/asr_public_expand_v1_20261105/kaggle_dataset', 'kaggle:traininghighlight/asr-public-expand-v1'),
           (f'{D}/asr_scratch_v1_20261106/kaggle_dataset', 'kaggle:traininghighlight/asr-scratch-v1'),
           (f'{D}/asr_scratch_v2_20261109/kaggle_dataset', 'kaggle:traininghighlight/asr-scratch-v2'),
           (f'{D}/asr_football_replay_v2_20261106/kaggle_dataset', 'kaggle:traininghighlight/asr-football-replay-v2'),
           (f'{D}/asr_football_replay_v3_20261111/kaggle_dataset', 'kaggle:traininghighlight/asr-football-replay-v3'),
           (f'{D}/asr_public_v1', 'HF fosd + Common Voice 19 (packed into asr-public-expand-v1)'),
           (f'{D}/data/raw/vivos', 'VIVOS public; kaggle:traininghighlight/vivos-asr + kaggle_vivos_ds/vivos_waves.zip (kept)'),
           (f'{D}/data/raw/text', 'Wikipedia vi dump; tokens kept in data/processed/viwiki_tokens + kaggle viwiki-tokens-8192')]),
    'C': ('ARCHIVE', 'Checkpoints of rejected candidates / superseded features; every number is already in evidence/SO_LIEU; '
          'no code reads them. Not recoverable without retraining.',
          [(f'{D}/asr_scratch_v1_20261106/output', None), (f'{D}/asr_scratch_v1_20261106/output_s2', None),
           (f'{D}/asr_scratch_v2_20261109/output', None), (f'{D}/asr_public_expand_v1_20261105/output_v2', None),
           (f'{D}/asr_football_replay_v2_20261106/output', None), (f'{D}/asr_football_replay_v3_20261111/output', None),
           (f'{D}/minigpt_football_v1/output_v1', None), (f'{D}/minigpt_football_v2/output_v2', None),
           (f'{D}/kaggle_backup', None), (f'{D}/kout3', None), (f'{D}/kout4', None), (f'{D}/kemb_b2', None),
           (f'{D}/kemb_new', None), (f'{D}/_probe_mini', None), (f'{D}/kaggle_fusion_100_ds', None),
           (f'{P}/highlight_features_80.pt', None)]),
    'D': ('ARCHIVE', 'SoccerNet original PNG keyframes 398x224 (videos deleted -> not recreatable). Every frame also exists as '
          '224x224 JPEG in data/processed/frames_jpg_100 (kept; model input size; used by A3). Features already in *.pt.',
          [(f'{P}/soccernet_keyframes', f'{P}/frames_jpg_100')]),
    'E': ('ARCHIVE', 'YouTube 4-class ViT training keyframes (PNG). JPEG set on kaggle:traininghighlight/vit-4cls-jpg; '
          'ViT active trained, no code reads this folder.',
          [(f'{P}/youtube_keyframes', 'kaggle:traininghighlight/vit-4cls-jpg')]),
}
out, total = {'date': '2026-11-25', 'round': 4, 'groups': {}}, 0
for g, (cls, reason, items) in groups.items():
    rows, gsum = [], 0
    for path, kept in items:
        if not os.path.exists(path):
            raise SystemExit(f'missing {path}')
        fl = files(path)
        size = sum(os.path.getsize(f) for f in fl)
        row = {'path': path, 'bytes': size, 'files': len(fl), 'kept_copy': kept}
        if g == 'A':
            a, b = sha(path), sha(kept)
            if a != b:
                raise SystemExit(f'NOT identical: {path} vs {kept}')
            row['sha256'] = a
        elif g == 'D':
            mism = []
            for h in sorted(os.listdir(path)):
                pa = {f[:-4] for f in os.listdir(f'{path}/{h}') if f.endswith('.png')}
                pb = {f[:-4] for f in os.listdir(f'{kept}/{h}') if f.endswith('.jpg')} if os.path.isdir(f'{kept}/{h}') else set()
                if pa != pb:
                    mism.append(h)
            if mism:
                raise SystemExit(f'JPG set incomplete for {mism[:5]}')
            row['halves'] = len(os.listdir(path))
            row['note'] = 'per-half PNG names == JPG names (all halves)'
        elif len(fl) <= 20000:
            row['sha256'] = {os.path.relpath(f, path): sha(f) for f in fl}
        rows.append(row)
        gsum += size
        print(g, f'{size / 2**20:10.1f} MiB', len(fl), path, flush=True)
    out['groups'][g] = {'class': cls, 'reason': reason, 'bytes': gsum, 'items': rows}
    total += gsum
out['total_bytes'] = total
json.dump(out, open(sys.argv[1], 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print({g: round(v['bytes'] / 2**30, 2) for g, v in out['groups'].items()}, 'GiB total', round(total / 2**30, 2))
