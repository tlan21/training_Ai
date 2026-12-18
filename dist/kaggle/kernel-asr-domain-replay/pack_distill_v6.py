"""AI-40: pack asr-pseudo-distill-v6 (pre-registered in TASKS §AI-40, 2026-12-18). Never trains or deploys.

  ai-core/.venv/Scripts/python.exe dist/kaggle/kernel-asr-domain-replay/pack_distill_v6.py
= the v5 packet (same rows, audio, splits, vocab 136, sampling, v3 selection rule) with (a) every TRAIN label passed through
ai_core.data.vi_numbers.verbalize (digits read as words; original kept in extra.transcript_digits), (b) initial checkpoint = active
c74f7ede, (c) recipe.reference_normalization = vi-number-verbalize-v1 (val scored on verbalize(ref) vs verbalize(hyp)). Val/test refs unchanged.
"""
import hashlib
import json
import shutil
import sys
import zipfile
from collections import Counter
from pathlib import Path

from pack import write

ACTIVE = 'c74f7edef4636f20d9d41725cdb84c5a618211eb12318a0c8d294f5f8864c98b'


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main():
    repo = Path(__file__).resolve().parents[3]
    sys.path[:0] = [str(repo / 'ai-core'), str(Path(__file__).parent)]
    from ai_core.data.vi_numbers import verbalize
    from ai_core.scripts.finetune_asr_robust import (data_identity, validate_recipe, RobustASRDataset, DISTILL6_RECIPE,
                                                     NUMBER_NORMALIZATION)
    from ai_core.training.datasets import CharVocab

    prev = Path('D:/data_training_ai/asr_pseudo_distill_v5_20261218/kaggle_dataset')
    base = Path('D:/data_training_ai/asr_pseudo_distill_v6_20261218')
    data = base / 'kaggle_dataset'
    assert not base.exists(), 'refusing to overwrite experiment'
    active = repo / 'ai-core/checkpoints/asr_ctc/best.pt'
    assert sha(active) == ACTIVE, 'active ASR changed'
    prev_recipe = json.loads((prev / 'recipe.json').read_text(encoding='utf-8'))
    assert sha(prev / 'asr_domain_manifest.json') == prev_recipe['manifest_sha256']
    payload = json.loads((prev / 'asr_domain_manifest.json').read_text(encoding='utf-8'))
    assert data_identity(payload) == prev_recipe['data_identity_sha256']
    chars = json.loads((prev / 'robust_vocab.json').read_text(encoding='utf-8'))['chars']

    changed = Counter()
    for r in payload['items']:
        text = r['extra']['transcript']
        if r['split'] == 'train' and verbalize(text) != text:
            r['extra'].update(transcript_digits=text, transcript=verbalize(text))
            changed[r['extra']['source']] += 1
            assert all(c in chars for c in r['extra']['transcript']), r['path']
    payload['meta'].update(source_checkpoint_sha256=ACTIVE, previous_distill_manifest_sha256=prev_recipe['manifest_sha256'],
                           train_label_normalization=NUMBER_NORMALIZATION)

    data.mkdir(parents=True)
    for name in ('robust_vocab.json', 'frozen_validation.json', 'domain_audio.zip'):
        shutil.copy2(prev / name, data / name)
    shutil.copy2(active, data / 'source_asr.pt')
    write(data / 'asr_domain_manifest.json', payload)
    recipe = {**prev_recipe, 'id': DISTILL6_RECIPE, 'reference_normalization': NUMBER_NORMALIZATION, 'initial_checkpoint_sha256': ACTIVE,
              'manifest_sha256': sha(data / 'asr_domain_manifest.json'), 'data_identity_sha256': data_identity(payload)}
    validate_recipe(recipe, payload, sha(data / 'robust_vocab.json'), ACTIVE, 4000)
    write(data / 'recipe.json', recipe)
    training = RobustASRDataset(str(data / 'asr_domain_manifest.json'), 'train', CharVocab(chars), augment=True)
    files = {}
    with zipfile.ZipFile(data / 'ai_core.zip', 'x', compression=zipfile.ZIP_DEFLATED) as archive:
        for path in sorted((repo / 'ai-core/ai_core').rglob('*.py')):
            relative = path.relative_to(repo / 'ai-core').as_posix()
            files[relative] = sha(path)
            archive.write(path, relative)
    write(data / 'code_manifest.json', {'archive_sha256': sha(data / 'ai_core.zip'), 'files': files})
    write(data / 'dataset-metadata.json', {'title': 'ASR pseudo distill private v6',
        'id': 'traininghighlight/asr-pseudo-distill-v6', 'isPrivate': True, 'licenses': [{'name': 'other'}]})
    kernel = repo / 'dist/kaggle/kernel-asr-pseudo-distill-v6'
    kernel.mkdir(exist_ok=False)
    shutil.copy2(Path(__file__).parent / 'run_asr_domain_replay.py', kernel / 'run_asr_domain_replay.py')
    meta = json.loads((repo / 'dist/kaggle/kernel-asr-pseudo-distill-v5/kernel-metadata.json').read_text(encoding='utf-8'))
    meta.update(id='traininghighlight/asr-pseudo-distill-guarded-v6', title='ASR pseudo distill guarded v6',
                dataset_sources=['traininghighlight/asr-pseudo-distill-v6'] + meta['dataset_sources'][1:])
    write(kernel / 'kernel-metadata.json', meta)
    preflight = {'status': 'PACKED_NOT_UPLOADED_OR_TRAINED', 'recipe': recipe, 'train_labels_verbalized_by_source': dict(changed),
                 'ctc_retained_training_by_source': dict(Counter(i.extra['source'] for i in training.items)),
                 'excluded_total': len(training.excluded), 'training_started': False, 'checkpoint_deployed': False}
    write(base / 'preflight.json', preflight)
    write(repo / 'coordination/claude/evidence/AI-40_2026-12-18/distill_v6_preflight.json', preflight)
    print('PACKED', json.dumps({k: v for k, v in preflight.items() if k != 'recipe'}, ensure_ascii=False))


if __name__ == '__main__':
    main()
