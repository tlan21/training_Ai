"""INT-71: per-user view of what the Two-Tower v2 training pipeline will see (read-only, uses the real ai_core labeler).

  python interaction_report.py <bundle_dir> [names.json]

names.json (optional, local only): {"usr_…": "username", "vid_…": "title"}. Prints, per client user: raw events by type, events kept
after cleaning, and the ttv2-labels-v2 label of every (user, video) pair with the longest watch (seconds / clip-or-video length).
Output names real users: keep it on the terminal / D:/tmp, never commit it.
"""
import collections, json, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[4] / "ai-core"))
from ai_core.training.datasets.product_interactions import clean, item_seconds, label, load_export  # noqa: E402

sys.stdout.reconfigure(encoding="utf-8")
export = load_export(sys.argv[1])
names = json.load(open(sys.argv[2], encoding="utf-8")) if len(sys.argv) > 2 else {}
cleaned = clean(export)
labels = {(l.user_id, l.video_id): l.positive for l in label(cleaned)}
raw = collections.defaultdict(collections.Counter)
for row in export.interactions:
    raw[row["user_id"]][row["interaction_type"]] += 1
kept, longest = collections.Counter(), {}
for row in cleaned.interactions:
    kept[row["user_id"]] += 1
    key = (row["user_id"], row["video_id"])
    if row["interaction_type"] == "watch_time" and float(row.get("duration_watched") or 0) >= longest.get(key, (-1, 0))[0]:
        longest[key] = (float(row.get("duration_watched") or 0), item_seconds(export, row))

print(f"snapshot {export.snapshot_at:%Y-%m-%d %H:%M} UTC · events {len(export.interactions)} · kept {len(cleaned.interactions)} · dropped {cleaned.dropped}")
for uid in sorted(raw, key=lambda u: -kept[u]):
    pairs = sorted(((vid, pos) for (u, vid), pos in labels.items() if u == uid), key=lambda x: not x[1])
    pos = sum(p for _, p in pairs)
    print(f"\n== {names.get(uid, uid)}  raw {dict(raw[uid])}  kept {kept[uid]}  labels +{pos} / -{len(pairs) - pos}")
    for vid, p in pairs:
        secs, length = longest.get((uid, vid), (None, None))
        seen = f"xem {secs:.0f}s / {length:.0f}s ({secs / length:.0%})" if secs is not None and length else "(thích/lưu/bỏ qua)"
        print(f"   {'THÍCH' if p else 'KHÔNG'}  {names.get(vid, vid)[:60]:60}  {seen}")
