"""AI-34 after promotion: one brand-new 5-min football video through the real pipeline (user 2026-12-14 "hãy tải 1 video 5 phút hoàn toàn
mới để kiểm thử"). Upload via the CMS API (title CLAUDE-QA → training_origin test, INT-71 rule), wait for the job, save the subtitles.

  python coordination/claude/evidence/AI-34_2026-12-10/newvideo_e2e.py <video.mp4> <out.json>
"""
import json, os, sys, time
from pathlib import Path
import requests

sys.stdout.reconfigure(encoding="utf-8")
GATEWAY = os.environ.get("E2E_GATEWAY_URL", "http://127.0.0.1:8000")
EMAIL, PASSWORD = os.environ.get("E2E_CMS_EMAIL", "admin@local"), os.environ.get("E2E_CMS_PASSWORD", "admin123")
video, out = Path(sys.argv[1]), Path(sys.argv[2])
TITLE = "CLAUDE-QA ASR a0e54b66 — U22 Việt Nam vs U22 Campuchia (5 phút)"
DESC = ("Kiểm thử ASR AI-34 sau khi thay model. Nguồn: kênh YouTube \"Bóng Đá 24h\", "
        "https://www.youtube.com/watch?v=XAIf3GDFPKA (Creative Commons Attribution), 5 phút đầu.")


def session():
    r = requests.post(f"{GATEWAY}/api/auth/login", json={"email": EMAIL, "password": PASSWORD}, timeout=30)
    r.raise_for_status()
    s = requests.Session()
    s.headers["Authorization"] = "Bearer " + r.json()["access_token"]
    return s


s = session()
with video.open("rb") as f:
    r = s.post(f"{GATEWAY}/api/cms/videos", data={"title": TITLE, "description": DESC},
               files={"file": (video.name, f, "video/mp4")}, timeout=900)
r.raise_for_status()
vid, t0 = r.json()["video"]["id"], time.time()
print("uploaded", vid, flush=True)
job = {}
while time.time() - t0 < 3600:
    time.sleep(15)
    js = session().get(f"{GATEWAY}/api/cms/jobs", params={"video_id": vid}, timeout=30).json()
    job = js[0] if js else {}
    print(f"{time.time() - t0:5.0f}s", job.get("status"), job.get("current_stage"), job.get("progress"), flush=True)
    if job.get("status") in ("completed", "failed"):
        break
subs = session().get(f"{GATEWAY}/api/videos/{vid}/subtitles", timeout=30).json()
out.write_text(json.dumps({"video_id": vid, "source": "https://www.youtube.com/watch?v=XAIf3GDFPKA", "seconds": round(time.time() - t0),
                           "job": job, "subtitles": subs}, ensure_ascii=False, indent=1), encoding="utf-8")
print("job", job.get("status"), "segments", len(subs.get("segments") or []), "transcript_quality", subs.get("transcript_quality"))
