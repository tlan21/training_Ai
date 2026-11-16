"""AI-32 survey: YouTube Creative Commons filter, broader Vietnamese news queries -> pool size per channel. Read-only (no download)."""
import json
import subprocess
import sys
import time
import urllib.parse

QUERIES = ["thời sự " + p for p in ["Hà Nội", "Hồ Chí Minh", "Hải Phòng", "Đà Nẵng", "Cần Thơ", "Huế", "Quảng Ninh", "Thanh Hóa", "Nghệ An", "Hà Tĩnh", "Quảng Trị", "Quảng Ngãi", "Gia Lai", "Đắk Lắk", "Khánh Hòa", "Lâm Đồng", "Đồng Nai", "Tây Ninh", "Vĩnh Long", "Đồng Tháp", "An Giang", "Cà Mau", "Lào Cai", "Tuyên Quang", "Thái Nguyên", "Phú Thọ", "Bắc Ninh", "Hưng Yên", "Ninh Bình", "Lai Châu", "Điện Biên", "Sơn La", "Cao Bằng", "Lạng Sơn"]]
out = {"searched_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "filter": "YouTube Creative Commons (sp=EgIwAQ==)", "queries": {}}
for q in QUERIES:
    url = "https://www.youtube.com/results?search_query=" + urllib.parse.quote_plus(q) + "&sp=EgIwAQ%3D%3D"
    r = subprocess.run([sys.executable, "-m", "yt_dlp", "--flat-playlist", "--playlist-end", "60", "-J", url], capture_output=True, timeout=900)
    d = json.loads(r.stdout or b"{}")
    out["queries"][q] = [{"id": e.get("id"), "title": e.get("title"), "channel": e.get("channel"), "channel_id": e.get("channel_id"),
                          "duration": e.get("duration")} for e in d.get("entries", [])]
    print(len(out["queries"][q]), flush=True)
json.dump(out, open("D:/tmp/ai32/search_province.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
