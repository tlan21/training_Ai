"""Fine-tune our own ASR on human labels with optional frozen replay recipes."""

import argparse
import collections
import hashlib
import json
import math
import time
from dataclasses import replace
from pathlib import Path

import torch
import torch.nn.functional as F
from torch.utils.data import DataLoader, WeightedRandomSampler

from ai_core import build_model
from ai_core.config import ModelConfig, TrainConfig
from ai_core.data.vi_numbers import verbalize
from ai_core.models.ctc import ctc_greedy_decode
from ai_core.scripts.evaluate import edit_distance
from ai_core.training.checkpoint import load_checkpoint, save_checkpoint
from ai_core.training.datasets import ASRDataset, CharVocab, ReferenceASRDataset, collate_ctc, collate_references
from ai_core.training.loss_fns import asr_loss
from ai_core.training.trainer import Trainer, set_seed


THREE_SOURCES = ('vivos', 'fleurs', 'minilibrispeech')
DOMAIN_SOURCE = 'real_domain_user_review'
# Domain-replay recipes: identical budget/sampling/guard; v2 (AI-02c) only adds 51 reviewed expansion train clips.
DOMAIN_TRAIN_CLIPS = {'asr-domain-replay-v1': 30, 'asr-domain-replay-v2': 81, 'asr-football-replay-v1': 95, 'asr-public-expand-v1': 95, 'asr-football-replay-v2': 389, 'asr-football-replay-v3': 109}
# AI-25: v2 recipe/guard + 14 football clips typed from audio (no draft); parent = ACTIVE asr (93 symbols), not parent133.
FOOTBALL_RECIPE, ACTIVE_VOCAB = 'asr-football-replay-v1', 93
# AI-27: + public human-transcribed Vietnamese speech (FOSD CC BY 4.0, Common Voice vi CC0) from the active 136-symbol ASR.
PUBLIC_RECIPE, PUBLIC_SOURCES = 'asr-public-expand-v1', ('fosd', 'commonvoice')
PUBLIC_PROBABILITIES = {'vivos': .25, 'fleurs': .2, 'minilibrispeech': .1, 'real_domain_user_review': .1, 'fosd': .25, 'commonvoice': .1}
# AI-28: football replay v1 domain rows + 297 channel-verified creator-subtitle clips; English judged on CER only (user 2026-11-06).
FOOTBALL2_RECIPE = 'asr-football-replay-v2'
FOOTBALL2_PROBABILITIES = {'vivos': .35, 'fleurs': .25, 'minilibrispeech': .2, 'real_domain_user_review': .2}
CREATOR_ORIGIN = ('CREATOR_SUBTITLE_CHANNEL_VERIFIED', 'NONE')
# AI-31: v2 budget/sampling/guard, domain = v1 rows + 14 more football clips typed from audio (28 total); no creator rows.
FOOTBALL3_RECIPE = 'asr-football-replay-v3'
# AI-34: distillation. TEACHER_PSEUDO_LABEL rows are train-only; the 28 human football clips become a val source; own selection rule.
DISTILL_RECIPE, PSEUDO_SOURCE, FOOTBALL_VAL_SOURCE = 'asr-pseudo-distill-v1', 'teacher_pseudo', 'football_human'
DISTILL2_RECIPE = 'asr-pseudo-distill-v2'  # = v1, only the 28 football val refs completed by the annotator (v1 refs omitted commentary)
# AI-36: v2 packet + everyday-audio pseudo labels (kernel asr-pseudo-label-v2), init = active; pooled news+football val CER selection.
DISTILL3_RECIPE, EVERYDAY_PSEUDO_SOURCE = 'asr-pseudo-distill-v3', 'teacher_pseudo_everyday'
DISTILL4_RECIPE = 'asr-pseudo-distill-v4'  # AI-37: v3 packet, football pseudo weight back to .35, football val CER must also improve
# AI-39: v3 packet + 99 AI-38 football clips (external ASR draft, human-corrected; train only), v3 selection rule.
DISTILL5_RECIPE, FOOTBALL_CORRECTED_SOURCE = 'asr-pseudo-distill-v5', 'football_corrected'
# AI-40: v5 packet with every train label's digits read as words; val scored on verbalize(ref) vs verbalize(hyp); init = active.
DISTILL6_RECIPE, NUMBER_NORMALIZATION = 'asr-pseudo-distill-v6', 'vi-number-verbalize-v1'
# AI-43: v6 packet + sports-speech pseudo labels + quiet windows (empty label; 'nonspeech' is the dataset's empty-label source), kernel
# asr-pseudo-label-v3, init = v6; v6 normalisation and selection rule.
DISTILL7_RECIPE, SPORT_PSEUDO_SOURCE, QUIET_SOURCE = 'asr-pseudo-distill-v7', 'teacher_pseudo_sport', 'nonspeech'
CORRECTED_RECIPES = (DISTILL5_RECIPE, DISTILL6_RECIPE, DISTILL7_RECIPE)
VERBALIZED_RECIPES = (DISTILL6_RECIPE, DISTILL7_RECIPE)
EVERYDAY_RECIPES = (DISTILL3_RECIPE, DISTILL4_RECIPE) + CORRECTED_RECIPES
DISTILL_RECIPES = (DISTILL_RECIPE, DISTILL2_RECIPE) + EVERYDAY_RECIPES
DISTILL_PROBABILITIES = {'vivos': .25, 'fleurs': .2, 'minilibrispeech': .1, DOMAIN_SOURCE: .1, PSEUDO_SOURCE: .35}
DISTILL3_PROBABILITIES = {'vivos': .2, 'fleurs': .15, 'minilibrispeech': .1, DOMAIN_SOURCE: .1, PSEUDO_SOURCE: .2,
                          EVERYDAY_PSEUDO_SOURCE: .25}
