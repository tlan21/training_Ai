"""AI-37: pack asr-pseudo-distill-v4 (pre-registered in TASKS §AI-37, 2026-12-17). Never trains or deploys.

  ai-core/.venv/Scripts/python.exe dist/kaggle/kernel-asr-domain-replay/pack_distill_v4.py
= the v3 packet unchanged (same manifest, labels, splits, audio, vocab, initial checkpoint a0e54b66); only the recipe changes
(sampling: football pseudo labels .35; selection: football val CER must also improve) + the current ai_core code.
"""
import hashlib
import json
import shutil
import sys
import zipfile
from pathlib import Path

from pack import write


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main():
    repo = Path(__file__).resolve().parents[3]
    sys.path[:0] = [str(repo / 'ai-core'), str(Path(__file__).parent)]
    from ai_core.scripts.finetune_asr_robust import (data_identity, validate_recipe, DISTILL4_RECIPE, DISTILL4_PROBABILITIES,
                                                     DISTILL4_SELECTION)

    prev = Path('D:/data_training_ai/asr_pseudo_distill_v3_20261215/kaggle_dataset')
    base = Path('D:/data_training_ai/asr_pseudo_distill_v4_20261217')
    data = base / 'kaggle_dataset'
    assert not base.exists(), 'refusing to overwrite experiment'
    prev_recipe = json.loads((prev / 'recipe.json').read_text(encoding='utf-8'))
    assert sha(prev / 'asr_domain_manifest.json') == prev_recipe['manifest_sha256']
    payload = json.loads((prev / 'asr_domain_manifest.json').read_text(encoding='utf-8'))
    assert data_identity(payload) == prev_recipe['data_identity_sha256']

    data.mkdir(parents=True)
    for name in ('asr_domain_manifest.json', 'domain_audio.zip', 'robust_vocab.json', 'frozen_validation.json', 'source_asr.pt'):
        shutil.copy2(prev / name, data / name)
    recipe = {**prev_recipe, 'id': DISTILL4_RECIPE, 'sampling_probabilities': DISTILL4_PROBABILITIES, 'selection': DISTILL4_SELECTION}
    validate_recipe(recipe, payload, sha(data / 'robust_vocab.json'), sha(data / 'source_asr.pt'), 4000)
    write(data / 'recipe.json', recipe)
    files = {}
    with zipfile.ZipFile(data / 'ai_core.zip', 'x', compression=zipfile.ZIP_DEFLATED) as archive:
        for path in sorted((repo / 'ai-core/ai_core').rglob('*.py')):
            relative = path.relative_to(repo / 'ai-core').as_posix()
            files[relative] = sha(path)
            archive.write(path, relative)
    write(data / 'code_manifest.json', {'archive_sha256': sha(data / 'ai_core.zip'), 'files': files})
    write(data / 'dataset-metadata.json', {'title': 'ASR pseudo distill private v4',
        'id': 'traininghighlight/asr-pseudo-distill-v4', 'isPrivate': True, 'licenses': [{'name': 'other'}]})
    kernel = repo / 'dist/kaggle/kernel-asr-pseudo-distill-v4'
    kernel.mkdir(exist_ok=False)
    shutil.copy2(Path(__file__).parent / 'run_asr_domain_replay.py', kernel / 'run_asr_domain_replay.py')
    meta = json.loads((repo / 'dist/kaggle/kernel-asr-pseudo-distill-v3/kernel-metadata.json').read_text(encoding='utf-8'))
    meta.update(id='traininghighlight/asr-pseudo-distill-guarded-v4', title='ASR pseudo distill guarded v4',
                dataset_sources=['traininghighlight/asr-pseudo-distill-v4'] + meta['dataset_sources'][1:])
    write(kernel / 'kernel-metadata.json', meta)
    preflight = {'status': 'PACKED_NOT_UPLOADED_OR_TRAINED', 'recipe': recipe, 'same_data_as_v3': True,
                 'training_started': False, 'checkpoint_deployed': False}
    write(base / 'preflight.json', preflight)
    print('PACKED', json.dumps({k: recipe[k] for k in ('id', 'sampling_probabilities', 'selection', 'initial_checkpoint_sha256')}))


if __name__ == '__main__':
    main()
