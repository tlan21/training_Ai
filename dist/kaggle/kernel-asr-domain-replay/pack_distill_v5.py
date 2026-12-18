"""AI-39: pack asr-pseudo-distill-v5 (pre-registered in TASKS §AI-39, 2026-12-18). Never trains or deploys.

  ai-core/.venv/Scripts/python.exe dist/kaggle/kernel-asr-domain-replay/pack_distill_v5.py
= the v3 packet (same rows, labels, splits, vocab 135, initial a0e54b66) + train source `football_corrected`: the 99 "done" clips of the
AI-38 export football_v4_received_thanhlan.json (drafted by an unnamed AI tool, corrected by a person — user 2026-12-18), so
label_origin/draft_origin = human_reviewed_external_asr / EXTERNAL_ASR_DRAFT_UNVERIFIED (as AI-02 news). WAVs join domain_audio.zip under
domain_audio/fbv4/ (sha256 per file). Rows with a symbol outside the vocab are dropped (counted).
"""
import hashlib
import json
import shutil
import sys
import wave
import zipfile
from collections import Counter
from pathlib import Path

from pack import write

ACTIVE = 'a0e54b667333f9056a3d691641e1ff90f2adb22c9e141db7ee06aeb543b1cd96'
EXPORT_SHA = 'd7672c925a9ea63e41226bf2e818dcd1b1f7c147825f690c54c55d8ed09c8c09'
CLIPS = Path('E:/tmp/ai38/clips')


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main():
    repo = Path(__file__).resolve().parents[3]
    sys.path[:0] = [str(repo / 'ai-core'), str(Path(__file__).parent)]
    from ai_core.scripts.prepare_asr_robust import normalize
    from ai_core.scripts.finetune_asr_robust import (data_identity, validate_recipe, RobustASRDataset, DISTILL3_SELECTION,
                                                     DISTILL5_RECIPE, DISTILL5_PROBABILITIES, FOOTBALL_CORRECTED_SOURCE)
    from ai_core.training.datasets import CharVocab

    evidence = repo / 'coordination/claude/evidence/AI-38_2026-12-17'
    prev = Path('D:/data_training_ai/asr_pseudo_distill_v3_20261215/kaggle_dataset')
    base = Path('D:/data_training_ai/asr_pseudo_distill_v5_20261218')
    data = base / 'kaggle_dataset'
    assert not base.exists(), 'refusing to overwrite experiment'
    export_file = evidence / 'football_v4_received_thanhlan.json'
    assert sha(export_file) == EXPORT_SHA
    export = json.loads(export_file.read_text(encoding='utf-8'))
    selection = json.loads((evidence / 'football_v4_selection.json').read_text(encoding='utf-8'))['clips']
    assert export['schema'] == 'ai38-football-v4-transcripts' and export['rater'].strip()
    assert [a['id'] for a in export['answers']] == [c['id'] for c in selection]
    prev_recipe = json.loads((prev / 'recipe.json').read_text(encoding='utf-8'))
    assert sha(prev / 'asr_domain_manifest.json') == prev_recipe['manifest_sha256']
    payload = json.loads((prev / 'asr_domain_manifest.json').read_text(encoding='utf-8'))
    assert data_identity(payload) == prev_recipe['data_identity_sha256']
    assert sha(prev / 'source_asr.pt') == ACTIVE
    chars = json.loads((prev / 'robust_vocab.json').read_text(encoding='utf-8'))['chars']
    assert len(chars) == 135
    excluded = set(payload['meta']['pseudo_excluded_channels'])

    clip_of = {c['id']: c for c in selection}
    rows, dropped = [], Counter()
    for a in export['answers']:
        if a['answer'] != 'done' or not a['text'].strip():
            dropped[f"answer {a['answer']}"] += 1
            continue
        c, text = clip_of[a['id']], normalize(a['text'])
        wav = CLIPS / f"{c['id']}.wav"
        assert sha(wav) == c['wav_sha256'], c['id']
        assert c['channel'] not in excluded, f"{c['channel']} is a val/test channel"
        if not text or any(ch not in chars for ch in text):
            dropped['symbol outside vocab 135' if text else 'empty after normalize'] += 1
            continue
        with wave.open(str(wav)) as w:
            samples = w.getnframes()
        rows.append((wav, {'path': f"domain_audio/fbv4/{c['id']}.wav", 'label': 'vi', 'split': 'train', 'group': 'fbv4_' + c['video'],
            'extra': {'source': FOOTBALL_CORRECTED_SOURCE, 'transcript': text, 'raw_transcription': a['text'],
                      'audio_sha256': c['wav_sha256'], 'num_samples': samples,
                      'label_origin': 'human_reviewed_external_asr', 'draft_origin': 'EXTERNAL_ASR_DRAFT_UNVERIFIED',
                      'annotator': export['rater'], 'draft_tool': 'unnamed AI tool (user 2026-12-18: "AI điền, người nghe sửa")',
                      'channel_id': c['channel'], 'video_id': c['video'], 'kind': c['kind'], 'start_seconds': c['start_s'],
                      'license': 'CC BY (YouTube licence re-checked at download, AI-38 football_v4_selection.json)'}}))
    payload['items'] += [r for _, r in rows]

    data.mkdir(parents=True)
    for name in ('robust_vocab.json', 'frozen_validation.json', 'source_asr.pt'):
        shutil.copy2(prev / name, data / name)
    with zipfile.ZipFile(prev / 'domain_audio.zip') as old, zipfile.ZipFile(data / 'domain_audio.zip', 'x') as new:
        for info in old.infolist():
            new.writestr(info, old.read(info))
        for wav, r in rows:
            new.write(wav, r['path'])
    payload['meta'].update(domain_archive_sha256=sha(data / 'domain_audio.zip'),
                           previous_distill_manifest_sha256=prev_recipe['manifest_sha256'],
                           football_corrected_export_sha256=EXPORT_SHA)
    write(data / 'asr_domain_manifest.json', payload)
    recipe = {**prev_recipe, 'id': DISTILL5_RECIPE, 'sampling_probabilities': DISTILL5_PROBABILITIES, 'selection': DISTILL3_SELECTION,
              'manifest_sha256': sha(data / 'asr_domain_manifest.json'), 'data_identity_sha256': data_identity(payload)}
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
    write(data / 'dataset-metadata.json', {'title': 'ASR pseudo distill private v5',
        'id': 'traininghighlight/asr-pseudo-distill-v5', 'isPrivate': True, 'licenses': [{'name': 'other'}]})
    kernel = repo / 'dist/kaggle/kernel-asr-pseudo-distill-v5'
    kernel.mkdir(exist_ok=False)
    shutil.copy2(Path(__file__).parent / 'run_asr_domain_replay.py', kernel / 'run_asr_domain_replay.py')
    meta = json.loads((repo / 'dist/kaggle/kernel-asr-pseudo-distill-v3/kernel-metadata.json').read_text(encoding='utf-8'))
    meta.update(id='traininghighlight/asr-pseudo-distill-guarded-v5', title='ASR pseudo distill guarded v5',
                dataset_sources=['traininghighlight/asr-pseudo-distill-v5'] + meta['dataset_sources'][1:])
    write(kernel / 'kernel-metadata.json', meta)
    hours = Counter()
    for i in training.items:
        hours[i.extra['source']] += i.extra['num_samples'] / 16000 / 3600
    preflight = {'status': 'PACKED_NOT_UPLOADED_OR_TRAINED', 'recipe': recipe, 'corrected_rows': len(rows),
                 'corrected_channels': len({r['extra']['channel_id'] for _, r in rows}), 'answers_dropped': dict(dropped),
                 'ctc_retained_training_by_source': dict(counts), 'training_hours_by_source': {k: round(v, 2) for k, v in hours.items()},
                 'excluded_total': len(training.excluded), 'training_started': False, 'checkpoint_deployed': False,
                 'limitations': ['football_corrected labels were drafted by an unnamed AI tool and corrected by a person (train only).',
                                 'Football test v3 is used for the third time (AI-36, AI-37, AI-39).']}
    write(base / 'preflight.json', preflight)
    write(repo / 'coordination/claude/evidence/AI-39_2026-12-18/distill_v5_preflight.json', preflight)
    print('PACKED', json.dumps({k: v for k, v in preflight.items() if k not in ('recipe', 'limitations')}, ensure_ascii=False))


if __name__ == '__main__':
    main()