DISTILL_SPLITS = {'train': THREE_SOURCES + (DOMAIN_SOURCE, PSEUDO_SOURCE),
                  'val': THREE_SOURCES + (DOMAIN_SOURCE, FOOTBALL_VAL_SOURCE), 'test': THREE_SOURCES}
DISTILL_SELECTION = 'football-val-cer-improvement-and-vivos-fleurs-news-val-cer-within-1pt'
DISTILL3_SELECTION = 'pooled-news-football-val-cer-improvement-and-vivos-fleurs-val-cer-within-1pt'
DISTILL4_PROBABILITIES = {'vivos': .15, 'fleurs': .1, 'minilibrispeech': .05, DOMAIN_SOURCE: .1, PSEUDO_SOURCE: .35,
                          EVERYDAY_PSEUDO_SOURCE: .25}
DISTILL4_SELECTION = 'pooled-news-football-val-cer-and-football-val-cer-improvement-and-vivos-fleurs-val-cer-within-1pt'
DISTILL5_PROBABILITIES = {**DISTILL3_PROBABILITIES, 'minilibrispeech': .05, FOOTBALL_CORRECTED_SOURCE: .05}
DISTILL_RULES = {DISTILL3_RECIPE: (DISTILL3_PROBABILITIES, DISTILL3_SELECTION), DISTILL4_RECIPE: (DISTILL4_PROBABILITIES, DISTILL4_SELECTION),
                 DISTILL5_RECIPE: (DISTILL5_PROBABILITIES, DISTILL3_SELECTION), DISTILL6_RECIPE: (DISTILL5_PROBABILITIES, DISTILL3_SELECTION)}
DISTILL7_PROBABILITIES = {'vivos': .15, 'fleurs': .1, 'minilibrispeech': .05, DOMAIN_SOURCE: .1, PSEUDO_SOURCE: .15, EVERYDAY_PSEUDO_SOURCE: .2,
                          FOOTBALL_CORRECTED_SOURCE: .05, SPORT_PSEUDO_SOURCE: .15, QUIET_SOURCE: .05}
DISTILL_RULES[DISTILL7_RECIPE] = (DISTILL7_PROBABILITIES, DISTILL3_SELECTION)
DOMAIN_TRAIN_CLIPS.update(dict.fromkeys(DISTILL_RECIPES, 81))
PARENT_VOCAB = {FOOTBALL_RECIPE: ACTIVE_VOCAB, PUBLIC_RECIPE: 136, FOOTBALL2_RECIPE: 136, FOOTBALL3_RECIPE: 136,
                **dict.fromkeys(DISTILL_RECIPES, 136)}


def distill_splits(recipe_id):
    if recipe_id in EVERYDAY_RECIPES:
        extra = ((EVERYDAY_PSEUDO_SOURCE,) + ((FOOTBALL_CORRECTED_SOURCE,) if recipe_id in CORRECTED_RECIPES else ())
                 + ((SPORT_PSEUDO_SOURCE, QUIET_SOURCE) if recipe_id == DISTILL7_RECIPE else ()))
        return {**DISTILL_SPLITS, 'train': DISTILL_SPLITS['train'] + extra}
    return DISTILL_SPLITS


def recipe_sources(recipe_id):
    if recipe_id in DISTILL_RECIPES:
        splits = distill_splits(recipe_id)
        return tuple(dict.fromkeys(splits['train'] + splits['val']))
    if recipe_id in DOMAIN_TRAIN_CLIPS:
        return THREE_SOURCES + (DOMAIN_SOURCE,) + (PUBLIC_SOURCES if recipe_id == PUBLIC_RECIPE else ())
    return THREE_SOURCES


def data_identity(payload):
    # Audio paths change during staging; labels, source hashes and split identity must not.
    rows = [{k: v for k, v in row.items() if k != 'path'} for row in payload['items']]
    return hashlib.sha256(json.dumps(rows, sort_keys=True, ensure_ascii=False, separators=(',', ':')).encode()).hexdigest()


def frozen_domain_validation_identity(domain_rows):
    references = [{'sample_id': Path(r['path']).stem, 'audio_sha256': r['extra']['audio_sha256'],
                   'transcript': r['extra']['transcript']} for r in sorted(domain_rows, key=lambda r: Path(r['path']).stem)
                  if r['split'] == 'val']
    return hashlib.sha256(json.dumps(references, ensure_ascii=False, sort_keys=True, separators=(',', ':')).encode()).hexdigest()


def assert_no_split_leakage(rows):
    for a, b in [('train', 'val'), ('train', 'test'), ('val', 'test')]:
        for key in ('group', 'audio_sha256'):
            def values(split):
                return {r[key] if key == 'group' else r['extra'][key] for r in rows if r['split'] == split}
            assert not values(a) & values(b), f'{key} leakage across {a}/{b}'


