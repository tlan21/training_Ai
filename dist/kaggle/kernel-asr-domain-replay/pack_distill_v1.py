"""AI-34 phase 3: pack ASR distillation v1 (recipe pre-registered in TASKS §AI-34, 2026-12-11). Never trains or deploys.

  ai-core/.venv/Scripts/python.exe dist/kaggle/kernel-asr-domain-replay/pack_distill_v1.py
Base = football replay v1 packet (VIVOS/FLEURS/MLS + 81 news train / 10 news val + 14 football). Changes:
  - the 28 human-typed football clips (v1 14 + AI-31 14) move to a val source `football_human` (selection only, never train);
  - + TEACHER_PSEUDO_LABEL train rows from Kaggle kernel traininghighlight/asr-pseudo-label-v1 (audio stays in that kernel's output
    `windows/`, sha256-checked per file in the training kernel), minus every channel of football test v3 and of the football val.
Initial = ACTIVE ASR 7c497d43, vocab 135 unchanged.
"""
import hashlib
import json
import shutil
import sys
import zipfile
from collections import Counter
from pathlib import Path

from pack import write

ACTIVE = '7c497d43ce9ca9fbb4d29f80e2d86e777d11f7eea6828062e581fce4aa794934'
SOURCES = Path('D:/data_training_ai/football_asr_sources')
EXPORTS = (('received_v1_r2/asr_football_review_v1_r2.json', 'review_v1', '5ab3daf2'),
           ('received_v2/asr_football_review_v2.json', 'review_v2', 'e61abe25'))
