"""AI-08 round 5 step 3: delete ONLY the user-approved groups (user 2026-12-14 "xóa B và D") listed in CLEANUP_2026-12-14.json.

  PYTHONUTF8=1 python coordination/claude/cleanup/execute_2026-12-14.py > coordination/claude/cleanup/execute_2026-12-14.log

Before each path: file count + bytes must equal the manifest; group B additionally: every FLAC whose id is "ok" in
evidence/AI-34_2026-12-10/phase2_selection.json must match its recorded sha256 (the Kaggle dataset asr-pseudo-audio-v1 copy).
Any mismatch → stop without deleting that path.
"""
import hashlib, json, os, shutil, sys
from pathlib import Path

HERE = Path(__file__).parent
APPROVED = ("B", "D")
manifest = json.loads((HERE / "CLEANUP_2026-12-14.json").read_text(encoding="utf-8"))
sel = json.loads((HERE.parent / "evidence/AI-34_2026-12-10/phase2_selection.json").read_text(encoding="utf-8"))
ok_sha = {i["id"]: i["flac_sha256"] for i in sel["items"] if i["status"] == "ok"}


def count(p):
    n = s = 0
    for r, _, fs in os.walk(p):
        for f in fs:
            n, s = n + 1, s + os.path.getsize(os.path.join(r, f))
    return n, s


total = 0
for g in APPROVED:
    for e in manifest[g]:
        p = Path(e["path"])
        assert p.is_dir() and str(p).startswith(("D:\\tmp\\", "D:/tmp/")) and len(p.parts) >= 3, p  # never a root
        n, s = count(p)
        if (n, s) != (e["files"], e["bytes"]):
            print("STOP count/bytes changed", p, n, s, e); sys.exit(1)
        if g == "B":
            flacs = {f.stem: f for f in p.glob("*.flac")}
            bad = [k for k, h in ok_sha.items() if k not in flacs or hashlib.sha256(flacs[k].read_bytes()).hexdigest() != h]
            if bad:
                print("STOP sha mismatch", bad[:5]); sys.exit(1)
            print("B sha ok", len(ok_sha), "files; extra (not in ok list):", sorted(set(flacs) - set(ok_sha)), flush=True)
        shutil.rmtree(p)
        assert not p.exists()
        total += s
        print("deleted", g, p, n, "files", s, "bytes", flush=True)
print("TOTAL deleted bytes", total, "free D:", shutil.disk_usage("D:/").free)
