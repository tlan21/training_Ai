"""INT-71: give every seeded video (state.json status meta_ok) one published clip so it reaches the Client feed.

  python coordination/claude/evidence/INT-71_2026-12-09/publish_clips.py

Clip = AI highlight compilation (auto_highlights); if the video has no usable AI segment (422) → first min(60 s, duration).
Resumable via state.json (clip_id / clip_status per item). Summaries are not approved here.
"""
import json, os, pathlib, sys, time
import requests

sys.stdout.reconfigure(encoding="utf-8")
ROOT = pathlib.Path(__file__).parent
GATEWAY = os.environ.get("E2E_GATEWAY_URL", "http://127.0.0.1:8000")
EMAIL, PASSWORD = os.environ.get("E2E_CMS_EMAIL", "admin@local"), os.environ.get("E2E_CMS_PASSWORD", "admin123")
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


s = session()
for key, st in state.items():
    if st.get("status") != "meta_ok" or st.get("clip_id"):
        continue
    title = items[key]["title"]
    r = s.post(f"{GATEWAY}/api/cms/clips", json={"video_id": st["video_id"], "title": title, "auto_highlights": True}, timeout=60)
    st["clip_source"] = "auto_highlights"
    if r.status_code == 422:
        duration = s.get(f"{GATEWAY}/api/cms/videos/{st['video_id']}", timeout=30).json().get("duration_seconds") or 60
        r = s.post(f"{GATEWAY}/api/cms/clips", json={"video_id": st["video_id"], "title": title, "start_time": 0, "end_time": min(60.0, float(duration))}, timeout=60)
        st["clip_source"] = "first_60s"
    if not r.ok:
        st["clip_status"] = f"create_error {r.status_code}"; save(); log("clip create failed", key, r.status_code, r.text[:200]); continue
    st["clip_id"], st["clip_status"] = r.json()["id"], "processing"
    save(); log("clip requested", key, st["clip_source"], st["clip_id"])

deadline = time.time() + 2 * 3600
while time.time() < deadline:
    waiting = [k for k, st in state.items() if st.get("clip_status") == "processing"]
    if not waiting:
        break
    time.sleep(20)
    s = session()
    for key in waiting:
        st = state[key]
        clips = s.get(f"{GATEWAY}/api/cms/clips", params={"video_id": st["video_id"]}, timeout=30).json()
        clip = next((c for c in clips if c["id"] == st["clip_id"]), None)
        if not clip or clip["status"] == "processing":
            continue
        if clip["status"] == "draft":
            p = s.post(f"{GATEWAY}/api/cms/clips/{st['clip_id']}/publish", timeout=30)
            st["clip_status"] = "published" if p.ok else f"publish_error {p.status_code}"
        else:
            st["clip_status"] = clip["status"]
        save(); log(st["clip_status"], key)
log("done", {k: (v.get("clip_source"), v.get("clip_status")) for k, v in state.items() if v.get("clip_id")})
