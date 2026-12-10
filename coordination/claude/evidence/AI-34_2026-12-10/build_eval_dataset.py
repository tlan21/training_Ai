"""AI-34 phase 1: pack the registered human-transcribed ASR tests into one private Kaggle dataset for zero-shot teacher eval.

  python coordination/claude/evidence/AI-34_2026-12-10/build_eval_dataset.py

Same items/refs as dist/kaggle/kernel-asr-domain-replay/eval_asr_tests.py (AI-27/AI-30): football v2 = received_v1 + received_v2
split 'val' (59 clips, 9 held-out channels), VIVOS test 760, FLEURS test 857. Output D:/tmp/ai34/eval_ds/{eval_audio.zip, eval_items.jsonl,
dataset-metadata.json}. Only test audio — nothing here is ever used for training.
"""
import hashlib, json, sys, zipfile
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
D = Path("D:/data_training_ai")
OUT = Path("D:/tmp/ai34/eval_ds")
OUT.mkdir(parents=True, exist_ok=True)
items = []
with zipfile.ZipFile(OUT / "eval_audio.zip", "w", zipfile.ZIP_STORED) as z:
    for rel in ("received_v1", "received_v2"):
        for a in json.loads((D / f"football_asr_sources/{rel}/intake/approved.json").read_text(encoding="utf-8")):
            if a["split"] != "val":
                continue
            member = f"football/{Path(a['path']).name}"
            z.write(a["path"], member)
            items.append({"set": "football", "id": a["sample_id"], "member": member, "ref": a["extra"]["transcript"], "group": a.get("group")})
    vz = zipfile.ZipFile(D / "kaggle_vivos_ds/vivos_waves.zip")
    for i in json.loads((D / "data/manifests/vivos.json").read_text(encoding="utf-8"))["items"]:
        if i["split"] != "test":
            continue
        p = Path(i["path"])
        member = f"vivos/{p.name}"
        z.writestr(member, vz.read(f"vivos_waves/{p.parent.name}/{p.name}"))
        items.append({"set": "vivos_test", "id": p.stem, "member": member, "ref": i["extra"]["transcript"], "group": p.parent.name})
    R = D / "asr_robust/kaggle_dataset"
    fz = zipfile.ZipFile(R / "fleurs_audio.zip")
    for i in json.loads((R / "asr_robust_manifest.json").read_text(encoding="utf-8"))["items"]:
        if i["extra"]["source"] != "fleurs" or i["split"] != "test":
            continue
        member = f"fleurs/{Path(i['path']).name}"
        z.writestr(member, fz.read(i["path"]))
        items.append({"set": "fleurs_test", "id": Path(i["path"]).stem, "member": member, "ref": i["extra"]["transcript"], "group": None})
(OUT / "eval_items.jsonl").write_text("".join(json.dumps(i, ensure_ascii=False) + "\n" for i in items), encoding="utf-8")
(OUT / "dataset-metadata.json").write_text(json.dumps({"title": "ASR teacher eval v1", "id": "traininghighlight/asr-teacher-eval-v1",
                                                       "licenses": [{"name": "other"}]}, indent=1), encoding="utf-8")
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
print({s: sum(i["set"] == s for i in items) for s in ("football", "vivos_test", "fleurs_test")},
      {p.name: sha(p) for p in (OUT / "eval_audio.zip", OUT / "eval_items.jsonl")})
