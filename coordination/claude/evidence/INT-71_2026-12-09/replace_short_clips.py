"""INT-71 (user 2026-12-09 "thay"): replace published AI-compilation clips shorter than 30 s with the first min(60 s, duration).

  python coordination/claude/evidence/INT-71_2026-12-09/replace_short_clips.py

Order per video: create new clip → wait until cut (draft) → publish → only then hide the old one (CMS DELETE = status rejected; the row
stays, so interactions already recorded on it remain exportable). state.json keeps the old clip under "replaced".
"""
import json, os, pathlib, sys, time
import requests

sys.stdout.reconfigure(encoding="utf-8")
ROOT = pathlib.Path(__file__).parent
GATEWAY = os.environ.get("E2E_GATEWAY_URL", "http://127.0.0.1:8000")
EMAIL, PASSWORD = os.environ.get("E2E_CMS_EMAIL", "admin@local"), os.environ.get("E2E_CMS_PASSWORD", "admin123")
MIN_SECONDS = 30
items = {it["key"]: it for it in json.load(open(ROOT / "manifest.json", encoding="utf-8"))["items"]}
state_path = ROOT / "state.json"
state = json.load(open(state_path, encoding="utf-8"))
save = lambda: state_path.write_text(json.dumps(state, ensure_ascii=False, indent=1), encoding="utf-8")
log = lambda *a: print(time.strftime("%H:%M:%S"), *a, flush=True)


def session():
    r = requests.post(f"{GATEWAY}/api/auth/login", json={"email": EMAIL, "password": PASSWORD}, timeout=30)
    r.raise_for_status()
    s = requests.Session()
    s.headers["Authorization"] = "Bearer " + r.json()["access_token"]
    return s


def clip_of(s, st, clip_id):
    return next((c for c in s.get(f"{GATEWAY}/api/cms/clips", params={"video_id": st["video_id"]}, timeout=30).json() if c["id"] == clip_id), None)


s = session()
for key, st in state.items():
    if st.get("clip_source") != "auto_highlights" or st.get("clip_status") != "published":
        continue
    old = clip_of(s, st, st["clip_id"])
    seconds = float(old["end_time"]) - float(old["start_time"])
    if seconds >= MIN_SECONDS:
        continue
    duration = float(s.get(f"{GATEWAY}/api/cms/videos/{st['video_id']}", timeout=30).json().get("duration_seconds") or 60)
    r = s.post(f"{GATEWAY}/api/cms/clips", json={"video_id": st["video_id"], "title": items[key]["title"], "start_time": 0, "end_time": min(60.0, duration)}, timeout=60)
    r.raise_for_status()
    new_id = r.json()["id"]
    log("new clip", key, new_id, f"(old {seconds:.0f}s)")
    for _ in range(90):
        time.sleep(10)
        s = session()
        clip = clip_of(s, st, new_id)
        if clip and clip["status"] != "processing":
            break
    if not clip or clip["status"] != "draft":
        log("SKIP: new clip not ready", key, clip and clip["status"]); continue
    p = s.post(f"{GATEWAY}/api/cms/clips/{new_id}/publish", timeout=30)
    if not p.ok:
        log("SKIP: publish failed", key, p.status_code); continue
    d = s.delete(f"{GATEWAY}/api/cms/clips/{st['clip_id']}", timeout=30)
    st["replaced"] = {"clip_id": st["clip_id"], "seconds": round(seconds, 1), "hide_status": d.status_code}
    st.update(clip_id=new_id, clip_source="first_60s", clip_status="published")
    save(); log("replaced", key, f"old hidden {d.status_code}")
log("done", {k: v["replaced"] for k, v in state.items() if v.get("replaced")})
