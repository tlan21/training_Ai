"""AI-43: pack asr-pseudo-distill-v7 (pre-registered in TASKS §AI-43, a507bf0). Never trains or deploys.

  ai-core/.venv/Scripts/python.exe dist/kaggle/kernel-asr-domain-replay/pack_distill_v7.py
= the v6 packet (rows, audio, splits, vocab 136, v6 verbalized train labels, v3 selection rule) + kernel asr-pseudo-label-v3 output:
  teacher_pseudo_sport = kept windows of source A (normalize → verbalize; rows with a symbol outside vocab 135+blank dropped, counted);
  nonspeech            = quiet windows (empty label) of sources A + B, minus the quiet hold-out channels (source-B channels sorted by name,
                         every 5th) which are never trained and are scored once by the gate.
Initial = v6 4d2c35df (active). Audio stays in that kernel's output `windows/` (sha256-checked per file in the training kernel).
Requires the registered spot check to have passed (kept major + not_speech <= 6/30, quiet vi_speech <= 2/20).
"""
import hashlib
import json
import shutil
import sys
import zipfile
from collections import Counter
from pathlib import Path

from pack import write

V6 = '4d2c35df0e6ca7bddeaab1431ccafebd5a2512f3c4a6b9519969ab2a2e697392'
KOUT = Path('D:/tmp/ai43/kout')


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main():
    repo = Path(__file__).resolve().parents[3]
    sys.path[:0] = [str(repo / 'ai-core'), str(Path(__file__).parent)]
    from ai_core.data.vi_numbers import verbalize
    from ai_core.scripts.prepare_asr_robust import normalize
    from ai_core.scripts.finetune_asr_robust import (data_identity, validate_recipe, RobustASRDataset, DISTILL7_RECIPE, DISTILL7_PROBABILITIES,
                                                     DISTILL3_SELECTION, NUMBER_NORMALIZATION, SPORT_PSEUDO_SOURCE, QUIET_SOURCE)
    from ai_core.training.datasets import CharVocab

    evidence = repo / 'coordination/claude/evidence/AI-43_2026-12-21'
    prev = Path('D:/data_training_ai/asr_pseudo_distill_v6_20261218/kaggle_dataset')
    base = Path('D:/data_training_ai/asr_pseudo_distill_v7_20261222')
    data = base / 'kaggle_dataset'
    assert not base.exists(), 'refusing to overwrite experiment'
    report = json.loads((evidence / 'pl_v3_report.json').read_text(encoding='utf-8'))
    for name in ('summary.json', 'all_windows.jsonl', 'pseudo_labels.jsonl', 'quiet_labels.jsonl'):
        assert sha(KOUT / name) == report['sha256'][name], name
    spot_file = evidence / 'pl_v3_spot_received_thanhlan.json'
    spot = json.loads(spot_file.read_text(encoding='utf-8'))
    chosen = json.loads((evidence / 'pl_v3_spot_selection.json').read_text(encoding='utf-8'))['windows']
    assert spot['schema'] == 'ai43-pseudo-spot-v1' and spot['rater'].strip()
    assert [(a['id'], a['kind']) for a in spot['answers']] == [(w['window_id'], w['kind']) for w in chosen]
    kept_v = Counter(a['answer'] for a in spot['answers'] if a['kind'] == 'kept')
    quiet_v = Counter(a['answer'] for a in spot['answers'] if a['kind'] == 'quiet')
    assert kept_v['major'] + kept_v['not_speech'] <= 6 and quiet_v['vi_speech'] <= 2, f'spot check failed: {kept_v} {quiet_v}'

    active = repo / 'ai-core/checkpoints/asr_ctc/best.pt'
    assert sha(active) == V6, 'active ASR is not v6'
    prev_recipe = json.loads((prev / 'recipe.json').read_text(encoding='utf-8'))
    assert sha(prev / 'asr_domain_manifest.json') == prev_recipe['manifest_sha256']
    payload = json.loads((prev / 'asr_domain_manifest.json').read_text(encoding='utf-8'))
    assert data_identity(payload) == prev_recipe['data_identity_sha256']
    chars = json.loads((prev / 'robust_vocab.json').read_text(encoding='utf-8'))['chars']
    assert len(chars) == 135  # + blank = 136 output classes
    excluded = set(payload['meta']['pseudo_excluded_channels'])

    sel = {i['id']: i for i in json.loads((evidence / 'selection.json').read_text(encoding='utf-8'))['items'] if i['status'] == 'ok'}
    holdout = set(report['quiet_holdout_channels'])
    assert holdout == {c for n, c in enumerate(sorted({i['channel'] for i in sel.values() if i['source'] == 'B'})) if n % 5 == 4}
    common = lambda r, p: {'audio_sha256': p['audio_sha256'], 'num_samples': round((r['end'] - r['start']) * 16000),  # noqa: E731
                           'draft_origin': 'NONE', 'channel_id': r['channel'], 'video_id': r['video_id'], 'start_seconds': r['start'],
                           'window_id': r['window_id'], 'collection_source': sel[r['video_id']]['source'],
                           'license': 'CC BY (YouTube licence re-checked at download, AI-43 selection.json)'}
    dropped = Counter()
    # Lgjr2LQZzw4 was already an AI-34 pseudo-label video (channel renamed "JB.Nguyễn Hùng" → "JB Nguyễn Hùng", so the name filter missed
    # it): a video already in the v6 packet is never added again (same audio paths). No test/val channel matched, by name or normalized name.
    prior_videos = {r['extra'].get('video_id') for r in payload['items']} - {None}
    for r in map(json.loads, (KOUT / 'pseudo_labels.jsonl').read_text(encoding='utf-8').splitlines()):
        p = r['provenance']
        assert p['label'] == 'TEACHER_PSEUDO_LABEL' and r['channel'] not in excluded
        if r['video_id'] in prior_videos:
            dropped['video already in the v6 packet'] += 1
            continue
        if sel[r['video_id']]['source'] != 'A':
            dropped['kept window of source B (not sports speech)'] += 1
            continue
        text = verbalize(normalize(r['text']))
        if not text or any(c not in chars for c in text):
            dropped['symbol outside vocab 135+blank' if text else 'empty after normalize'] += 1
            continue
        payload['items'].append({'path': f"windows/{r['window_id']}.flac", 'label': 'vi', 'split': 'train', 'group': 'sport_' + r['video_id'],
            'extra': {'source': SPORT_PSEUDO_SOURCE, 'transcript': text, 'raw_transcription': r['text'], 'label_origin': 'TEACHER_PSEUDO_LABEL',
                      'teacher': p['teacher'], 'checker': p['checker'], 'filter': p['filter'], **common(r, p)}})
    quiet_holdout = []
    for r in map(json.loads, (KOUT / 'quiet_labels.jsonl').read_text(encoding='utf-8').splitlines()):
        p = r['provenance']
        assert p['label'] == 'QUIET_WINDOW' and r['text'] == '' and r['channel'] not in excluded
        if r['video_id'] in prior_videos:
            dropped['quiet window of a video already in the v6 packet'] += 1
            continue
        if r['channel'] in holdout:
            quiet_holdout.append({'window_id': r['window_id'], 'channel': r['channel'], 'audio_sha256': p['audio_sha256']})
            continue
        payload['items'].append({'path': f"windows/{r['window_id']}.flac", 'label': 'vi', 'split': 'train', 'group': 'quiet_' + r['video_id'],
            'extra': {'source': QUIET_SOURCE, 'transcript': '', 'label_origin': 'TEACHER_QUIET_WINDOW',
                      'teacher': 'openai/whisper-large-v3 language detection (faster-whisper) + vinai/PhoWhisper-large no_speech_prob',
                      'filter': p['rule'], 'p_vi': p['p_vi'], **common(r, p)}})
    assert quiet_holdout and not {q['channel'] for q in quiet_holdout} & {r['extra'].get('channel_id') for r in payload['items']}

    data.mkdir(parents=True)
    for name in ('domain_audio.zip', 'robust_vocab.json', 'frozen_validation.json'):
        shutil.copy2(prev / name, data / name)
    shutil.copy2(active, data / 'source_asr.pt')
    payload['meta'].update(source_checkpoint_sha256=V6, previous_distill_manifest_sha256=prev_recipe['manifest_sha256'],
                           pseudo_label_kernel=payload['meta']['pseudo_label_kernel'] + ' + traininghighlight/asr-pseudo-label-v3',
                           sport_pseudo_labels_sha256=sha(KOUT / 'pseudo_labels.jsonl'), quiet_labels_sha256=sha(KOUT / 'quiet_labels.jsonl'),
                           sport_spot_check_sha256=sha(spot_file), quiet_holdout_channels=sorted(holdout))
    write(data / 'asr_domain_manifest.json', payload)
    recipe = {**prev_recipe, 'id': DISTILL7_RECIPE, 'sampling_probabilities': DISTILL7_PROBABILITIES, 'selection': DISTILL3_SELECTION,
              'reference_normalization': NUMBER_NORMALIZATION, 'initial_checkpoint_sha256': V6,
              'manifest_sha256': sha(data / 'asr_domain_manifest.json'), 'data_identity_sha256': data_identity(payload)}
    validate_recipe(recipe, payload, sha(data / 'robust_vocab.json'), V6, 4000)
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
    write(data / 'dataset-metadata.json', {'title': 'ASR pseudo distill private v7',
        'id': 'traininghighlight/asr-pseudo-distill-v7', 'isPrivate': True, 'licenses': [{'name': 'other'}]})
    kernel = repo / 'dist/kaggle/kernel-asr-pseudo-distill-v7'
    kernel.mkdir(exist_ok=False)
    shutil.copy2(Path(__file__).parent / 'run_asr_domain_replay.py', kernel / 'run_asr_domain_replay.py')
    meta = json.loads((repo / 'dist/kaggle/kernel-asr-pseudo-distill-v6/kernel-metadata.json').read_text(encoding='utf-8'))
    meta.update(id='traininghighlight/asr-pseudo-distill-guarded-v7', title='ASR pseudo distill guarded v7',
                dataset_sources=['traininghighlight/asr-pseudo-distill-v7'] + meta['dataset_sources'][1:],
                kernel_sources=meta['kernel_sources'] + ['traininghighlight/asr-pseudo-label-v3'])
    write(kernel / 'kernel-metadata.json', meta)
    write(evidence / 'quiet_holdout.json', {'channels': sorted(holdout), 'windows': quiet_holdout,
                                           'rule': 'source-B channels sorted by name, every 5th; never trained; gate (4) scores them once'})
    hours = Counter()
    for i in training.items:
        hours[i.extra['source']] += i.extra['num_samples'] / 16000 / 3600
    preflight = {'status': 'PACKED_NOT_UPLOADED_OR_TRAINED', 'recipe': recipe, 'spot_check': {'kept': dict(kept_v), 'quiet': dict(quiet_v)},
                 'rows_dropped': dict(dropped), 'quiet_holdout_windows': len(quiet_holdout), 'ctc_retained_training_by_source': dict(counts),
                 'training_hours_by_source': {k: round(v, 2) for k, v in hours.items()}, 'excluded_total': len(training.excluded),
                 'training_started': False, 'checkpoint_deployed': False,
                 'limitations': ['Initial checkpoint v6 4d2c35df was itself selected on the same football/news val.',
                                 'Teacher writes foreign names phonetically (spot notes: "pa hằng sơ", "in đô nê si a") — no Latin-spelling gain expected.',
                                 'realworld_v1, football test v3, VIVOS/FLEURS test and quiet_holdout are scored once outside the kernel, after selection.']}
    write(base / 'preflight.json', preflight)
    write(evidence / 'distill_v7_preflight.json', preflight)
    print('PACKED', json.dumps({k: v for k, v in preflight.items() if k not in ('recipe', 'limitations')}, ensure_ascii=False))


if __name__ == '__main__':
    main()
