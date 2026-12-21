import copy
import hashlib
import json
import sys
from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace

import pytest
import torch

from ai_core.config import ModelConfig, TrainConfig
from ai_core.scripts.finetune_asr_robust import (
    DOMAIN_SOURCE, THREE_SOURCES, BaselineGuardTrainer, data_identity,
    guarded_selection, sampling_weights, validate_recipe,
)
from ai_core.tests.test_asr_three_source import bundle
from ai_core.training.checkpoint import load_checkpoint, save_checkpoint


def domain_bundle():
    payload, recipe = bundle()
    for split, count in [('train', 30), ('val', 10)]:
        for i in range(count):
            payload['items'].append({'path': f'domain_audio/{split}_{i}.wav', 'label': 'vi',
                'split': split, 'group': split + '_channel', 'extra': {'source': DOMAIN_SOURCE,
                    'transcript': 'FTA 2020?', 'audio_sha256': f'{split}_{i}',
                    'label_origin': 'human_reviewed_external_asr', 'draft_origin': 'EXTERNAL_ASR_DRAFT_UNVERIFIED',
                    'annotator': 'Reviewer', 'channel_id': split, 'video_id': split + str(i), 'speaker_id': ''}})
    refs = [{'sample_id': Path(r['path']).stem, 'audio_sha256': r['extra']['audio_sha256'],
             'transcript': r['extra']['transcript']} for r in payload['items']
            if r['extra']['source'] == DOMAIN_SOURCE and r['split'] == 'val']
    fingerprint = hashlib.sha256(json.dumps(refs, ensure_ascii=False, indent=2).replace('\n', '\r\n').encode()).hexdigest()
    identity = hashlib.sha256(json.dumps(refs, ensure_ascii=False, sort_keys=True, separators=(',', ':')).encode()).hexdigest()
    payload['meta']['frozen_validation_sha256'] = fingerprint
    payload['meta']['domain_validation_identity_sha256'] = identity
    recipe.update(id='asr-domain-replay-v1', steps=500, eval_every=100,
        selection='all-domain-wer-cer-nonregression-and-domain-wer-cer-improvement',
        sampling_probabilities=dict(zip((*THREE_SOURCES, DOMAIN_SOURCE), (.4, .3, .2, .1))),
        frozen_validation_sha256=fingerprint, domain_validation_identity_sha256=identity,
        data_identity_sha256=data_identity(payload))
    return payload, recipe


def test_domain_recipe_rebase_only_and_no_test_or_missing_attestation():
    payload, recipe = domain_bundle()
    validate_recipe(recipe, payload, 'vocab', 'parent', 500)
    for row in payload['items']:
        row['path'] = '/tmp/' + row['path']
    validate_recipe(recipe, payload, 'vocab', 'parent', 500)
    for field, value in [('split', 'test'), ('label_origin', 'EXTERNAL_ASR_DRAFT_UNVERIFIED'),
                         ('annotator', ''), ('transcript', 'Changed reference')]:
        changed = copy.deepcopy(payload)
        row = changed['items'][-1]
        if field == 'split':
            row[field] = value
        else:
            row['extra'][field] = value
        changed_recipe = {**recipe, 'data_identity_sha256': data_identity(changed)}
        with pytest.raises(AssertionError):
            validate_recipe(changed_recipe, changed, 'vocab', 'parent', 500)


@pytest.mark.parametrize('field,value', [('steps', 1000), ('eval_every', 500), ('seed', 42),
    ('sampling_probabilities', dict(zip((*THREE_SOURCES, DOMAIN_SOURCE), (.3, .3, .2, .2))))])
def test_domain_recipe_budget_and_sampling_cannot_drift(field, value):
    payload, recipe = domain_bundle()
    recipe[field] = value
    with pytest.raises(AssertionError):
        validate_recipe(recipe, payload, 'vocab', 'parent', 500)


@pytest.mark.parametrize('field', ['channel_id', 'video_id', 'speaker_id'])
def test_domain_identity_leakage_rejected_even_with_updated_manifest_hash(field):
    payload, recipe = domain_bundle()
    domain = [r for r in payload['items'] if r['extra']['source'] == DOMAIN_SOURCE]
    domain[0]['extra'][field] = domain[-1]['extra'][field] = 'same'
    recipe['data_identity_sha256'] = data_identity(payload)
    with pytest.raises(AssertionError, match='leakage'):
        validate_recipe(recipe, payload, 'vocab', 'parent', 500)


