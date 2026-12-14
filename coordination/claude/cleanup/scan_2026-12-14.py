"""AI-08 round 5 step 1 (read-only): size + file count + newest mtime of every top-level entry in D:/data_training_ai,
and how many tracked files in the repo mention its name (git grep -l). Output: scan_2026-12-14.json (sorted by size)."""
import json
import os
import subprocess
import sys
import time

ROOTS, REPO = ("D:/data_training_ai", "D:/tmp"), "E:/traning_ai"


def walk(p):
    n = size = 0
    newest = os.path.getmtime(p)
    if os.path.isfile(p):
        return 1, os.path.getsize(p), newest
    for r, _, fs in os.walk(p):
        for f in fs:
            try:
                st = os.stat(os.path.join(r, f))
            except OSError:
                continue
            n, size, newest = n + 1, size + st.st_size, max(newest, st.st_mtime)
    return n, size, newest


rows = []
for ROOT in ROOTS:
  for name in sorted(os.listdir(ROOT)):
    n, size, newest = walk(os.path.join(ROOT, name))
    refs = subprocess.run(["git", "-C", REPO, "grep", "-l", "-F", name], capture_output=True, text=True).stdout.split()
    rows.append({"root": ROOT, "name": name, "bytes": size, "files": n, "newest": time.strftime("%Y-%m-%d", time.localtime(newest)),
                 "git_refs": len(refs), "ref_examples": refs[:4]})
    print(f"{size / 2**20:10.1f} MiB {n:7d} files {rows[-1]['newest']} refs {len(refs):3d}  {name}", flush=True)
rows.sort(key=lambda r: -r["bytes"])
json.dump({"roots": ROOTS, "scanned_at": time.strftime("%Y-%m-%dT%H:%M:%S"), "rows": rows},
          open(sys.argv[1], "w", encoding="utf-8"), ensure_ascii=False, indent=1)
