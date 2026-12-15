"""AI-36: pack asr-pseudo-distill-v3 (pre-registered in TASKS §AI-36, 2026-12-14). Never trains or deploys.

  ai-core/.venv/Scripts/python.exe dist/kaggle/kernel-asr-domain-replay/pack_distill_v3.py
= the v2 packet (VIVOS/FLEURS/MLS, news 81 train / 10 val, 28 human football val, football TEACHER_PSEUDO_LABEL rows of kernel
asr-pseudo-label-v1) + everyday-audio TEACHER_PSEUDO_LABEL train rows of kernel asr-pseudo-label-v2 (audio stays in that kernel's
output `windows/`, sha256-checked per file in the training kernel). Initial = ACTIVE ASR a0e54b66, vocab 135 unchanged: rows whose text
has a symbol outside the vocab are dropped (counted). realworld_v1 test channels join the excluded channel list.
Requires the registered spot check to have passed (major + not_speech <= 6/30).
"""
import hashlib
import json
import shutil
import sys
import zipfile
from collections import Counter
from pathlib import Path

from pack import write

ACTIVE = 'a0e54b667333f9056a3d691641e1ff90f2adb22c9e141db7ee06aeb543b1cd96'
PSEUDO = Path('E:/tmp/ai36/kout_v3/pseudo_labels.jsonl')


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main():
    repo = Path(__file__).resolve().parents[3]
    sys.path[:0] = [str(repo / 'ai-core'), str(Path(__file__).parent)]
    from ai_core.scripts.prepare_asr_robust import normalize
    from ai_core.scripts.finetune_asr_robust import (data_identity, validate_recipe, RobustASRDataset, DISTILL3_RECIPE,
                                                     DISTILL3_PROBABILITIES, DISTILL3_SELECTION, EVERYDAY_PSEUDO_SOURCE)
    from ai_core.training.datasets import CharVocab

    evidence = repo / 'coordination/claude/evidence/AI-36_2026-12-14'
    prev = Path('D:/data_training_ai/asr_pseudo_distill_v2_20261211/kaggle_dataset')
    base = Path('D:/data_training_ai/asr_pseudo_distill_v3_20261215')
    data = base / 'kaggle_dataset'
    assert not base.exists(), 'refusing to overwrite experiment'
    assert sha(PSEUDO) == json.loads((evidence / 'pl_v2_report.json').read_text(encoding='utf-8'))['sha256']['pseudo_labels.jsonl']
    spot_file = evidence / 'pl_v2_spot_received_thanhlan.json'
    spot = json.loads(spot_file.read_text(encoding='utf-8'))
    selection = json.loads((evidence / 'pl_v2_spot_selection.json').read_text(encoding='utf-8'))
    assert spot['schema'] == 'ai36-pseudo-spot-v1' and spot['rater'].strip()
    assert [a['id'] for a in spot['answers']] == [w['window_id'] for w in selection['windows']]
    verdicts = Counter(a['answer'] for a in spot['answers'])
    assert verdicts['major'] + verdicts['not_speech'] <= 6, f'spot check failed: {verdicts}'
    prev_recipe = json.loads((prev / 'recipe.json').read_text(encoding='utf-8'))
    assert sha(prev / 'asr_domain_manifest.json') == prev_recipe['manifest_sha256']
    payload = json.loads((prev / 'asr_domain_manifest.json').read_text(encoding='utf-8'))
    assert sha(repo / 'ai-core/checkpoints/asr_ctc/best.pt') == ACTIVE
    chars = json.loads((prev / 'robust_vocab.json').read_text(encoding='utf-8'))['chars']
    assert len(chars) == 135

    realworld = json.loads((repo / 'coordination/claude/evidence/AI-35_2026-12-14/realworld_v1_selection.json')
                           .read_text(encoding='utf-8'))['videos']
    excluded = sorted(set(payload['meta']['pseudo_excluded_channels']) | {v['channel'] for v in realworld})
    genre = {i['id']: i['genre'] for i in json.loads((evidence / 'selection.json').read_text(encoding='utf-8'))['items']}

    rows = [json.loads(line) for line in PSEUDO.read_text(encoding='utf-8').splitlines()]
    dropped = Counter()
    for r in rows:
        p, text = r['provenance'], normalize(r['text'])
        assert p['label'] == 'TEACHER_PSEUDO_LABEL' and p['audio_sha256']
        if r['channel'] in excluded:
            dropped['excluded channel'] += 1
            continue
        if not text or any(c not in chars for c in text):
            dropped['symbol outside vocab 135' if text else 'empty after normalize'] += 1
            continue
        payload['items'].append({'path': f"windows/{r['window_id']}.flac", 'label': 'vi', 'split': 'train', 'group': 'pseudo_' + r['video_id'],
            'extra': {'source': EVERYDAY_PSEUDO_SOURCE, 'transcript': text, 'raw_transcription': r['text'],
                      'audio_sha256': p['audio_sha256'], 'num_samples': round((r['end'] - r['start']) * 16000),
                      'label_origin': 'TEACHER_PSEUDO_LABEL', 'draft_origin': 'NONE', 'teacher': p['teacher'], 'checker': p['checker'],
                      'filter': p['filter'], 'channel_id': r['channel'], 'video_id': r['video_id'], 'genre': genre[r['video_id']],
                      'start_seconds': r['start'], 'window_id': r['window_id'],
                      'license': 'CC BY (YouTube licence re-checked at download, AI-36 selection.json)'}})
    assert not dropped['excluded channel'], 'AI-36 selection already excludes these channels'

    data.mkdir(parents=True)
    for name in ('domain_audio.zip', 'robust_vocab.json', 'frozen_validation.json'):
        shutil.copy2(prev / name, data / name)
    shutil.copy2(repo / 'ai-core/checkpoints/asr_ctc/best.pt', data / 'source_asr.pt')
    payload['meta'].update(source_checkpoint_sha256=ACTIVE, previous_distill_manifest_sha256=prev_recipe['manifest_sha256'],
                           pseudo_excluded_channels=excluded,
                           pseudo_label_kernel='traininghighlight/asr-pseudo-label-v1 + traininghighlight/asr-pseudo-label-v2',
                           everyday_pseudo_labels_sha256=sha(PSEUDO), everyday_spot_check_sha256=sha(spot_file))
    write(data / 'asr_domain_manifest.json', payload)
    recipe = {**prev_recipe, 'id': DISTILL3_RECIPE, 'sampling_probabilities': DISTILL3_PROBABILITIES, 'selection': DISTILL3_SELECTION,
              'initial_checkpoint_sha256': ACTIVE, 'manifest_sha256': sha(data / 'asr_domain_manifest.json'),
              'data_identity_sha256': data_identity(payload)}
    validate_recipe(recipe, payload, sha(data / 'robust_vocab.json'), ACTIVE, 4000)
    write(data / 'recipe.json', recipe)
    training = RobustASRDataset(str(data / 'asr_domain_manifest.json'), 'train', CharVocab(chars), augment=True)
    counts = Counter(i.extra['source'] for i in training.items)
    files = {}
    with zipfile.ZipFile(data / 'ai_core.zip', 'x', compression=zipfile.ZIP_DEFLATED) as archive:
        for path in sorted((repo / 'ai-core/ai_core').rglob('*.py')):
            relative = path.relative_to(repo / 'ai-core').as_posix()
            files[relative] = sha(path)
            archive.write(path, relative)
    write(data / 'code_manifest.json', {'archive_sha256': sha(data / 'ai_core.zip'), 'files': files})
    write(data / 'dataset-metadata.json', {'title': 'ASR pseudo distill private v3',
        'id': 'traininghighlight/asr-pseudo-distill-v3', 'isPrivate': True, 'licenses': [{'name': 'other'}]})
    kernel = repo / 'dist/kaggle/kernel-asr-pseudo-distill-v3'
    kernel.mkdir(exist_ok=False)
    shutil.copy2(Path(__file__).parent / 'run_asr_domain_replay.py', kernel / 'run_asr_domain_replay.py')
    meta = json.loads((repo / 'dist/kaggle/kernel-asr-pseudo-distill-v2/kernel-metadata.json').read_text(encoding='utf-8'))
    meta.update(id='traininghighlight/asr-pseudo-distill-guarded-v3', title='ASR pseudo distill guarded v3',
                dataset_sources=['traininghighlight/asr-pseudo-distill-v3'] + meta['dataset_sources'][1:],
                kernel_sources=['traininghighlight/asr-pseudo-label-v1', 'traininghighlight/asr-pseudo-label-v2'])
    write(kernel / 'kernel-metadata.json', meta)
    hours = Counter()
    for i in training.items:
        hours[i.extra['source']] += i.extra['num_samples'] / 16000 / 3600
    preflight = {'status': 'PACKED_NOT_UPLOADED_OR_TRAINED', 'recipe': recipe, 'spot_check': dict(verdicts),
                 'everyday_rows_dropped': dict(dropped), 'ctc_retained_training_by_source': dict(counts),
                 'training_hours_by_source': {k: round(v, 2) for k, v in hours.items()}, 'excluded_total': len(training.excluded),
                 'pseudo_excluded_channels': len(excluded), 'training_started': False, 'checkpoint_deployed': False,
                 'limitations': ['Initial checkpoint a0e54b66 was itself selected on the same football/news val (v2).',
                                 'realworld_v1 (47), football test v3 (57) and VIVOS/FLEURS test are scored once outside the kernel, after selection.']}
    write(base / 'preflight.json', preflight)
    write(evidence / 'distill_v3_preflight.json', preflight)
    print('PACKED', json.dumps({k: v for k, v in preflight.items() if k not in ('recipe', 'limitations')}, ensure_ascii=False))


if __name__ == '__main__':
    main()