def test_domain_guard_rejects_replay_regression_and_requires_both_target_metrics():
    baseline = {s: {'wer': .5, 'cer': .2} for s in (*THREE_SOURCES, DOMAIN_SOURCE)}
    candidate = copy.deepcopy(baseline)
    assert not guarded_selection(candidate, baseline, DOMAIN_SOURCE)[1]
    candidate[DOMAIN_SOURCE]['wer'] = .4
    assert not guarded_selection(candidate, baseline, DOMAIN_SOURCE)[1]
    candidate[DOMAIN_SOURCE]['cer'] = .1
    assert guarded_selection(candidate, baseline, DOMAIN_SOURCE)[1]
    for source in THREE_SOURCES:
        for metric in ('wer', 'cer'):
            bad = copy.deepcopy(candidate)
            bad[source][metric] += .00001
            assert not guarded_selection(bad, baseline, DOMAIN_SOURCE)[1]
    items = [SimpleNamespace(extra={'source': s}) for s, n in zip((*THREE_SOURCES, DOMAIN_SOURCE), (12, 4, 2, 1)) for _ in range(n)]
    probabilities = dict(zip((*THREE_SOURCES, DOMAIN_SOURCE), (.4, .3, .2, .1)))
    weights = sampling_weights(items, probabilities)
    for source, mass in probabilities.items():
        assert sum(w for item, w in zip(items, weights) if item.extra['source'] == source) == pytest.approx(mass)


@pytest.mark.parametrize('scores,selected_step,head_size', [([.5, .5], 0, 133), ([.4, .5], 1, 134)])
def test_training_end_keeps_original_head_or_eligible_expanded_head(tmp_path, monkeypatch, scores, selected_step, head_size):
    monkeypatch.setattr(torch.cuda, 'is_available', lambda: False)
    source = torch.nn.Linear(2, 133)
    model = torch.nn.Linear(2, 134)
    cfg = ModelConfig(name='asr_ctc', d_model=32, n_layers=1, n_heads=4, n_mels=16, n_chars=133)
    tcfg = TrainConfig(model='asr_ctc', max_steps=2, eval_every=1, batch_size=1, grad_accum=1,
                       lr=.01, ckpt_dir=str(tmp_path), log_dir='', metric_name='wer')
    best = tmp_path / 'asr_ctc/best.pt'
    save_checkpoint(str(best), source, cfg, {'wer': .5, 'step': 0}, metadata={'char_vocab': list(range(133))})
    initial = best.read_bytes()
    iterator = iter(scores)
    trainer = BaselineGuardTrainer(model, [torch.ones(1, 2)], ['val'], tcfg,
        lambda network, batch: network(batch).square().mean(), model_cfg=replace(cfg, n_chars=134),
        initial_metric=.5, compute_metric=lambda *_: next(iterator), metadata={'char_vocab': list(range(134))})
    trainer.train()
    selected = load_checkpoint(str(best))
    assert selected['metrics']['step'] == selected_step
    assert selected['config']['n_chars'] == selected['state_dict']['weight'].shape[0] == head_size
    assert len(selected['metadata']['char_vocab']) == head_size
    assert load_checkpoint(str(tmp_path / 'asr_ctc/last.pt'))['config']['n_chars'] == 134
    if selected_step == 0:
        assert best.read_bytes() == initial


