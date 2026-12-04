"""AI-08 round 4: delete ONLY the approved manifest paths (groups on argv). Before each delete re-check against the manifest:
A = sha256 of path and of kept copy both equal the recorded sha; B/C = per-file sha256 equal to the recorded list;
E (no per-file sha) = file count + total bytes unchanged. Any mismatch -> stop. Resumable (already-gone paths are skipped).
  python execute_2026-11-25.py CLEANUP_2026-11-25.json A B C E
"""
import hashlib
import json
import os
import sys


def sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''):
            h.update(b)
    return h.hexdigest()


def files(path):
    if os.path.isfile(path):
        return [path]
    return sorted(os.path.join(r, f) for r, _, fs in os.walk(path) for f in fs)


man = json.load(open(sys.argv[1], encoding='utf-8'))
freed = 0
for g in sys.argv[2:]:
    for it in man['groups'][g]['items']:
        path, kept, rec = it['path'], it['kept_copy'], it.get('sha256')
        if not os.path.exists(path):
            print(f'{g} already gone {path}', flush=True)
            continue
        fl = files(path)
        if not fl and os.path.isdir(path):              # resume: files gone, empty tree left
            for r, _, _ in os.walk(path, topdown=False):
                os.rmdir(r)
            print(f'{g} removed empty dirs {path}', flush=True)
            continue
        if len(fl) != it['files'] or sum(os.path.getsize(f) for f in fl) != it['bytes']:
            sys.exit(f'STOP size/count changed: {path}')
        if isinstance(rec, str):                        # group A duplicate
            if sha(path) != rec or sha(kept) != rec:
                sys.exit(f'STOP duplicate no longer identical: {path} / {kept}')
        elif isinstance(rec, dict):                     # groups B/C: recorded per-file sha
            if {os.path.relpath(f, path): sha(f) for f in fl} != rec:
                sys.exit(f'STOP file content changed: {path}')
        for f in fl:
            os.remove(f)
        if os.path.isdir(path):                         # now-empty subdirs bottom-up, then the dir itself; never a parent
            for r, _, _ in os.walk(path, topdown=False):
                os.rmdir(r)
        freed += it['bytes']
        print(f'{g} deleted {len(fl):6d} files {it["bytes"]:>14,} B  {path}', flush=True)
print(f'FREED {freed:,} B')
