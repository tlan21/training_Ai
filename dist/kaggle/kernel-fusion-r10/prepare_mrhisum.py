"""AI-33 step 1: stream Mr.HiSum videos -> production per-second features + Most Replayed weak labels (registered §2.1 "Vòng 10").

Per candidate (order = select_mrhisum.candidates): metadata via yt-dlp -> needs `heatmap` and 121-300 s -> download 360p into --tmp
-> production extract (prepare_news.extract: ingest preprocess + Siamese vision + audio) -> <out>/feat/<id>.pt -> delete mp4 + scratch.
Resumable: every decision is appended to <out>/index.jsonl and skipped on restart.
Pass 1 caps each group at 500; pass 2 (only if a group ran out) lets the other group fill up to 1,000 total.

  cd inference-service && set PYTHONPATH=..\\ai-core;. && python ..\\dist\\kaggle\\kernel-fusion-r10\\prepare_mrhisum.py \\
      --meta D:/data_training_ai/mrhisum/metadata.csv --vocab D:/data_training_ai/mrhisum/yt8m_vocabulary.csv \\
      --ingest ../backend/ingest-worker/main.py --tmp C:/tmp/mrhisum_dl --out D:/data_training_ai/mrhisum
"""
import argparse
import importlib.util
import json
import shutil
import time
from pathlib import Path

import torch
import yt_dlp

HERE = Path(__file__).resolve().parent


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


sel = load("select_mrhisum", HERE / "select_mrhisum.py")
prep = load("prepare_news", HERE.parent / "kernel-fusion-r8" / "prepare_news.py")


def one(ydl, ingest, vid, group, tmp, out):
    """-> status record; writes <out>/feat/<vid>.pt when usable."""
    info = ydl.extract_info(f"https://www.youtube.com/watch?v={vid}", download=False)
    hm, dur = info.get("heatmap"), info.get("duration") or 0
    if not hm:
        return {"status": "skip: no heatmap"}
    if not 121 <= dur <= 300:
        return {"status": f"skip: duration {dur}"}
    ydl.process_ie_result(info, download=True)
    vision, audio, category, _ = prep.extract(ingest, tmp / f"{vid}.mp4", tmp / f"{vid}_work")
    n = min(len(vision), len(audio))
    labels, score = sel.heatmap_labels(hm, n)
    torch.save({"name": vid, "group": group, "vision": torch.tensor(vision[:n]), "audio": torch.tensor(audio[:n]),
                "labels": torch.tensor(labels), "replay_score": torch.tensor(score), "heatmap": hm,
                "label_status": "WEAK_PUBLIC", "vit_category": category}, out / "feat" / f"{vid}.pt")
    return {"status": "ok", "seconds": n, "positives": sum(v == 1 for v in labels), "title": info.get("title"),
            "channel": info.get("channel"), "license": info.get("license"), "view_count": info.get("view_count")}


def main():
    ap = argparse.ArgumentParser()
    for a in ("--meta", "--vocab", "--ingest", "--tmp", "--out"):
        ap.add_argument(a, required=True)
    args = ap.parse_args()
    ingest = load("ingest", args.ingest)
    prep.registry.load_all()
    if prep.registry.stub_mode:
        raise SystemExit(f"need real checkpoints: {prep.registry.load_error}")
    out, tmp = Path(args.out), Path(args.tmp)
    (out / "feat").mkdir(parents=True, exist_ok=True)
    tmp.mkdir(parents=True, exist_ok=True)
    index_path = out / "index.jsonl"
    done = [json.loads(x) for x in index_path.read_text(encoding="utf-8").splitlines()] if index_path.exists() else []
    seen = {d["youtube_id"] for d in done}
    ok = {"news": 0, "football": 0}
    for d in done:
        ok[d["group"]] += d["status"] == "ok"
    g = sel.groups(args.meta, args.vocab)
    ydl = yt_dlp.YoutubeDL({"quiet": True, "no_warnings": True, "noprogress": True, "outtmpl": str(tmp / "%(id)s.%(ext)s"),
                            "format": "bv*[height<=360]+ba[ext=m4a]/b[height<=360]", "merge_output_format": "mp4",
                            "sleep_interval": 1})
    total = 2 * sel.PER_GROUP
    with index_path.open("a", encoding="utf-8") as index:
        for fill in (False, True):
            for group, row in sel.candidates(g):
                other = "football" if group == "news" else "news"
                cap = total - ok[other] if fill else sel.PER_GROUP
                vid = row["youtube_id"]
                if sum(ok.values()) >= total or vid in seen or ok[group] >= cap:
                    continue
                seen.add(vid)
                t0 = time.time()
                try:
                    rec = one(ydl, ingest, vid, group, tmp, out)
                except Exception as e:              # removed/private video, network error -> recorded, next one
                    if shutil.disk_usage(tmp).free < 200 << 20:   # our disk, not the video: stop, do not record
                        raise SystemExit(f"disk almost full while processing {vid} (not recorded) — free space, rerun: {e}")
                    if "HTTP Error 403" in str(e):  # YouTube blocking us / stale yt-dlp, not the video: stop, do not record
                        raise SystemExit(f"HTTP 403 on {vid} (not recorded) — update yt-dlp or wait, rerun: {e}")
                    rec = {"status": f"skip: {type(e).__name__}: {str(e)[:160]}"}
                for p in tmp.glob(f"{vid}*"):       # our own download + scratch only
                    shutil.rmtree(p) if p.is_dir() else p.unlink()
                ok[group] += rec["status"] == "ok"
                rec = {"youtube_id": vid, "group": group, "mrhisum_id": row["video_id"], **rec,
                       "fetched_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "secs": round(time.time() - t0)}
                index.write(json.dumps(rec, ensure_ascii=False) + "\n")
                index.flush()
                print(f"{ok['news']}+{ok['football']} {group} {vid}: {rec['status']} ({rec['secs']}s)", flush=True)
    print("DONE", ok, flush=True)


if __name__ == "__main__":
    main()