def validate_distill(recipe, payload, vocab_sha, initial_sha, steps):
    """AI-34 (.claude/CLAUDE.md exception): pseudo labels only in train, every val/test row human; no channel shared with human val/test."""
    assert recipe['seed'] == 1337 and recipe['steps'] == steps == 4000 and recipe['eval_every'] == 500 and recipe['lr'] == 1e-4
    assert recipe['initial_checkpoint_sha256'] == initial_sha == payload['meta']['source_checkpoint_sha256']
    assert recipe['vocab_sha256'] == vocab_sha
    assert recipe['data_identity_sha256'] == data_identity(payload), 'labels/splits/source identity changed'
    probabilities, selection = DISTILL_RULES.get(recipe['id'], (DISTILL_PROBABILITIES, DISTILL_SELECTION))
    assert recipe['selection'] == selection and recipe['sampling_probabilities'] == probabilities
    assert recipe['id'] == DISTILL_RECIPE or payload['meta'].get('football_val_completion_sha256'), 'v2+ need the completed val refs'
    rows = payload['items']
    assert len({r['path'] for r in rows}) == len(rows), 'duplicate audio path'
    for split, sources in distill_splits(recipe['id']).items():
        assert {r['extra']['source'] for r in rows if r['split'] == split} == set(sources), f'{split} sources'
    of = lambda source: [r for r in rows if r['extra']['source'] == source]  # noqa: E731
    news, football = of(DOMAIN_SOURCE), of(FOOTBALL_VAL_SOURCE)
    pseudo, quiet = of(PSEUDO_SOURCE) + of(EVERYDAY_PSEUDO_SOURCE) + of(SPORT_PSEUDO_SOURCE), of(QUIET_SOURCE)
    assert (recipe['id'] == DISTILL7_RECIPE) == bool(quiet) == bool(of(SPORT_PSEUDO_SOURCE))
    assert all(r['split'] == 'train' and r['extra']['transcript'] == '' and r['extra']['label_origin'] == 'TEACHER_QUIET_WINDOW'
               and r['extra']['teacher'] and r['extra']['filter'] for r in quiet), 'quiet windows: train only, empty label, provenance'
    assert collections.Counter(r['split'] for r in news) == {'train': 81, 'val': 10}
    assert all((r['extra']['label_origin'], r['extra']['draft_origin']) == ('human_reviewed_external_asr', 'EXTERNAL_ASR_DRAFT_UNVERIFIED')
               and r['extra']['annotator'].strip() for r in news), 'missing news attestation'
    assert len(football) == 28 and all((r['extra']['label_origin'], r['extra']['draft_origin']) == ('HUMAN_VERIFIED', 'NONE')
                                       and r['extra']['annotator'].strip() for r in football), 'football val must be human typed'
    assert pseudo and all(r['extra']['label_origin'] == 'TEACHER_PSEUDO_LABEL' and r['extra']['teacher'] and r['extra']['filter']
                          for r in pseudo), 'pseudo-label provenance missing'
    digest = frozen_domain_validation_identity(news)
    assert digest == recipe['domain_validation_identity_sha256'] == payload['meta']['domain_validation_identity_sha256'], 'frozen domain references changed'
    assert recipe['frozen_validation_sha256'] == payload['meta']['frozen_validation_sha256']
    excluded = set(payload['meta']['pseudo_excluded_channels'])  # football test v3 channels + football val channels
    assert {r['extra']['channel_id'] for r in football} <= excluded
    corrected = of(FOOTBALL_CORRECTED_SOURCE)
    assert (recipe['id'] in CORRECTED_RECIPES) == bool(corrected)
    verbalized = recipe['id'] in VERBALIZED_RECIPES
    assert recipe.get('reference_normalization') == (NUMBER_NORMALIZATION if verbalized else None)
    if verbalized:  # AI-40: digits read as words in every train label; the original text is kept, val/test refs untouched
        train = [r for r in rows if r['split'] == 'train']
        assert all(not any(c.isdigit() for c in r['extra']['transcript']) for r in train), 'v6 train labels must be verbalized'
        assert all(verbalize(r['extra'].get('transcript_digits', r['extra']['transcript'])) == r['extra']['transcript'] for r in train)
    assert all(r['split'] == 'train' and (r['extra']['label_origin'], r['extra']['draft_origin'])
               == ('human_reviewed_external_asr', 'EXTERNAL_ASR_DRAFT_UNVERIFIED') and r['extra']['annotator'].strip()
               for r in corrected), 'corrected football rows: train only, draft + human attestation'
    assert not {r['extra']['channel_id'] for r in corrected} & excluded, 'channel_id corrected-football leakage'
    held_out = football + [r for r in news if r['split'] == 'val']
    for key in ('video_id', 'channel_id'):
        trained = {r['extra'][key] for r in pseudo + quiet + news + corrected if r['split'] == 'train' and r['extra'].get(key)}
        assert not trained & {r['extra'][key] for r in held_out if r['extra'].get(key)}, f'{key} domain leakage'
    assert not {r['extra']['channel_id'] for r in pseudo + quiet} & excluded, 'channel_id pseudo-label leakage'
    assert_no_split_leakage(rows)