@pytest.mark.parametrize('accept', [False, True])
def test_main_reports_and_loads_selected_vocabulary_after_expansion(tmp_path, monkeypatch, accept):
    import ai_core.scripts.finetune_asr_robust as run
    payload, recipe = domain_bundle()
    chars = sorted(set('FTA 2020'))
    chars += [chr(1000 + i) for i in range(132 - len(chars))]
    source_cfg = ModelConfig(name='asr_ctc', d_model=32, n_layers=1, n_heads=4, n_mels=16, n_chars=133)

    class Network(torch.nn.Module):
        def __init__(self, cfg):
            super().__init__()
            self.head = torch.nn.Linear(2, cfg.n_chars)

        def forward(self, batch):
            return self.head(batch)

    source = Network(source_cfg)
    initial = tmp_path / 'initial.pt'
    save_checkpoint(str(initial), source, source_cfg, {}, metadata={'char_vocab': ['<blank>'] + chars})
    vocab_path = tmp_path / 'vocab.json'
    vocab_path.write_text(json.dumps({'chars': chars + ['?']}), encoding='utf-8')
    fingerprint = hashlib.sha256(initial.read_bytes()).hexdigest()
    payload['meta']['source_checkpoint_sha256'] = fingerprint
    recipe.update(initial_checkpoint_sha256=fingerprint,
                  vocab_sha256=hashlib.sha256(vocab_path.read_bytes()).hexdigest())
    manifest = tmp_path / 'manifest.json'
    manifest.write_text(json.dumps(payload), encoding='utf-8')
    recipe_path = tmp_path / 'recipe.json'
    recipe_path.write_text(json.dumps(recipe), encoding='utf-8')

    class Dataset:
        def __init__(self, path, split, *_args, **_kwargs):
            self.items = [SimpleNamespace(**row) for row in payload['items'] if row['split'] == split]
            self.excluded = []

        def __len__(self):
            return len(self.items)

    def loader(dataset, **kwargs):
        if kwargs.get('sampler') is not None:
            return [torch.ones(1, 2)]
        return dataset.dataset.items[dataset.indices[0]].extra['source']

    phase = {'value': 0}
    real_trainer = run.BaselineGuardTrainer

    class ShortTrainer(real_trainer):
        def __init__(self, *args, **kwargs):
            args = list(args)
            args[3] = replace(args[3], max_steps=2, eval_every=1, grad_accum=1, log_dir='')
            metric = kwargs['compute_metric']

            def short_metric(*values):
                phase['value'] += 1
                return metric(*values)

            kwargs['compute_metric'] = short_metric
            super().__init__(*args, **kwargs)

        def train(self):
            result = super().train()
            phase['value'] = 3
            return result

    def evaluate(network, domain, *_args):
        if network.head.out_features == 133:
            return {'wer': .5, 'cer': .2, 'samples': 1, 'predictions': []}
        eligible_phase = accept and phase['value'] in (1, 3)
        return {'wer': (.4 if domain == DOMAIN_SOURCE else .5) if eligible_phase else .6,
                'cer': (.1 if domain == DOMAIN_SOURCE else .2) if eligible_phase else .3,
                'samples': 1, 'predictions': []}

    real_device = torch.device
    monkeypatch.setattr(torch, 'device', lambda name: real_device('cpu' if name == 'cuda' else name))
    monkeypatch.setattr(torch.cuda, 'is_available', lambda: True)
    monkeypatch.setattr(torch.cuda, 'is_bf16_supported', lambda **_: False)
    monkeypatch.setattr(torch.cuda, 'manual_seed_all', lambda *_: None)
    monkeypatch.setattr(torch.cuda, 'get_device_name', lambda: 'UNIT TEST CPU STUB')
    monkeypatch.setattr(torch.cuda, 'reset_peak_memory_stats', lambda: None)
    monkeypatch.setattr(torch.cuda, 'max_memory_allocated', lambda: 0)
    monkeypatch.setattr(torch.cuda, 'max_memory_reserved', lambda: 0)
    for name, value in [('build_model', lambda _name, cfg: Network(cfg)), ('DataLoader', loader),
                        ('RobustASRDataset', Dataset), ('ReferenceASRDataset', Dataset),
                        ('BaselineGuardTrainer', ShortTrainer), ('evaluate', evaluate),
                        ('asr_loss', lambda model, batch: model(batch).square().mean())]:
        monkeypatch.setattr(run, name, value)
    output = tmp_path / 'output'
    monkeypatch.setattr(sys, 'argv', ['train', '--manifest', str(manifest), '--recipe', str(recipe_path),
        '--initial', str(initial), '--vocab', str(vocab_path), '--output', str(output), '--steps', '500'])
    run.main()
    report = json.loads((output / 'asr_robust_report.json').read_text(encoding='utf-8'))
    assert report['selected_step'] == (1 if accept else 0)
    assert report['baseline_retained'] is not accept
    assert report['recommended_by_validation'] is accept
    assert report['selected_vocab_size'] == (134 if accept else 133)
    assert len(json.loads((output / 'asr_ctc/vocab.json').read_text(encoding='utf-8'))['chars']) == (133 if accept else 132)
    if not accept:
        selected = load_checkpoint(str(output / 'asr_ctc/best.pt'))
        assert all(torch.equal(v, selected['state_dict'][k]) for k, v in source.state_dict().items())


