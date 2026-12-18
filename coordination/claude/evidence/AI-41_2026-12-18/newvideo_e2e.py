"""AI-41 after deploying beam + LM ASR (AI-API v3.6, gateway API 0.18.2): the user's test video Nl7dazc3Blk (downloaded 2026-12-18 for
"hãy tải 1 video về để tôi test thử") through the real pipeline; then counts stored segments carrying draft_text (Mongo, in-container creds). Upload via the CMS API (title CLAUDE-QA → training_origin test, INT-71 rule), wait for the job, save the subtitles.

  python coordination/claude/evidence/AI-41_2026-12-18/newvideo_e2e.py <video.mp4> <out.json>
"""
import json, os, subprocess, sys, time
from pathlib import Path
import requests

sys.stdout.reconfigure(encoding="utf-8")
GATEWAY = os.environ.get("E2E_GATEWAY_URL", "http://127.0.0.1:8000")
EMAIL, PASSWORD = os.environ.get("E2E_CMS_EMAIL", "admin@local"), os.environ.get("E2E_CMS_PASSWORD", "admin123")
video, out = Path(sys.argv[1]), Path(sys.argv[2])
TITLE = "CLAUDE-QA ASR c74f7ede + LM — Bình luận trước trận Việt Nam vs Jordan"
DESC = ("Kiểm thử ASR AI-41 (giải mã beam + LM). Nguồn: kênh YouTube \"edm hay\", "
        "https://www.youtube.com/watch?v=Nl7dazc3Blk (Creative Commons Attribution).")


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
out.write_text(json.dumps({"video_id": vid, "source": "https://www.youtube.com/watch?v=Nl7dazc3Blk", "seconds": round(time.time() - t0),
                           "job": job, "subtitles": subs}, ensure_ascii=False, indent=1), encoding="utf-8")
print("job", job.get("status"), "segments", len(subs.get("segments") or []), "transcript_quality", subs.get("transcript_quality"))
mongo = ("const s=db.getSiblingDB('video_ai').subtitles.findOne({video_id:'%s'});"
         "print(JSON.stringify({segments:s.segments.length,with_draft:s.segments.filter(x=>x.draft_text).length,"
         "first:s.segments.slice(0,3).map(x=>({text:x.text,draft_text:x.draft_text}))}))" % vid)
res = subprocess.run(["docker", "exec", "video-ai-mongo-1", "sh", "-c",
                      'mongosh -u "$MONGO_INITDB_ROOT_USERNAME" -p "$MONGO_INITDB_ROOT_PASSWORD" --quiet --eval "$0"', mongo],
                     capture_output=True, text=True, encoding="utf-8")
stored = json.loads(res.stdout.strip().splitlines()[-1]) if res.returncode == 0 else {"error": res.stderr[-300:]}
data = json.loads(out.read_text(encoding="utf-8"))
data["mongo_draft_check"] = stored
out.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
print("mongo", json.dumps(stored, ensure_ascii=False)[:400])
