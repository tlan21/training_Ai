"""AI-33 step 2: pack the 1,000 Mr.HiSum per-video feature files into one Kaggle dataset file (registered §2.1 "Vòng 10").

val = 100 videos, 50 per group, drawn with seed 1337 from the sorted ids of each group; the rest = train. Labels = WEAK_PUBLIC.
  python build_mrhisum_dataset.py D:/data_training_ai/mrhisum D:/data_training_ai/mrhisum/kaggle_ds
Writes <out>/mrhisum_features_1000.pt ({'train': [...], 'val': [...]} halves like highlight_features_140.pt) + split_mrhisum.json.
"""
import json
import random
import sys
from pathlib import Path

import torch

SEED, N_VAL_PER_GROUP = 1337, 50


def main(src, out):
    src, out = Path(src), Path(out)
    rows = [json.loads(x) for x in (src / "index.jsonl").read_text(encoding="utf-8").splitlines()]
    ok = {r["youtube_id"]: r["group"] for r in rows if r["status"] == "ok"}
    assert len(ok) == 1000, len(ok)
    rng = random.Random(SEED)
    val = set()
    for g in ("news", "football"):
        val |= set(rng.sample(sorted(v for v, gg in ok.items() if gg == g), N_VAL_PER_GROUP))
    data = {"train": [], "val": []}
    for vid in sorted(ok):
        f = torch.load(src / "feat" / f"{vid}.pt", map_location="cpu", weights_only=False)
        n = f["labels"].shape[0]
        assert f["vision"].shape == (n, 256) and f["audio"].shape[0] == n and f["label_status"] == "WEAK_PUBLIC", vid
        data["val" if vid in val else "train"].append({"name": vid, "group": f["group"], "vision": f["vision"],
                                                        "audio": f["audio"], "labels": f["labels"]})
    out.mkdir(parents=True, exist_ok=True)
    torch.save(data, out / "mrhisum_features_1000.pt")
    split = {"rule": "evaluation_plan §2.1 Vòng 10: val 50/group, seed 1337 on sorted ids", "label_status": "WEAK_PUBLIC",
             "val": sorted(val), "train": sorted(set(ok) - val), "group": ok}
    (out / "split_mrhisum.json").write_text(json.dumps(split, indent=1), encoding="utf-8")
    sec = {k: sum(h["labels"].shape[0] for h in v) for k, v in data.items()}
    pos = {k: round(float(sum((h["labels"] == 1).sum() for h in v) / max(1, sec[k])), 4) for k, v in data.items()}
    print({k: len(v) for k, v in data.items()}, "seconds", sec, "positive rate", pos)


if __name__ == "__main__":
    main(*sys.argv[1:])