def test_domain_replay_v2_requires_exactly_81_train_clips_same_val_and_budget():
    """AI-02c: v2 = v1 recipe + 51 reviewed expansion clips; only the train count changes."""
    payload, recipe = domain_bundle()
    recipe['id'] = 'asr-domain-replay-v2'
    with pytest.raises(AssertionError):
        validate_recipe(recipe, payload, 'vocab', 'parent', 500)          # still 30 train clips
    template = next(r for r in reversed(payload['items']) if r['extra']['source'] == DOMAIN_SOURCE and r['split'] == 'train')
    for i in range(51):
        payload['items'].append({**copy.deepcopy(template), 'path': f'expansion_audio/x_{i}.wav'})
        payload['items'][-1]['extra'].update(audio_sha256=f'x_{i}', video_id=f'x{i}')
    recipe['data_identity_sha256'] = data_identity(payload)
    validate_recipe(recipe, payload, 'vocab', 'parent', 500)


def test_domain_vocab_only_appends_after_parent133():
    from ai_core.scripts.finetune_asr_robust import check_domain_vocab
    parent = [chr(0x4E00 + i) for i in range(133)]
    check_domain_vocab('asr-domain-replay-v1', parent, parent + ['?'])
    check_domain_vocab('asr-domain-replay-v2', parent, parent + ['(', ')', '?'])
    for rid, new in (('asr-domain-replay-v1', parent + ['(', '?']), ('asr-domain-replay-v2', parent),
                     ('asr-domain-replay-v2', ['?'] + parent), ('asr-domain-replay-v2', parent[:-1] + ['?'])):
        with pytest.raises(AssertionError):
            check_domain_vocab(rid, parent, new)


def test_football_recipe_starts_from_active_93_symbols():
    from ai_core.scripts.finetune_asr_robust import check_domain_vocab
    active = [chr(0x4E00 + i) for i in range(93)]
    check_domain_vocab('asr-football-replay-v1', active, active + ['(', ','])
    for parent, new in ((active + ['x'] * 40, active + ['x'] * 41), (active, active), (active, ['?'] + active)):
        with pytest.raises(AssertionError):
            check_domain_vocab('asr-football-replay-v1', parent, new)


def distill_bundle():
    """AI-34: domain bundle + 51 news (81 train) + 28 human football val clips + teacher pseudo-labelled train rows."""
    from ai_core.scripts.finetune_asr_robust import (DISTILL_PROBABILITIES, DISTILL_RECIPE, DISTILL_SELECTION,
                                                     FOOTBALL_VAL_SOURCE, PSEUDO_SOURCE)
    payload, recipe = domain_bundle()
    template = next(r for r in reversed(payload['items']) if r['extra']['source'] == DOMAIN_SOURCE and r['split'] == 'train')
    for i in range(51):
        payload['items'].append({**copy.deepcopy(template), 'path': f'domain_audio/n_{i}.wav'})
        payload['items'][-1]['extra'].update(audio_sha256=f'n_{i}', video_id=f'n{i}')
    for i in range(28):
        payload['items'].append({'path': f'domain_audio/fb_{i}.wav', 'label': 'vi', 'split': 'val', 'group': 'fb_video',
            'extra': {'source': FOOTBALL_VAL_SOURCE, 'transcript': 'VÀO', 'audio_sha256': f'fb_{i}', 'label_origin': 'HUMAN_VERIFIED',
                      'draft_origin': 'NONE', 'annotator': 'khoatm', 'channel_id': 'fb_channel', 'video_id': 'fb_video'}})
    for i in range(3):
        payload['items'].append({'path': f'windows/p_{i}.flac', 'label': 'vi', 'split': 'train', 'group': 'pseudo_p',
            'extra': {'source': PSEUDO_SOURCE, 'transcript': 'BÓNG', 'audio_sha256': f'p_{i}', 'label_origin': 'TEACHER_PSEUDO_LABEL',
                      'draft_origin': 'NONE', 'teacher': 'vinai/PhoWhisper-large', 'filter': {'max_teacher_cer': .15},
                      'channel_id': 'pseudo_channel', 'video_id': 'p'}})
    payload['meta'].update(source_checkpoint_sha256='parent', pseudo_excluded_channels=['fb_channel', 'test_channel'])
    recipe.update(id=DISTILL_RECIPE, steps=4000, eval_every=500, lr=1e-4, selection=DISTILL_SELECTION,
                  sampling_probabilities=DISTILL_PROBABILITIES, data_identity_sha256=data_identity(payload))
    return payload, recipe


