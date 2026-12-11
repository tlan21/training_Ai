"""AI-34 phase 3 v2: pack asr-pseudo-distill-v2 (pre-registered in TASKS §AI-34, 2026-12-11). Never trains or deploys.

  ai-core/.venv/Scripts/python.exe dist/kaggle/kernel-asr-domain-replay/pack_distill_v2.py
= the v1 packet unchanged (same train rows, pseudo labels, audio, vocab, initial checkpoint) except the transcripts of the 28 football
val clips, replaced by the annotator's completed text (val_completion_received_khoatm.json, machine_text_shown=false). Rules: edited text
wins over the radio answer; 'unclear' clips are dropped; < 20 clips left -> stop.
"""
import hashlib
import json
import shutil
import sys
import zipfile
from collections import Counter
from pathlib import Path

from pack import write


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main():
    repo = Path(__file__).resolve().parents[3]
    sys.path[:0] = [str(repo / 'ai-core'), str(Path(__file__).parent)]
    from ai_core.scripts.prepare_asr_robust import normalize
    from ai_core.scripts.finetune_asr_robust import (data_identity, validate_recipe, DISTILL2_RECIPE, FOOTBALL_VAL_SOURCE)

    evidence = repo / 'coordination/claude/evidence/AI-34_2026-12-10'
    prev = Path('D:/data_training_ai/asr_pseudo_distill_v1_20261211/kaggle_dataset')
    base = Path('D:/data_training_ai/asr_pseudo_distill_v2_20261211')
    data = base / 'kaggle_dataset'
    assert not base.exists(), 'refusing to overwrite experiment'
    prev_recipe = json.loads((prev / 'recipe.json').read_text(encoding='utf-8'))
    assert sha(prev / 'asr_domain_manifest.json') == prev_recipe['manifest_sha256']
    payload = json.loads((prev / 'asr_domain_manifest.json').read_text(encoding='utf-8'))
    received = evidence / 'val_completion_received_khoatm.json'
    export = json.loads(received.read_text(encoding='utf-8'))
    assert export['schema'] == 'ai34-football-val-completion-v1' and export['machine_text_shown'] is False and export['rater'].strip()
    answers = {a['id']: a for a in export['answers']}
    chars = set(json.loads((prev / 'robust_vocab.json').read_text(encoding='utf-8'))['chars'])

    football = [i for i in payload['items'] if i['extra']['source'] == FOOTBALL_VAL_SOURCE]
    assert len(football) == 28 and set(answers) == {Path(i['path']).stem for i in football}
    changes, unknown = Counter(), Counter()
    for item in football:
        a, extra = answers[Path(item['path']).stem], item['extra']
        if a['answer'] == 'unclear':
            payload['items'].remove(item)
            changes['dropped unclear'] += 1
            continue
        text = a['text'].strip() if a['changed'] else extra['raw_transcription']
        assert text, item['path']
        extra.update(transcript_v1=extra['transcript'], raw_transcription_v1=extra['raw_transcription'],
                     raw_transcription=text, transcript=normalize(text),
                     ref_completion='edited' if a['changed'] else 'checked complete', ref_completion_rater=export['rater'])
        changes[extra['ref_completion']] += 1
        unknown.update(c for c in extra['transcript'] if c not in chars)
    kept = len([i for i in payload['items'] if i['extra']['source'] == FOOTBALL_VAL_SOURCE])
    assert kept >= 20, f'only {kept} football val clips left (registered stop rule)'

    data.mkdir(parents=True)
    for name in ('domain_audio.zip', 'robust_vocab.json', 'source_asr.pt', 'frozen_validation.json'):
        shutil.copy2(prev / name, data / name)
    payload['meta'].update(previous_distill_manifest_sha256=prev_recipe['manifest_sha256'], football_val_completion_sha256=sha(received))
    write(data / 'asr_domain_manifest.json', payload)
    recipe = {**prev_recipe, 'id': DISTILL2_RECIPE, 'manifest_sha256': sha(data / 'asr_domain_manifest.json'),
              'data_identity_sha256': data_identity(payload)}
    validate_recipe(recipe, payload, sha(data / 'robust_vocab.json'), recipe['initial_checkpoint_sha256'], 4000)
    write(data / 'recipe.json', recipe)
    files = {}
    with zipfile.ZipFile(data / 'ai_core.zip', 'x', compression=zipfile.ZIP_DEFLATED) as archive:
        for path in sorted((repo / 'ai-core/ai_core').rglob('*.py')):
            relative = path.relative_to(repo / 'ai-core').as_posix()
            files[relative] = sha(path)
            archive.write(path, relative)
    write(data / 'code_manifest.json', {'archive_sha256': sha(data / 'ai_core.zip'), 'files': files})
    write(data / 'dataset-metadata.json', {'title': 'ASR pseudo distill private v2',
        'id': 'traininghighlight/asr-pseudo-distill-v2', 'isPrivate': True, 'licenses': [{'name': 'other'}]})
    kernel = repo / 'dist/kaggle/kernel-asr-pseudo-distill-v2'
    kernel.mkdir(exist_ok=False)
    shutil.copy2(Path(__file__).parent / 'run_asr_domain_replay.py', kernel / 'run_asr_domain_replay.py')
    meta = json.loads((repo / 'dist/kaggle/kernel-asr-pseudo-distill-v1/kernel-metadata.json').read_text(encoding='utf-8'))
    meta.update(id='traininghighlight/asr-pseudo-distill-guarded-v2', title='ASR pseudo distill guarded v2',
                dataset_sources=['traininghighlight/asr-pseudo-distill-v2'] + meta['dataset_sources'][1:])
    write(kernel / 'kernel-metadata.json', meta)
    preflight = {'status': 'PACKED_NOT_UPLOADED_OR_TRAINED', 'recipe': recipe, 'football_val': kept, 'ref_changes': dict(changes),
                 'val_chars_outside_vocab': dict(unknown), 'football_val_completion_sha256': sha(received),
                 'mean_ref_chars': {'v1': sum(len(i['extra']['transcript_v1']) for i in football) / len(football),
                                    'v2': sum(len(i['extra']['transcript']) for i in football) / len(football)},
                 'training_started': False, 'checkpoint_deployed': False}
    write(base / 'preflight.json', preflight)
    write(evidence / 'phase3_v2_preflight.json', preflight)
    print('PACKED', json.dumps({k: v for k, v in preflight.items() if k != 'recipe'}, ensure_ascii=False))


if __name__ == '__main__':
    main()