def pooled_val_cer(domains):
    """AI-36: clip-weighted mean of the per-clip CER over news val (10) + football val (28) — same per-clip CER as v1/v2 selection."""
    parts = [domains[s] for s in (DOMAIN_SOURCE, FOOTBALL_VAL_SOURCE)]
    return sum(p['cer'] * p['samples'] for p in parts) / sum(p['samples'] for p in parts)


def distill_selection(domains, baseline, tolerance=.01, pooled=False, football_guard=False):
    assert set(domains) == set(baseline) == set(DISTILL_SPLITS['val'])
    assert all(math.isfinite(v['cer']) and v['cer'] >= 0 for s in (domains, baseline) for v in s.values()), 'invalid validation metrics'
    if pooled:  # v3/v4: news is part of the target, so only VIVOS/FLEURS are guarded; v4 also needs a football val gain
        value = pooled_val_cer(domains)
        football = domains[FOOTBALL_VAL_SOURCE]['cer'] < baseline[FOOTBALL_VAL_SOURCE]['cer']
        return value, (value < pooled_val_cer(baseline) and (football or not football_guard)
                       and all(domains[s]['cer'] <= baseline[s]['cer'] + tolerance for s in ('vivos', 'fleurs')))
    value = domains[FOOTBALL_VAL_SOURCE]['cer']
    eligible = (value < baseline[FOOTBALL_VAL_SOURCE]['cer']
                and all(domains[s]['cer'] <= baseline[s]['cer'] + tolerance for s in ('vivos', 'fleurs', DOMAIN_SOURCE)))
    return value, eligible


def validate_recipe(recipe, payload, vocab_sha, initial_sha, steps):
    if recipe['id'] in DISTILL_RECIPES:
        return validate_distill(recipe, payload, vocab_sha, initial_sha, steps)
    domain = recipe['id'] in DOMAIN_TRAIN_CLIPS
    assert domain or recipe['id'] == 'asr-three-source-v1'
    sources = recipe_sources(recipe['id'])
    public, football2 = recipe['id'] == PUBLIC_RECIPE, recipe['id'] in (FOOTBALL2_RECIPE, FOOTBALL3_RECIPE)
    assert recipe['seed'] == 1337 and recipe['steps'] == steps == (3000 if public else 1000 if football2 else 500 if domain else 2000)
    assert recipe['eval_every'] == (500 if public else 100 if domain else 500)
    assert recipe['initial_checkpoint_sha256'] == initial_sha == payload['meta']['source_checkpoint_sha256']
    assert recipe['vocab_sha256'] == vocab_sha
    assert recipe['data_identity_sha256'] == data_identity(payload), 'labels/splits/source identity changed'
    assert recipe['selection'] == ('all-domain-wer-cer-nonregression-and-domain-wer-cer-improvement' if domain
                                    else 'all-domain-wer-cer-nonregression-and-english-wer-improvement')
    probabilities = recipe['sampling_probabilities']
    assert probabilities == (PUBLIC_PROBABILITIES if public else FOOTBALL2_PROBABILITIES if football2 else dict(zip(sources, (.4, .3, .2, .1) if domain else (.4, .4, .2))))
    rows = payload['items']
    assert len({r['path'] for r in rows}) == len(rows), 'duplicate audio path'
    for split in ('train', 'val', 'test'):
        expected_sources = tuple(s for s in sources if s != DOMAIN_SOURCE) if domain and split == 'test' else sources
        assert {r['extra']['source'] for r in rows if r['split'] == split} == set(expected_sources)
    if domain:
        domain_rows = [r for r in rows if r['extra']['source'] == DOMAIN_SOURCE]
        assert collections.Counter(r['split'] for r in domain_rows) == {'train': DOMAIN_TRAIN_CLIPS[recipe['id']], 'val': 10}
        origins = {('human_reviewed_external_asr', 'EXTERNAL_ASR_DRAFT_UNVERIFIED')}
        if recipe['id'] in (FOOTBALL_RECIPE, PUBLIC_RECIPE, FOOTBALL2_RECIPE, FOOTBALL3_RECIPE):
            origins.add(('HUMAN_VERIFIED', 'NONE'))
        if recipe['id'] == FOOTBALL2_RECIPE:
            origins.add(CREATOR_ORIGIN)  # football: typed from audio, played to the end (football_intake)
        assert all((r['extra']['label_origin'], r['extra']['draft_origin']) in origins
                   and r['extra']['annotator'].strip() for r in domain_rows), 'missing domain attestation/provenance'
        references = [{'sample_id': Path(r['path']).stem, 'audio_sha256': r['extra']['audio_sha256'],
                       'transcript': r['extra']['transcript']} for r in sorted(domain_rows, key=lambda r: Path(r['path']).stem)
                      if r['split'] == 'val']
        digest = hashlib.sha256(json.dumps(references, ensure_ascii=False, sort_keys=True, separators=(',', ':')).encode()).hexdigest()
        assert digest == recipe['domain_validation_identity_sha256'] == payload['meta']['domain_validation_identity_sha256'], 'frozen domain references changed'
        assert recipe['frozen_validation_sha256'] == payload['meta']['frozen_validation_sha256']
        for key in ('video_id', 'channel_id', 'speaker_id'):
            def domain_values(split):
                return {r['extra'][key] for r in domain_rows if r['split'] == split and r['extra'].get(key)}
            assert not domain_values('train') & domain_values('val'), f'{key} domain leakage'
    for a, b in [('train', 'val'), ('train', 'test'), ('val', 'test')]:
        for key in ('group', 'audio_sha256'):
            def values(split):
                return {r[key] if key == 'group' else r['extra'][key] for r in rows if r['split'] == split}
            assert not values(a) & values(b), f'{key} leakage across {a}/{b}'