@pytest.mark.parametrize('change', ['none', 'pseudo_in_val', 'pseudo_excluded_channel', 'pseudo_shares_val_video',
                                    'football_val_not_human', 'pseudo_without_teacher', 'lr', 'v2', 'v2_without_completion',
                                    'v3', 'v3_everyday_excluded_channel', 'v3_v2_probabilities', 'v4', 'v4_v3_probabilities',
                                    'v5', 'v5_missing_corrected', 'v5_corrected_in_val', 'v5_corrected_excluded_channel',
                                    'v5_corrected_unattested', 'v5_v3_probabilities', 'v5_with_normalization', 'v6',
                                    'v6_digits_in_train', 'v6_no_normalization'])
def test_distill_recipe_keeps_pseudo_labels_train_only_and_away_from_human_val_test(change):
    from ai_core.scripts.finetune_asr_robust import (DISTILL3_PROBABILITIES, DISTILL3_SELECTION, DISTILL4_PROBABILITIES,
                                                     DISTILL4_SELECTION, DISTILL5_PROBABILITIES, EVERYDAY_PSEUDO_SOURCE,
                                                     FOOTBALL_CORRECTED_SOURCE)
    payload, recipe = distill_bundle()
    if change.startswith('v2'):
        recipe['id'] = 'asr-pseudo-distill-v2'
        if change == 'v2':
            payload['meta']['football_val_completion_sha256'] = 'completion'
            change = 'none'
    if change.startswith(('v3', 'v4', 'v5', 'v6')):  # AI-36/37/39/40: + everyday-audio pseudo rows, own sampling/selection
        payload['meta']['football_val_completion_sha256'] = 'completion'
        recipe.update(id='asr-pseudo-distill-v3', selection=DISTILL3_SELECTION, sampling_probabilities=DISTILL3_PROBABILITIES)
        if change == 'v4':
            recipe.update(id='asr-pseudo-distill-v4', selection=DISTILL4_SELECTION, sampling_probabilities=DISTILL4_PROBABILITIES)
        elif change == 'v4_v3_probabilities':
            recipe.update(id='asr-pseudo-distill-v4', selection=DISTILL4_SELECTION)
        first = next(r for r in payload['items'] if r['extra']['source'] == 'teacher_pseudo')
        everyday = copy.deepcopy(first)
        everyday.update(path='windows/e_0.flac', group='pseudo_e')
        everyday['extra'].update(source=EVERYDAY_PSEUDO_SOURCE, audio_sha256='e_0', channel_id='everyday_channel', video_id='e')
        payload['items'].append(everyday)
        if change.startswith(('v5', 'v6')):  # AI-39: + AI-drafted, human-corrected football clips, train only
            if change != 'v5_v3_probabilities':
                recipe['sampling_probabilities'] = DISTILL5_PROBABILITIES
            recipe['id'] = 'asr-pseudo-distill-v6' if change.startswith('v6') else 'asr-pseudo-distill-v5'
            if (change.startswith('v6') and change != 'v6_no_normalization') or change == 'v5_with_normalization':
                recipe['reference_normalization'] = 'vi-number-verbalize-v1'  # AI-40
            news = next(r for r in payload['items'] if r['extra']['source'] == DOMAIN_SOURCE and r['split'] == 'train')
            corrected = copy.deepcopy(news)
            corrected.update(path='domain_audio/fbv4/c_0.wav', group='fbv4_c')
            corrected['extra'].update(source=FOOTBALL_CORRECTED_SOURCE, audio_sha256='c_0', channel_id='fbv4_channel', video_id='c')
            if change != 'v5_missing_corrected':
                payload['items'].append(corrected)
            if change.startswith('v6'):  # AI-40 packer: digits read as words in every train label, original kept
                from ai_core.data.vi_numbers import verbalize
                for r in payload['items']:
                    if r['split'] == 'train' and verbalize(r['extra']['transcript']) != r['extra']['transcript']:
                        r['extra'].update(transcript_digits=r['extra']['transcript'], transcript=verbalize(r['extra']['transcript']))
            if change == 'v5_corrected_in_val':
                corrected['split'] = 'val'
            elif change == 'v5_corrected_excluded_channel':
                corrected['extra']['channel_id'] = 'test_channel'
            elif change == 'v5_corrected_unattested':
                corrected['extra']['annotator'] = ' '
            elif change == 'v6_digits_in_train':
                corrected['extra']['transcript'] = 'TỶ SỐ 1-0'
        if change == 'v3_everyday_excluded_channel':
            everyday['extra']['channel_id'] = 'test_channel'
        elif change == 'v3_v2_probabilities':
            recipe['sampling_probabilities'] = {**DISTILL3_PROBABILITIES, EVERYDAY_PSEUDO_SOURCE: .35}
        elif change in ('v3', 'v4', 'v5', 'v6'):
            change = 'none'
    pseudo = next(r for r in payload['items'] if r['extra']['source'] == 'teacher_pseudo')
    football = next(r for r in payload['items'] if r['extra']['source'] == 'football_human')
    if change == 'pseudo_in_val':
        pseudo['split'] = 'val'
    elif change == 'pseudo_excluded_channel':
        pseudo['extra']['channel_id'] = 'test_channel'
    elif change == 'pseudo_shares_val_video':
        pseudo['extra']['video_id'] = 'fb_video'
    elif change == 'football_val_not_human':
        football['extra']['label_origin'] = 'TEACHER_PSEUDO_LABEL'
    elif change == 'pseudo_without_teacher':
        pseudo['extra']['teacher'] = ''
    elif change == 'lr':
        recipe['lr'] = 3e-5
    recipe['data_identity_sha256'] = data_identity(payload)
    if change == 'none':
        validate_recipe(recipe, payload, 'vocab', 'parent', 4000)
    else:
        with pytest.raises(AssertionError):
            validate_recipe(recipe, payload, 'vocab', 'parent', 4000)


