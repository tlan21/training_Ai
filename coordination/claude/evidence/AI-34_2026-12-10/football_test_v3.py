"""AI-34: football test v3 = v2 (59 clips) with the human completions applied, then re-score every system on it.

  ai-core/.venv/Scripts/python.exe coordination/claude/evidence/AI-34_2026-12-10/football_test_v3.py

Completions from ref_completion_received.json (annotator khoatm, machine_text_shown=false). Rules (recorded per clip in
football_test_v3.json): typed text wins over the radio answer (fb_vLB4Dj_V4ss_01541 had none, fb_uTG9wbjfczo_00086 said "complete" but typed
an ending); a 'start' field that only says "thiếu phần cuối" is a note, not speech (fb_vLB4Dj_V4ss_00634); 'middle' additions without a
position cannot be placed → those clips are excluded until the position is known. New ref = normalize(start + ref + end) with the same
normalize as the intake (NFC upper, whitespace). Scores: same registered + punctuation-free scorers and paired CI95 as score_teachers.py.
"""
import json, re, sys, unicodedata
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(REPO / "dist/kaggle/kernel-asr-domain-replay"))
from lm_tune import score  # noqa: E402
from football_intake import normalize  # noqa: E402

sys.stdout.reconfigure(encoding="utf-8")
HERE = Path(__file__).parent
items = [i for i in map(json.loads, Path("D:/tmp/ai34/eval_ds/eval_items.jsonl").read_text(encoding="utf-8").splitlines()) if i["set"] == "football"]
answers = {a["id"]: a for a in json.loads((HERE / "ref_completion_received.json").read_text(encoding="utf-8"))["answers"]}
NOTE_NOT_SPEECH = re.compile(r"^\s*thiếu phần (đầu|cuối|giữa)\s*$", re.IGNORECASE)
test, log = [], []
for it in items:
    a = answers.get(it["id"])
    add = {k: v for k, v in (a or {}).get("add", {}).items() if not NOTE_NOT_SPEECH.match(v)}
    if "middle" in add:
        log.append({"id": it["id"], "change": "excluded: middle addition without position"}); continue
    if a and a["answer"] == "unclear":
        log.append({"id": it["id"], "change": "excluded: annotator marked unclear"}); continue
    ref = normalize(" ".join(x for x in (add.get("start", ""), it["ref"], add.get("end", "")) if x))
    change = "completed " + "+".join(sorted(add)) if add else ("checked complete" if a else "unchanged (not suspected)")
    test.append({**it, "ref": ref, "ref_v2": it["ref"], "change": change})
    log.append({"id": it["id"], "change": change})
(HERE / "football_test_v3.json").write_text(json.dumps({"source": "football v2 (AI-30) + AI-34 human completions (khoatm, no machine text)",
                                                         "clips": [{k: t[k] for k in ("id", "group", "ref", "ref_v2", "change")} for t in test],
                                                         "log": log}, ensure_ascii=False, indent=1), encoding="utf-8")
P = re.compile(r"[^\w\s]")
lex = lambda s: " ".join(P.sub(" ", unicodedata.normalize("NFC", s).upper()).replace("_", " ").split())
systems = {"active_asr_ctc_7c497d43": HERE / "kaggle_v3/hyps_active_asr_ctc_7c497d43.jsonl",
           "phowhisper_large": HERE / "kaggle_v3/hyps_phowhisper_large.jsonl",
           "whisper_large_v3": HERE / "kaggle_v3/hyps_whisper_large_v3.jsonl",
           "whisper_large_v3_vad": HERE / "kaggle_v4/hyps_whisper_large_v3_vad.jsonl"}
report, per = {"n": len(test), "changes": {c: sum(l["change"] == c for l in log) for c in sorted({l["change"] for l in log})}}, {}
for name, f in systems.items():
    hyp = {r["id"]: r["text"] for r in map(json.loads, f.read_text(encoding="utf-8").splitlines()) if r["set"] == "football"}
    h = [hyp[t["id"]] for t in test]
    c, w, cs = score(test, h)
    cl, wl, csl = score([{**t, "ref": lex(t["ref"])} for t in test], [lex(x) for x in h])
    report[name] = {"cer": round(c, 4), "wer": round(w, 4), "cer_lex": round(cl, 4), "wer_lex": round(wl, 4),
                    "median_cer_lex": round(float(np.median(csl)), 4)}
    per[name] = np.array(csl)
for name in systems:
    if name.startswith("active"):
        continue
    d = per[name] - per["active_asr_ctc_7c497d43"]
    rng = np.random.default_rng(1337)
    report[name]["delta_cer_lex"] = round(float(d.mean()), 4)
    report[name]["delta_cer_lex_ci95"] = [round(float(x), 4) for x in np.quantile([rng.choice(d, len(d)).mean() for _ in range(2000)], [.025, .975])]
(HERE / "football_v3_report.json").write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")
print(json.dumps(report, ensure_ascii=False, indent=1))
