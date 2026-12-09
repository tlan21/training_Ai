"""INT-71: upload real videos (manifest.json) through the CMS API in batches, then set category + attribution metadata.

  python coordination/claude/evidence/INT-71_2026-12-09/seed.py [--batches N]

Resumable: state.json records every upload immediately, so a rerun continues where it stopped. A batch starts only when the
processing queue is idle and C: has >= 3 GB free. AI summaries are NOT approved (editor review stays with a human).
"""
import argparse, json, os, pathlib, shutil, sys, time
import requests

sys.stdout.reconfigure(encoding="utf-8")
ROOT = pathlib.Path(__file__).parent
GATEWAY = os.environ.get("E2E_GATEWAY_URL", "http://127.0.0.1:8000")
EMAIL, PASSWORD = os.environ.get("E2E_CMS_EMAIL", "admin@local"), os.environ.get("E2E_CMS_PASSWORD", "admin123")
BATCH, MIN_FREE = 10, 3 * 1024**3
ap = argparse.ArgumentParser()
ap.add_argument("--batches", type=int, default=99)
args = ap.parse_args()

items = json.load(open(ROOT / "manifest.json", encoding="utf-8"))["items"]
state_path = ROOT / "state.json"
state = json.load(open(state_path, encoding="utf-8")) if state_path.exists() else {}
save = lambda: state_path.write_text(json.dumps(state, ensure_ascii=False, indent=1), encoding="utf-8")
log = lambda *a: print(time.strftime("%H:%M:%S"), *a, flush=True)


def session():
    r = requests.post(f"{GATEWAY}/api/auth/login", json={"email": EMAIL, "password": PASSWORD}, timeout=30)
    r.raise_for_status()
    s = requests.Session()
    s.headers["Authorization"] = "Bearer " + r.json()["access_token"]
    return s


def jobs(s, video_id=None):
    r = s.get(f"{GATEWAY}/api/cms/jobs", params={"video_id": video_id} if video_id else None, timeout=30)
    r.raise_for_status()
    return r.json()


for batch in range(args.batches):
    todo = [it for it in items if it["key"] not in state][:BATCH]
    if not todo:
        log("all items uploaded"); break
    free = shutil.disk_usage("C:/").free
    if free < MIN_FREE:
        log(f"STOP: C: free {free / 1024**3:.1f} GB < 3 GB"); sys.exit(2)
    s = session()
    while any(j["status"] in ("pending", "running") for j in jobs(s)):
        log("queue busy, waiting"); time.sleep(30)
    categories = {c["name"]: c["id"] for c in s.get(f"{GATEWAY}/api/cms/categories", timeout=30).json()}
    log(f"batch {batch + 1}: {len(todo)} videos, C: free {free / 1024**3:.1f} GB")
    for it in todo:
        with open(it["file"], "rb") as f:
            r = s.post(f"{GATEWAY}/api/cms/videos", data={"title": it["title"], "description": it["description"]},
                       files={"file": (os.path.basename(it["file"]), f, "video/mp4")}, timeout=900)
        r.raise_for_status()
        state[it["key"]] = {"video_id": r.json()["video"]["id"], "uploaded_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"), "status": "uploaded"}
        save(); log("uploaded", it["key"], state[it["key"]]["video_id"])
    deadline = time.time() + 3 * 3600
    pending = {it["key"] for it in todo}
    while pending and time.time() < deadline:
        time.sleep(20)
        s = session()                                    # tokens are short-lived; batches can take an hour
        for it in [i for i in todo if i["key"] in pending]:
            st = state[it["key"]]
            js = jobs(s, st["video_id"])
            status = js[0]["status"] if js else ""
            if status not in ("completed", "failed"):
                continue
            pending.discard(it["key"])
            st["job"] = status
            if status == "failed":
                st["status"], st["error"] = "failed", js[0].get("error_message")
                save(); log("FAILED", it["key"], st["error"]); continue
            c = s.put(f"{GATEWAY}/api/cms/videos/{st['video_id']}/category", json={"category_id": categories[it["category"]]}, timeout=30)
            m = s.put(f"{GATEWAY}/api/cms/videos/{st['video_id']}", json={"title": it["title"], "description": it["description"], "hashtags": []}, timeout=30)
            st["status"] = "published" if c.ok and m.ok else f"meta_error category={c.status_code} metadata={m.status_code}"
            save(); log(st["status"], it["key"], it["category"])
    if pending:
        log("TIMEOUT waiting for", sorted(pending)); sys.exit(3)
log("done", {k: v["status"] for k, v in state.items()})