@pytest.mark.parametrize('change', ['none', 'quiet_in_val', 'quiet_not_empty', 'quiet_excluded_channel', 'quiet_shares_val_video',
                                    'quiet_without_teacher', 'missing_quiet', 'missing_sport', 'sport_excluded_channel',
                                    'v6_probabilities', 'no_normalization'])
def test_distill7_quiet_windows_train_only_empty_and_away_from_val_test(change):
    """AI-43: v6 packet + sports pseudo rows + quiet windows (empty label, source 'nonspeech'), v7 sampling, v6 normalisation."""
    from ai_core.scripts.finetune_asr_robust import (DISTILL3_SELECTION, DISTILL5_PROBABILITIES, DISTILL7_PROBABILITIES, DISTILL7_RECIPE,
                                                     EVERYDAY_PSEUDO_SOURCE, FOOTBALL_CORRECTED_SOURCE, QUIET_SOURCE, SPORT_PSEUDO_SOURCE)
    payload, recipe = distill_bundle()
    payload['meta']['football_val_completion_sha256'] = 'completion'
    recipe.update(id=DISTILL7_RECIPE, selection=DISTILL3_SELECTION, sampling_probabilities=DISTILL7_PROBABILITIES,
                  reference_normalization='vi-number-verbalize-v1')
    pseudo = next(r for r in payload['items'] if r['extra']['source'] == 'teacher_pseudo')
    news = next(r for r in payload['items'] if r['extra']['source'] == DOMAIN_SOURCE and r['split'] == 'train')

    def add(template, source, name, **extra):
        row = copy.deepcopy(template)
        row.update(path=f'windows/{name}.flac', group=f'g_{name}')
        row['extra'].update(source=source, audio_sha256=name, channel_id=f'{name}_channel', video_id=name, **extra)
        payload['items'].append(row)
        return row
    add(pseudo, EVERYDAY_PSEUDO_SOURCE, 'e')
    add(news, FOOTBALL_CORRECTED_SOURCE, 'c')
    sport = add(pseudo, SPORT_PSEUDO_SOURCE, 's') if change != 'missing_sport' else None
    quiet = None
    if change != 'missing_quiet':
        quiet = add(pseudo, QUIET_SOURCE, 'q', transcript='', label_origin='TEACHER_QUIET_WINDOW')
    if change == 'quiet_in_val':
        quiet['split'] = 'val'
    elif change == 'quiet_not_empty':
        quiet['extra']['transcript'] = 'VÀO'
    elif change == 'quiet_excluded_channel':
        quiet['extra']['channel_id'] = 'test_channel'
    elif change == 'quiet_shares_val_video':
        quiet['extra']['video_id'] = 'fb_video'
    elif change == 'quiet_without_teacher':
        quiet['extra']['teacher'] = ''
    elif change == 'sport_excluded_channel':
        sport['extra']['channel_id'] = 'test_channel'
    elif change == 'v6_probabilities':
        recipe['sampling_probabilities'] = DISTILL5_PROBABILITIES
    elif change == 'no_normalization':
        del recipe['reference_normalization']
    from ai_core.data.vi_numbers import verbalize  # packer: digits read as words in every train label (as v6)
    for r in payload['items']:
        if r['split'] == 'train' and verbalize(r['extra']['transcript']) != r['extra']['transcript']:
            r['extra'].update(transcript_digits=r['extra']['transcript'], transcript=verbalize(r['extra']['transcript']))
    recipe['data_identity_sha256'] = data_identity(payload)
    if change == 'none':
        validate_recipe(recipe, payload, 'vocab', 'parent', 4000)
    else:
        with pytest.raises(AssertionError):
            validate_recipe(recipe, payload, 'vocab', 'parent', 4000)