PSEUDO = Path('D:/tmp/ai34/pl_v1/pseudo_labels.jsonl')


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main():
    repo = Path(__file__).resolve().parents[3]
    sys.path[:0] = [str(repo / 'ai-core'), str(Path(__file__).parent)]
    from ai_core.scripts.prepare_asr_robust import normalize
    from ai_core.scripts.finetune_asr_robust import (data_identity, validate_recipe, RobustASRDataset, DOMAIN_SOURCE, DISTILL_RECIPE,
                                                     DISTILL_PROBABILITIES, DISTILL_SELECTION, FOOTBALL_VAL_SOURCE, PSEUDO_SOURCE)
    from ai_core.training.datasets import CharVocab
    from football_intake import validate as validate_football
    import soundfile as sf

    evidence = repo / 'coordination/claude/evidence/AI-34_2026-12-10'
    prev = Path('D:/data_training_ai/asr_football_replay_v1_20261105/kaggle_dataset')
    base = Path('D:/data_training_ai/asr_pseudo_distill_v1_20261211')
    data = base / 'kaggle_dataset'
    assert not base.exists(), 'refusing to overwrite experiment'
    assert sha(PSEUDO) == json.loads((evidence / 'pl_v1_report.json').read_text(encoding='utf-8'))['sha256']['pseudo_labels.jsonl']
    prev_recipe = json.loads((prev / 'recipe.json').read_text(encoding='utf-8'))
    assert sha(prev / 'asr_domain_manifest.json') == prev_recipe['manifest_sha256']
    payload = json.loads((prev / 'asr_domain_manifest.json').read_text(encoding='utf-8'))
    assert sha(repo / 'ai-core/checkpoints/asr_ctc/best.pt') == ACTIVE
    chars = json.loads((prev / 'robust_vocab.json').read_text(encoding='utf-8'))['chars']

    # 1) the 28 human football clips -> val source football_human
    football = [i for i in payload['items'] if i['extra']['source'] == DOMAIN_SOURCE and i['extra']['label_origin'] == 'HUMAN_VERIFIED']
    assert len(football) == 14 and all(i['split'] == 'train' for i in football)
    have = {i['extra']['audio_sha256'] for i in payload['items']}
    kicks = []
    for export, review, prefix in EXPORTS:
        assert sha(SOURCES / export).startswith(prefix)
        packet = json.loads((SOURCES / review / 'packet.json').read_text(encoding='utf-8'))
        approved, _ = validate_football(json.loads((SOURCES / export).read_text(encoding='utf-8-sig')), packet, SOURCES / review)
        kicks += [k for k in approved if k['split'] == 'train' and k['extra']['audio_sha256'] not in have]
    assert len(kicks) == 14, len(kicks)
    data.mkdir(parents=True)
    with zipfile.ZipFile(prev / 'domain_audio.zip') as old, zipfile.ZipFile(data / 'domain_audio.zip', 'x', compression=zipfile.ZIP_STORED) as new:
        for name in old.namelist():
            new.writestr(name, old.read(name))
        for k in kicks:  # same item shape as AI-31 (pack_football_v3)
            audio = Path(k['path'])
            info = sf.info(str(audio))
            assert info.samplerate == 16000 and info.channels == 1 and sha(audio) == k['extra']['audio_sha256']
            item = {key: v for key, v in k.items() if key != 'sample_id'}
            item['path'] = 'domain_audio/' + audio.name
            item['extra'] = {**k['extra'], 'video_sha256': None, 'num_samples': info.frames}
            new.write(audio, item['path'])
            payload['items'].append(item)
            football.append(item)
    for item in football:
        item['split'] = 'val'
        item['extra'].update(source=FOOTBALL_VAL_SOURCE, channel_id=item['extra']['channel'])
    football_channels = {i['extra']['channel'] for i in football}
    test_channels = {c['group'] for c in json.loads((evidence / 'football_test_v3.json').read_text(encoding='utf-8'))['clips']}
    excluded = sorted(football_channels | test_channels)

    # 2) teacher pseudo labels (train only)
    rows = [json.loads(line) for line in PSEUDO.read_text(encoding='utf-8').splitlines()]
    dropped = Counter()
    for r in rows:
        if r['channel'] in excluded:
            dropped[r['channel']] += 1
            continue
        p = r['provenance']
        assert p['label'] == 'TEACHER_PSEUDO_LABEL' and p['audio_sha256']
        payload['items'].append({'path': f"windows/{r['window_id']}.flac", 'label': 'vi', 'split': 'train', 'group': 'pseudo_' + r['video_id'],
            'extra': {'source': PSEUDO_SOURCE, 'transcript': normalize(r['text']), 'raw_transcription': r['text'],
                      'audio_sha256': p['audio_sha256'], 'num_samples': round((r['end'] - r['start']) * 16000),
                      'label_origin': 'TEACHER_PSEUDO_LABEL', 'draft_origin': 'NONE', 'teacher': p['teacher'], 'checker': p['checker'],
                      'filter': p['filter'], 'channel_id': r['channel'], 'video_id': r['video_id'], 'start_seconds': r['start'],
                      'window_id': r['window_id'], 'license': 'CC BY (YouTube licence re-checked at download, AI-34 phase2_selection.json)'}})
    assert sum(dropped.values()) == 153, dropped
    assert all(c in chars for i in payload['items'] if i['split'] == 'train' for c in i['extra']['transcript']), 'new symbol'
    payload['meta'].update(source_checkpoint_sha256=ACTIVE, previous_football_replay_manifest_sha256=prev_recipe['manifest_sha256'],
                           domain_archive_sha256=sha(data / 'domain_audio.zip'), pseudo_excluded_channels=excluded,
                           pseudo_label_kernel='traininghighlight/asr-pseudo-label-v1', pseudo_labels_sha256=sha(PSEUDO),
                           pseudo_label_teachers={'teacher': 'vinai/PhoWhisper-large (ct2 float16)',
                                                  'checker': 'openai/whisper-large-v3 (faster-whisper, VAD)'},
                           football_review_v1_r2_sha256=sha(SOURCES / EXPORTS[0][0]), football_review_v2_sha256=sha(SOURCES / EXPORTS[1][0]))
    write(data / 'asr_domain_manifest.json', payload)
    write(data / 'robust_vocab.json', {'chars': chars})
    shutil.copy2(repo / 'ai-core/checkpoints/asr_ctc/best.pt', data / 'source_asr.pt')
    shutil.copy2(prev / 'frozen_validation.json', data / 'frozen_validation.json')
    recipe = {'id': DISTILL_RECIPE, 'seed': 1337, 'steps': 4000, 'eval_every': 500, 'lr': 1e-4, 'sampling_probabilities': DISTILL_PROBABILITIES,
              'initial_checkpoint_sha256': ACTIVE, 'vocab_sha256': sha(data / 'robust_vocab.json'),
              'manifest_sha256': sha(data / 'asr_domain_manifest.json'), 'data_identity_sha256': data_identity(payload),
              'frozen_validation_sha256': prev_recipe['frozen_validation_sha256'],
              'domain_validation_identity_sha256': prev_recipe['domain_validation_identity_sha256'], 'selection': DISTILL_SELECTION}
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
    write(data / 'dataset-metadata.json', {'title': 'ASR pseudo distill private v1',
        'id': 'traininghighlight/asr-pseudo-distill-v1', 'isPrivate': True, 'licenses': [{'name': 'other'}]})
    kernel = repo / 'dist/kaggle/kernel-asr-pseudo-distill-v1'
    kernel.mkdir(exist_ok=False)
    shutil.copy2(Path(__file__).parent / 'run_asr_domain_replay.py', kernel / 'run_asr_domain_replay.py')
    write(kernel / 'kernel-metadata.json', {'id': 'traininghighlight/asr-pseudo-distill-guarded-v1',
        'title': 'ASR pseudo distill guarded v1', 'code_file': 'run_asr_domain_replay.py', 'language': 'python',
        'kernel_type': 'script', 'is_private': True, 'enable_gpu': True, 'enable_internet': False,
        'dataset_sources': ['traininghighlight/asr-pseudo-distill-v1', 'traininghighlight/asr-three-source-v1',
                            'traininghighlight/asr-robust-human', 'traininghighlight/vivos-asr'],
        'competition_sources': [], 'kernel_sources': ['traininghighlight/asr-pseudo-label-v1']})
    preflight = {'status': 'PACKED_NOT_UPLOADED_OR_TRAINED', 'recipe': recipe, 'football_val': len(football),
                 'pseudo_rows': counts[PSEUDO_SOURCE], 'pseudo_dropped_by_channel': dict(dropped),
                 'pseudo_hours': round(sum(i.extra['num_samples'] for i in training.items if i.extra['source'] == PSEUDO_SOURCE) / 16000 / 3600, 2),
                 'ctc_retained_training_by_source': dict(counts), 'excluded_total': len(training.excluded),
                 'pseudo_excluded_channels': excluded, 'training_started': False, 'checkpoint_deployed': False,
                 'limitations': ['Football val = 28 clips / 7 videos / 4 channels; 14 of them were in the active model training set (favours active).',
                                 'Football test v3 (57) is scored once outside the kernel, after selection.']}
    write(base / 'preflight.json', preflight)
    write(evidence / 'phase3_preflight.json', preflight)
    print('PACKED', json.dumps({k: preflight[k] for k in ('football_val', 'pseudo_rows', 'pseudo_hours', 'ctc_retained_training_by_source',
                                                          'excluded_total')}, ensure_ascii=False))


if __name__ == '__main__':
    main()