def check_domain_vocab(recipe_id, source_itos, vocab_itos):
    """Parent symbols keep their IDs; new train-only symbols may only be appended (v1 added exactly '?').

    Parent = parent133, except the football recipe which starts from the active 93-symbol ASR."""
    parent = PARENT_VOCAB.get(recipe_id, 133)
    assert len(source_itos) == parent and list(vocab_itos[:parent]) == list(source_itos)
    assert len(vocab_itos) > parent or recipe_id in (FOOTBALL3_RECIPE,) + DISTILL_RECIPES  # their training text adds no symbol
    if recipe_id == 'asr-domain-replay-v1':
        assert list(vocab_itos[133:]) == ['?']


def sampling_weights(items, probabilities):
    counts = collections.Counter(i.extra['source'] for i in items)
    assert set(counts) == set(probabilities), 'missing or unexpected train source'
    assert all(math.isfinite(p) and p > 0 for p in probabilities.values())
    assert math.isclose(sum(probabilities.values()), 1)
    return [probabilities[i.extra['source']] / counts[i.extra['source']] for i in items]


def guarded_selection(domains, baseline, target='minilibrispeech', sources=None, wer_exempt=()):
    assert target in ('minilibrispeech', DOMAIN_SOURCE)
    sources = sources or (THREE_SOURCES + (DOMAIN_SOURCE,) if target == DOMAIN_SOURCE else THREE_SOURCES)
    assert set(domains) == set(baseline) == set(sources)
    for scores in (domains, baseline):
        assert all(math.isfinite(v[m]) and v[m] >= 0 for v in scores.values() for m in ('wer', 'cer')), 'invalid validation metrics'
    value = sum(v['wer'] for v in domains.values()) / len(domains)
    eligible = (all(domains[s][m] <= baseline[s][m] for s in sources for m in ('wer', 'cer') if not (m == 'wer' and s in wer_exempt))
                and domains[target]['wer'] < baseline[target]['wer']
                and (target != DOMAIN_SOURCE or domains[target]['cer'] < baseline[target]['cer'])
                and value < sum(v['wer'] for v in baseline.values()) / len(baseline))
    return value, eligible


