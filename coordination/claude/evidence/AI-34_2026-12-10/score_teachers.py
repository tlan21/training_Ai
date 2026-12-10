"""AI-34 phase 1: score zero-shot teachers vs the active asr_ctc on the registered human-transcribed tests.

  ai-core/.venv/Scripts/python.exe coordination/claude/evidence/AI-34_2026-12-10/score_teachers.py <kaggle output dir>

Two scorers, both applied identically to every system:
  registered = lm_tune.score (NFC upper + whitespace, punctuation kept) — the exact AI-27/AI-30 numbers;
  lexical    = same after removing punctuation from reference AND hypothesis (Whisper punctuates differently from the annotators).
Paired bootstrap CI95 (2000, seed 1337) of per-clip ΔCER teacher − active. Active hypotheses are decoded once on CPU (greedy, as
inference-service) and cached in D:/tmp/ai34/active_hyps.jsonl. Also: CER between the two teachers per clip (phase-2 agreement filter).
"""
import io, json, re, sys, unicodedata
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(REPO / "dist/kaggle/kernel-asr-domain-replay"))
from lm_tune import acoustic, score  # noqa: E402
from football_intake import cer, normalize  # noqa: E402

sys.stdout.reconfigure(encoding="utf-8")
EVAL = Path("D:/tmp/ai34/eval_ds")
out_dir = Path(sys.argv[1])
items = [json.loads(l) for l in (EVAL / "eval_items.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
key = lambda r: (r["set"], r["id"])

cache = Path("D:/tmp/ai34/active_hyps.jsonl")
if not cache.exists():
    import zipfile
    zf = zipfile.ZipFile(EVAL / "eval_audio.zip")
    rows_of, _ = acoustic(REPO / "ai-core/checkpoints/asr_ctc/best.pt")
    with open(cache, "w", encoding="utf-8") as f:
        for n, it in enumerate(items):
            f.write(json.dumps({"set": it["set"], "id": it["id"], "text": rows_of(io.BytesIO(zf.read(it["member"])))[1]}, ensure_ascii=False) + "\n")
            if n % 200 == 0:
                print("active", n, len(items), flush=True)
systems = {"active_asr_ctc_7c497d43": {key(r): r["text"] for r in map(json.loads, cache.read_text(encoding="utf-8").splitlines())}}
for f in sorted(out_dir.glob("hyps_*.jsonl")):
    systems[f.stem[5:]] = {key(r): r["text"] for r in map(json.loads, f.read_text(encoding="utf-8").splitlines())}

PUNCT = re.compile(r"[^\w\s]", re.UNICODE)
lex = lambda s: " ".join(PUNCT.sub(" ", unicodedata.normalize("NFC", s).upper()).replace("_", " ").split())
report = {"scorers": {"registered": "lm_tune.score (AI-27/AI-30)", "lexical": "punctuation removed from ref and hyp"}}
for name in ("football", "vivos_test", "fleurs_test"):
    sub = [i for i in items if i["set"] == name]
    res, per = {}, {}
    for sysname, hyps in systems.items():
        h = [hyps.get(key(i), "") for i in sub]
        c, w, cs = score(sub, h)
        cl, wl, csl = score([{**i, "ref": lex(i["ref"])} for i in sub], [lex(x) for x in h])
        res[sysname] = {"cer": round(c, 4), "wer": round(w, 4), "cer_lex": round(cl, 4), "wer_lex": round(wl, 4), "missing": sum(key(i) not in hyps for i in sub)}
        per[sysname] = (np.array(cs), np.array(csl))
    base = per["active_asr_ctc_7c497d43"]
    for sysname in systems:
        if sysname.startswith("active"):
            continue
        for k, idx in (("delta_cer", 0), ("delta_cer_lex", 1)):
            d = per[sysname][idx] - base[idx]
            rng = np.random.default_rng(1337)
            res[sysname][k] = round(float(d.mean()), 4)
            res[sysname][k + "_ci95"] = [round(float(x), 4) for x in np.quantile([rng.choice(d, len(d)).mean() for _ in range(2000)], [.025, .975])]
    teachers = [s for s in systems if not s.startswith("active")]
    if len(teachers) == 2:
        a, b = (systems[t] for t in teachers)
        agree = [cer(lex(a.get(key(i), "")) or "-", lex(b.get(key(i), ""))) for i in sub]
        res["teacher_agreement_cer_lex"] = {"mean": round(float(np.mean(agree)), 4), "share_below_0.15": round(float(np.mean(np.array(agree) < .15)), 4)}
    report[name] = {"n": len(sub), **res}
    print(name, json.dumps(res, ensure_ascii=False), flush=True)
summary = out_dir / "summary.json"
if summary.exists():
    report["runtime"] = json.loads(summary.read_text(encoding="utf-8"))
dest = Path(__file__).parent / "teacher_eval_report.json"
dest.write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")
print("written", dest)
