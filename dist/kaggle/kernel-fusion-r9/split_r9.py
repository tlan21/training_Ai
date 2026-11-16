"""AI-32: fixed train/val split of the 40 news videos, written BEFORE any label exists (evaluation_plan §2.1 "Vòng 9").

val = the 3 round-8 val videos (kept) + 1 new video from each train channel that has no val video yet, drawn with seed 1337
(stratified by channel) -> 8 val videos. Everything else = train. Test videos are not in here (held-out channels).

  python split_r9.py <highlight_news_v1/intake_report.json> <highlight_news_v2/selection.json> <out split_r9.json>
"""
import json
import random
import sys

V1_CHANNEL = {  # round-8 videos -> org (from minigpt_real_video_20261015/sources.json, AI-19)
    'UZH4d1_NlI8': 'dcsvn', 'ObICsjyzHhU': 'dcsvn', 'y9_TESYEbmA': 'dcsvn', 'yAu3Zc3UNxQ': 'hytv', 'oA0w-t5xVgg': 'hytv',
    'QwKr8x7kfuo': 'lstv', 'TvUBN0XbMBA': 'lstv', 'JgqIdGgo948': 'phuloi', 'qc1mZSHcvB0': 'lamdong', 'uV0sdwHCBtw': 'spiderum'}
SEED = 1337


def main(v1_report, v2_selection, out):
    v1 = json.load(open(v1_report, encoding='utf-8'))['split']
    new = [p for p in json.load(open(v2_selection, encoding='utf-8'))['picked'] if p['group'] == 'train']
    val = list(v1['val'])
    covered = {V1_CHANNEL[v] for v in val}
    rng = random.Random(SEED)
    for org in sorted({p['org'] for p in new} - covered):
        val.append(rng.choice(sorted(p['id'] for p in new if p['org'] == org)))
    train = sorted(set(v1['train']) | {p['id'] for p in new} - set(val))
    split = {'rule': 'evaluation_plan §2.1 Vòng 9: v1 val kept + 1/channel for uncovered train channels, seed 1337',
             'val': sorted(val), 'train': train,
             'org': {**V1_CHANNEL, **{p['id']: p['org'] for p in new}}}
    assert len(split['val']) == 8 and len(train) + len(val) == 40, (len(val), len(train))
    json.dump(split, open(out, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('val', split['val'])


if __name__ == '__main__':
    main(*sys.argv[1:])