def ctc_steps(samples):
    return (max(0, (samples - 400) // 160 + 1) + 3) // 4


def augment_audio(signal, minimum_steps):
    assert signal.ndim == 1 and signal.numel() >= 400 and torch.isfinite(signal).all()
    speed = (0.9, 1.0, 1.1)[int(torch.randint(3, (1,)).item())]
    length = max(400, round(signal.numel() / speed))
    if ctc_steps(length) >= minimum_steps:
        signal = F.interpolate(signal[None, None], size=length, mode='linear', align_corners=False)[0, 0]
    signal = signal * (0.7 + 0.6 * torch.rand(()))
    if torch.rand(()) < 0.5:
        snr = 20 + 15 * torch.rand(())
        scale = signal.square().mean().sqrt() * 10 ** (-snr / 20)
        signal = signal + torch.randn_like(signal) * scale
    return signal / signal.abs().max().clamp(min=1)


class RobustASRDataset(ASRDataset):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.required = {}
        self.excluded = []
        retained = []
        for item in self.items:
            assert item.split == 'train', 'audio augmentation is train-only'
            text = item.extra['transcript']
            ids = self.vocab.encode(text)
            required = len(ids) + sum(a == b for a, b in zip(ids, ids[1:]))
            if ctc_steps(item.extra['num_samples']) < required:
                self.excluded.append({'path': item.path, 'reason': 'original audio too short for CTC alignment',
                                      'available_steps': ctc_steps(item.extra['num_samples']), 'required_steps': required})
                continue
            self.required[item.path] = required
            retained.append(item)
        self.items = retained
        assert self.items, 'no CTC-feasible training samples'

    def _load_audio(self, path):
        return augment_audio(super()._load_audio(path), self.required[path])


def expand_head(saved, vocab):
    cfg = ModelConfig(**saved['config'])
    old_vocab = saved.get('char_vocab') or saved['metadata']['char_vocab']
    assert vocab.itos[:len(old_vocab)] == old_vocab and vocab.size >= len(old_vocab)
    model = build_model('asr_ctc', replace(cfg, n_chars=vocab.size))
    state = model.state_dict()
    for name, value in saved['state_dict'].items():
        if name in ('head.weight', 'head.bias'):
            state[name][:len(old_vocab)].copy_(value)
        else:
            assert state[name].shape == value.shape
            state[name].copy_(value)
    if vocab.size > len(old_vocab):
        state['head.bias'][len(old_vocab):].fill_(float(saved['state_dict']['head.bias'].min()) - 2)
    model.load_state_dict(state, strict=True)
    return model, replace(cfg, n_chars=vocab.size)


@torch.no_grad()
def evaluate(model, loader, vocab, device, precision, normalize=None):
    model.eval()
    rows = []
    for mel, lengths, _, _, references in loader:
        with torch.autocast(device_type=device.type, dtype=precision, enabled=device.type == 'cuda'):
            lp, output_lengths = model(mel.to(device), lengths.to(device))
        predictions = ctc_greedy_decode(lp.float().cpu(), output_lengths.cpu())
        for reference, ids in zip(references, predictions):
            hypothesis = vocab.decode(ids).strip()
            if normalize:  # AI-40: same text normalisation for the reference and the hypothesis of every model
                reference, hypothesis = normalize(reference), normalize(hypothesis)
            # Preserve raw human reference, including any val/test characters absent from train vocab.
            words, chars = len(reference.split()), len(reference)
            we = edit_distance(reference.split(), hypothesis.split())
            ce = edit_distance(list(reference), list(hypothesis))
            rows.append({'reference': reference, 'hypothesis': hypothesis, 'word_errors': we, 'char_errors': ce,
                         'reference_words': words, 'reference_chars': chars, 'wer': we / max(1, words), 'cer': ce / max(1, chars)})
    assert rows
    return {'samples': len(rows), 'wer': sum(r['wer'] for r in rows) / len(rows),
            'cer': sum(r['cer'] for r in rows) / len(rows),
            # max(1, ...): AI-29 non-speech val has empty references, so its "wer" = words emitted per silent clip.
            'corpus_wer': sum(r['word_errors'] for r in rows) / max(1, sum(r['reference_words'] for r in rows)),
            'corpus_cer': sum(r['char_errors'] for r in rows) / max(1, sum(r['reference_chars'] for r in rows)),
            'predictions': rows}


class BaselineGuardTrainer(Trainer):
    def __init__(self, *args, initial_metric, **kwargs):
        super().__init__(*args, **kwargs)
        self.initial_metric = initial_metric

    def _maybe_save_best(self, metric, best, step):
        return super()._maybe_save_best(metric, self.initial_metric if best is None else best, step)

    def _forward_loss(self, batch):
        loss = super()._forward_loss(batch)
        assert torch.isfinite(loss), 'non-finite CTC loss'
        if self.device.type == 'cuda':
            assert torch.cuda.max_memory_allocated() <= 8 * 1024**3, 'training exceeds8GiB; do not continue'
        return loss


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--manifest', required=True, type=Path)
    parser.add_argument('--initial', required=True, type=Path)
    parser.add_argument('--vocab', required=True, type=Path)
    parser.add_argument('--output', required=True, type=Path)
    parser.add_argument('--steps', type=int, default=4000)
    parser.add_argument('--recipe', type=Path)
    args = parser.parse_args()
    assert args.steps >= 500 and args.steps % 500 == 0, 'steps must include complete500-step validation intervals'
    assert torch.cuda.is_available(), 'real training requires CUDA; no silent CPU fallback'
    output = args.output
    output.mkdir(parents=True, exist_ok=True)
    assert not (output / 'asr_ctc/best.pt').exists(), 'refusing to replace candidate run'
    payload = json.loads(args.manifest.read_text(encoding='utf-8'))
    recipe = json.loads(args.recipe.read_text(encoding='utf-8')) if args.recipe else None
    domain = recipe is not None and recipe['id'] in DOMAIN_TRAIN_CLIPS
    sources = recipe_sources(recipe['id']) if recipe else ('vivos', 'fleurs')
    wer_exempt = ('minilibrispeech',) if recipe and recipe['id'] in (FOOTBALL2_RECIPE, FOOTBALL3_RECIPE) else ()
    distill = recipe is not None and recipe['id'] in DISTILL_RECIPES
    pooled = recipe is not None and recipe['id'] in EVERYDAY_RECIPES
    normalize = verbalize if recipe and recipe.get('reference_normalization') == NUMBER_NORMALIZATION else None

    def select(domains):  # (value, eligible) against the original-model validation baseline
        if distill:
            return distill_selection(domains, baseline, pooled=pooled, football_guard=recipe['id'] == DISTILL4_RECIPE)
        return guarded_selection(domains, baseline, DOMAIN_SOURCE if domain else 'minilibrispeech', sources, wer_exempt)
    assert {i['extra']['source'] for i in payload['items']} == set(sources)
    expected = payload['meta']['source_checkpoint_sha256']
    assert hashlib.sha256(args.initial.read_bytes()).hexdigest() == expected
    if recipe:
        validate_recipe(recipe, payload, hashlib.sha256(args.vocab.read_bytes()).hexdigest(), expected, args.steps)
    set_seed(1337)
    torch.set_num_threads(2)
    precision = torch.bfloat16 if torch.cuda.is_bf16_supported(including_emulation=False) else torch.float16
    precision_name = 'bf16' if precision == torch.bfloat16 else 'fp16'
    device = torch.device('cuda')
    saved = load_checkpoint(str(args.initial))
    vocab = CharVocab(json.loads(args.vocab.read_text(encoding='utf-8'))['chars'])
    source_vocab = CharVocab((saved.get('char_vocab') or saved['metadata']['char_vocab'])[1:])
    if domain:
        check_domain_vocab(recipe['id'], source_vocab.itos, vocab.itos)
    elif recipe:
        assert vocab.itos == source_vocab.itos and vocab.size == 133, 'three-source run must preserve candidate133 head'
    source_model = build_model('asr_ctc', ModelConfig(**saved['config']))
    source_model.load_state_dict(saved['state_dict'])
    model, cfg = expand_head(saved, vocab)
    (output / 'manifests').mkdir(exist_ok=True)
    raw_vocab_path = output / 'asr_ctc'
    raw_vocab_path.mkdir(exist_ok=True)
    (raw_vocab_path / 'vocab.json').write_text(json.dumps({'chars': vocab.itos[1:]}, ensure_ascii=False), encoding='utf-8')
    train = RobustASRDataset(str(args.manifest), 'train', vocab, augment=True)
    val = ReferenceASRDataset(str(args.manifest), 'val', vocab)
    test = ReferenceASRDataset(str(args.manifest), 'test', vocab)
    assert len(train) and len(val) and len(test)

    def domain_loaders(dataset):
        from torch.utils.data import Subset
        return {name: DataLoader(Subset(dataset, [i for i, item in enumerate(dataset.items) if item.extra['source'] == name]),
                                 batch_size=1, num_workers=2, collate_fn=collate_references)
                for name in sources if any(item.extra['source'] == name for item in dataset.items)}

    val_loaders = domain_loaders(val)
    test_loaders = domain_loaders(test)
    counts = collections.Counter(i.extra['source'] for i in train.items)
    probabilities = recipe['sampling_probabilities'] if recipe else {s: 1 / len(sources) for s in sources}
    weights = sampling_weights(train.items, probabilities)
    sampler = WeightedRandomSampler(weights, len(train), replacement=True, generator=torch.Generator().manual_seed(1337))
    loader = DataLoader(train, batch_size=4, sampler=sampler, num_workers=2, persistent_workers=True,
                        pin_memory=True, drop_last=True, collate_fn=collate_ctc)

    def score_domains(network, loaders, vocabulary):
        return {name: evaluate(network, data, vocabulary, device, precision, normalize) for name, data in loaders.items()}

    def brief(domains):
        return {name: {k: v for k, v in values.items() if k != 'predictions'} for name, values in domains.items()}

    history = []
    source_model.to(device)
    baseline = brief(score_domains(source_model, val_loaders, source_vocab))
    source_model.cpu()
    model.to(device)
    expanded = brief(score_domains(model, val_loaders, vocab))
    initial_metric = (pooled_val_cer(baseline) if pooled else baseline[FOOTBALL_VAL_SOURCE]['cer'] if distill
                      else sum(v['wer'] for v in (baseline if domain else expanded).values()) / len(sources))
    if recipe and not domain:
        assert expanded == baseline, 'unchanged133 head must preserve same-GPU baseline'
    history.append({'step': 0, 'phase': 'original_baseline', 'domains': baseline})
    history.append({'step': 0, 'phase': 'expanded_initial', 'domains': expanded, 'selection_wer': initial_metric})
    (output / 'validation_history.json').write_text(json.dumps(history, indent=2), encoding='utf-8')
    print('INITIAL_VALIDATION', json.dumps(history, ensure_ascii=False), flush=True)
    metadata = {'char_vocab': vocab.itos, 'parent_checkpoint_sha256': expected,
                'dataset_meta': payload['meta'], 'selection': 'mean of full VIVOS/FLEURS validation macroWER; test never selects weights',
                'training_exclusions': train.excluded, 'training_domain_counts': dict(counts),
                'augmentation': 'train only: speed0.9/1.0/1.1 with CTC feasibility guard; gain0.7–1.3; white noise SNR20–35dB p0.5; SpecAugment',
                'normalization': 'NFC uppercase/collapse whitespace; preserve human reference text/OOV at evaluation',
                'external_pretrained_used': False, 'youtube_or_whisper_labels_used': False}
    if recipe:
        metadata.update(recipe=recipe, selection=recipe['selection'], sampling_probabilities=probabilities)
    if domain:
        metadata.update(youtube_or_whisper_labels_used=True, label_origin='human_reviewed_external_asr',
                        external_asr_drafts_used=True, unreviewed_pseudo_labels_used=False)
    if distill:  # AI-34: trained from scratch by us earlier; part of the new train labels come from teacher models (distillation)
        metadata.update(label_origin='human + TEACHER_PSEUDO_LABEL (train only)', unreviewed_pseudo_labels_used=True,
                        teacher_models=payload['meta']['pseudo_label_teachers'], pseudo_label_kernel=payload['meta']['pseudo_label_kernel'])
        if recipe['id'] in CORRECTED_RECIPES:  # AI-39: + football clips drafted by an unnamed AI tool, corrected by a person (train only)
            metadata.update(external_asr_drafts_used=True)
        if normalize:  # AI-40
            metadata.update(reference_normalization=NUMBER_NORMALIZATION, train_labels='digits read as words (vi_numbers.verbalize)')
    tcfg = TrainConfig(model='asr_ctc', lr=recipe['lr'] if distill else 3e-5 if domain else 1e-4, weight_decay=.01, batch_size=4, grad_accum=4,
                       max_steps=args.steps, warmup_ratio=.03, precision=precision_name, seed=1337,
                       eval_every=recipe['eval_every'] if recipe else 500, metric_name='wer', ckpt_dir=str(output), log_dir=str(output / 'runs'))
    save_checkpoint(str(output / 'asr_ctc/best.pt'), source_model if domain else model,
                    ModelConfig(**saved['config']) if domain else cfg, {'wer': initial_metric, 'step': 0, 'seed': 1337},
                    metadata={**metadata, 'char_vocab': source_vocab.itos if domain else vocab.itos}, train_cfg=tcfg)
    evaluation_calls = 0

    def metric(network, loaders, _device):
        nonlocal evaluation_calls
        evaluation_calls += 1
        domains = brief(score_domains(network, loaders, vocab))
        value = sum(v['wer'] for v in domains.values()) / len(sources)
        eligible = True
        if recipe:
            value, eligible = select(domains)
        # Rejected metrics return the initial score, which can never replace an eligible best.
        selection_score = value if eligible else initial_metric
        history.append({'step': evaluation_calls * tcfg.eval_every, 'phase': 'finetune', 'domains': domains,
                        'raw_mean_wer': value, 'guard_eligible': eligible, 'selection_wer': selection_score})
        (output / 'validation_history.json').write_text(json.dumps(history, indent=2), encoding='utf-8')
        print('VALIDATION_DOMAINS', json.dumps(history[-1]), flush=True)
        return selection_score

    print('TRAINING', torch.cuda.get_device_name(), 'precision', precision_name, 'chars', source_vocab.size, '->', vocab.size,
          'domains', dict(counts), flush=True)
    torch.cuda.reset_peak_memory_stats()
    started = time.monotonic()
    training = BaselineGuardTrainer(model, loader, val_loaders, tcfg, asr_loss, model_cfg=cfg,
                                    compute_metric=metric, metadata=metadata, initial_metric=initial_metric).train()
    peak = torch.cuda.max_memory_allocated()
    reserved_peak = torch.cuda.max_memory_reserved()
    assert max(peak, reserved_peak) <= 8 * 1024**3, 'training peak exceeds8GiB'
    candidate = load_checkpoint(str(output / 'asr_ctc/best.pt'))
    model.cpu()
    model = build_model('asr_ctc', ModelConfig(**candidate['config'])).to(device)
    model.load_state_dict(candidate['state_dict'])
    selected_vocab = CharVocab((candidate.get('char_vocab') or candidate['metadata']['char_vocab'])[1:])
    (raw_vocab_path / 'vocab.json').write_text(json.dumps({'chars': selected_vocab.itos[1:]}, ensure_ascii=False), encoding='utf-8')
    candidate_val = brief(score_domains(model, val_loaders, selected_vocab))
    # Test is opened for the final paired report, after all checkpoint selection has finished.
    candidate_test = score_domains(model, test_loaders, selected_vocab)
    model.cpu()
    source_model.to(device)
    baseline_test = score_domains(source_model, test_loaders, source_vocab)
    source_model.cpu()
    candidate_mean = sum(v['wer'] for v in candidate_val.values()) / len(sources)
    baseline_mean = sum(v['wer'] for v in baseline.values()) / len(sources)
    report = {'status': 'TRAINING COMPLETE — CANDIDATE ONLY, NOT DEPLOYED', 'seed': 1337,
              'parent_checkpoint_sha256': expected, 'training': training, 'train_config': tcfg.__dict__,
              'training_seconds': time.monotonic() - started, 'gpu': torch.cuda.get_device_name(),
              'peak_vram_bytes': peak, 'peak_vram_reserved_bytes': reserved_peak,
              'baseline_validation': baseline, 'candidate_validation': candidate_val, 'validation_history': history,
              'selected_step': candidate['metrics']['step'],
              'recommended_by_validation': candidate_mean < baseline_mean and candidate_val['vivos']['wer'] <= baseline['vivos']['wer'] + .02,
              'baseline_test': baseline_test, 'candidate_test': candidate_test,
              'vivos_test_threshold_pass': candidate_test['vivos']['cer'] <= .20 and candidate_test['vivos']['wer'] <= .45,
              'checkpoint_sha256': hashlib.sha256((output / 'asr_ctc/best.pt').read_bytes()).hexdigest(),
              'youtube_human_wer_cer': None, 'limitation': 'Read speech still does not certify noisy YouTube performance; frozen video human references remain required.'}
    if recipe:
        report.update(recipe=recipe, recommended_by_validation=select(candidate_val)[1],
                      baseline_retained=candidate['metrics']['step'] == 0)
    if domain:
        report.update(label_origin='human_reviewed_external_asr', selected_vocab_size=selected_vocab.size,
                      domain_validation_scope='Previously inspected fixed10 development clips; no independent domain test',
                      limitation='Only15minutes domain train/5minutes development validation; no final real-video quality claim. Full30s clip validation differs from the cached20s production-window diagnostic.')
    (output / 'asr_robust_report.json').write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')
    print('FINAL', json.dumps({k: report[k] for k in ['status', 'selected_step', 'recommended_by_validation', 'vivos_test_threshold_pass', 'peak_vram_bytes']}), flush=True)


if __name__ == '__main__':
    main()