def test_distill_selection_needs_football_gain_and_caps_vivos_fleurs_news_cer_loss_at_1pt():
    from ai_core.scripts.finetune_asr_robust import FOOTBALL_VAL_SOURCE, distill_selection
    baseline = {s: {'wer': .5, 'cer': .2} for s in (*THREE_SOURCES, DOMAIN_SOURCE, FOOTBALL_VAL_SOURCE)}
    candidate = copy.deepcopy(baseline)
    assert distill_selection(candidate, baseline) == (.2, False)
    candidate[FOOTBALL_VAL_SOURCE]['cer'] = .15
    candidate['minilibrispeech'] = {'wer': .9, 'cer': .9}        # English is reported only
    for source in ('vivos', 'fleurs', DOMAIN_SOURCE):
        candidate[source]['cer'] = .2 + .0099
    assert distill_selection(candidate, baseline) == (.15, True)
    for source in ('vivos', 'fleurs', DOMAIN_SOURCE):
        bad = copy.deepcopy(candidate)
        bad[source]['cer'] = .2 + .0101
        assert not distill_selection(bad, baseline)[1]


def test_distill3_selection_uses_clip_weighted_news_football_cer_and_guards_only_vivos_fleurs():
    from ai_core.scripts.finetune_asr_robust import FOOTBALL_VAL_SOURCE, distill_selection
    baseline = {s: {'wer': .5, 'cer': .2, 'samples': 10} for s in (*THREE_SOURCES, DOMAIN_SOURCE, FOOTBALL_VAL_SOURCE)}
    baseline[FOOTBALL_VAL_SOURCE]['samples'] = 28
    candidate = copy.deepcopy(baseline)
    candidate[DOMAIN_SOURCE]['cer'] = .3                         # news worse ...
    candidate[FOOTBALL_VAL_SOURCE]['cer'] = .15                  # ... football better: (10*.3 + 28*.15) / 38
    value, eligible = distill_selection(candidate, baseline, pooled=True)
    assert value == pytest.approx(7.2 / 38) and eligible
    candidate[FOOTBALL_VAL_SOURCE]['cer'] = .17                  # (3 + 4.76) / 38 > .2 -> not eligible
    assert not distill_selection(candidate, baseline, pooled=True)[1]
    candidate[FOOTBALL_VAL_SOURCE]['cer'] = .15
    for source in ('vivos', 'fleurs'):
        bad = copy.deepcopy(candidate)
        bad[source]['cer'] = .2 + .0101
        assert not distill_selection(bad, baseline, pooled=True)[1]


def test_distill4_selection_also_needs_a_football_val_gain():
    from ai_core.scripts.finetune_asr_robust import FOOTBALL_VAL_SOURCE, distill_selection
    baseline = {s: {'wer': .5, 'cer': .2, 'samples': 10} for s in (*THREE_SOURCES, DOMAIN_SOURCE, FOOTBALL_VAL_SOURCE)}
    baseline[FOOTBALL_VAL_SOURCE]['samples'] = 28
    candidate = copy.deepcopy(baseline)
    candidate[DOMAIN_SOURCE]['cer'] = .1                         # pooled gain from news only, football unchanged
    assert distill_selection(candidate, baseline, pooled=True)[1]
    assert not distill_selection(candidate, baseline, pooled=True, football_guard=True)[1]
    candidate[FOOTBALL_VAL_SOURCE]['cer'] = .199
    assert distill_selection(candidate, baseline, pooled=True, football_guard=True)[1]
