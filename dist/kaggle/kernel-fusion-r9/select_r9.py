"""AI-32 step 1: pick the round-9 news videos by the rule registered in .claude/evaluation_plan.md §2.1 "Vòng 9" (no download).

Pool = CC-filtered search snapshots in pool order. A candidate is eligible when its own yt-dlp metadata says: CC BY license,
300-1500 s, Vietnamese title (has Vietnamese diacritics), channel_id in the group's allow-list, id never used before.
Round-robin over the group's orgs in allow-list order, per-org cap; test orgs never feed train/val.

  python select_r9.py <search.json> <search_province.json> <used_ids_file...> --out <selection.json>
"""
import json
import re
import subprocess
import sys
import time

CC = 'Creative Commons Attribution license (reuse allowed)'
VI = re.compile(r'[ăâđêôơưàáạảãằắặẳẵầấậẩẫèéẹẻẽềếệểễìíịỉĩòóọỏõồốộổỗờớợởỡùúụủũừứựửữỳýỵỷỹ]', re.I)
YT_ID = re.compile(r'(?<![A-Za-z0-9_-])([A-Za-z0-9_-]{11})(?![A-Za-z0-9_-])')
GROUPS = {  # group -> (n, per-org cap, org -> channel_ids) ; org order = round-robin order
    'train': (30, 6, {'dcsvn': ['UCy_UfqIh-ckEHHnSoabhBoA'], 'hytv': ['UCJLLK4X5smjNiB3TgBaxqRg'], 'lstv': ['UCJcPERudmipXzapmx0qQxww'],
                      'phuloi': ['UCT_OjlUMg6DolhXZ7Q3jeyA'], 'lamdong': ['UC3iYWq51SM1d0IJsijvjyUw'], 'nghean': ['UCgeQezjQQi43YaBFWD5vUyQ'],
                      'congthuong': ['UCfJb13P1cwuuHs5osogpTIg']}),
    'test': (10, 3, {'sggp': ['UC6BENb97B-9QXIOCjbW9Lvw', 'UCcYAUt0vaYYcFGU_KgM7UZg'], 'vtv24': ['UCabsTV34JwALXKGMqHpvUiA'],
                     'ninhbinh': ['UC5f8cTTrO3oXmQjjeIjtn_Q'], 'thvl': ['THVL'], 'vitv': ['UCdSofsgg8Vl6Q3MkVqV244g']}),
}


def meta(vid):
    r = subprocess.run([sys.executable, '-m', 'yt_dlp', '-J', '--skip-download', '--no-warnings', f'https://www.youtube.com/watch?v={vid}'],
                       capture_output=True, timeout=180)
    return json.loads(r.stdout) if r.returncode == 0 and r.stdout else None


def main():
    args, out = sys.argv[1:sys.argv.index('--out')], sys.argv[sys.argv.index('--out') + 1]
    pool, seen = [], set()
    for f in args[:2]:
        for es in json.load(open(f, encoding='utf-8'))['queries'].values():
            for e in es:
                if e['id'] not in seen:
                    seen.add(e['id'])
                    pool.append(e)
    used = set()
    for f in args[2:]:
        used |= set(YT_ID.findall(open(f, encoding='utf-8').read()))
    org_of = {cid: (g, org) for g, (_, _, orgs) in GROUPS.items() for org, cids in orgs.items() for cid in cids}
    queues = {g: {org: [] for org in orgs} for g, (_, _, orgs) in GROUPS.items()}
    rejected, cache = [], {}
    for e in pool:
        if e['id'] in used or not e.get('duration') or not 300 <= e['duration'] <= 1500:
            continue
        cid = e.get('channel_id')
        if cid is None:  # flat listing returned no channel: resolve from the video's own metadata
            m = cache[e['id']] = meta(e['id'])
            cid = m.get('channel_id') if m else None
            if m and 'THVL' in (m.get('channel') or ''):
                cid = 'THVL'
        if cid in org_of:
            g, org = org_of[cid]
            queues[g][org].append(e)
    picked = []
    for g, (n, cap, orgs) in GROUPS.items():
        taken = {org: 0 for org in orgs}
        while sum(taken.values()) < n and any(queues[g][o] and taken[o] < cap for o in orgs):
            for org in orgs:
                if sum(taken.values()) >= n:
                    break
                while queues[g][org] and taken[org] < cap:
                    e = queues[g][org].pop(0)
                    m = cache.get(e['id']) or meta(e['id'])
                    why = ('metadata unavailable' if not m else 'license ' + str(m.get('license')) if m.get('license') != CC
                           else f"duration {m.get('duration')}" if not 300 <= (m.get('duration') or 0) <= 1500
                           else 'title not Vietnamese' if not VI.search(m.get('title') or '') else None)
                    if why:
                        rejected.append({'id': e['id'], 'group': g, 'org': org, 'reason': why})
                        continue
                    picked.append({'id': e['id'], 'title': m['title'], 'channel': m.get('channel'), 'channel_id': m.get('channel_id'),
                                   'duration': m['duration'], 'license': m['license'], 'upload_date': m.get('upload_date'),
                                   'group': g, 'org': org})
                    taken[org] += 1
                    print(g, org, e['id'], m['duration'], flush=True)
                    break
    json.dump({'rule': '.claude/evaluation_plan.md §2.1 Vòng 9 (2026-11-16)', 'selected_at': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()),
               'used_ids_excluded': len(used), 'picked': picked, 'rejected': rejected,
               'counts': {g: {o: sum(p['group'] == g and p['org'] == o for p in picked) for o in orgs} for g, (_, _, orgs) in GROUPS.items()}},
              open(out, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)


if __name__ == '__main__':
    main()
