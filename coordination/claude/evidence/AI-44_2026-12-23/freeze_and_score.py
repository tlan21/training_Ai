"""AI-44: freeze the human export, then score v6 vs v7 ONCE (gate in TASKS §AI-44, script fixed before any transcript exists).

  PY=ai-core/.venv/Scripts/python.exe; S=coordination/claude/evidence/AI-44_2026-12-23/freeze_and_score.py
  PYTHONUTF8=1 $PY $S freeze <export.json>          → realworld_v2_received.json (byte copy) + realworld_v2_test.json; commit both
  PYTHONUTF8=1 $PY $S score <v7 best.pt> <sha256 of realworld_v2_test.json> → gate_report.json (refuses to run twice)
  PYTHONUTF8=1 $PY $S selftest

Greedy decoding for both, lex(verbalize(.)) on both sides. Bootstrap resamples VIDEOS (2000, seed 1337); statistic = mean per-clip ΔCER.
"""
import hashlib, io, json, re, sys, unicodedata
from pathlib import Path

import numpy as np

HERE, REPO = Path(__file__).resolve().parent, Path(__file__).resolve().parents[4]
CLIPS = Path("D:/data_training_ai/realworld_v2/clips")
ACTIVE = REPO / "ai-core/checkpoints/asr_ctc/best.pt"
V6, V7 = "4d2c35df0e6ca7bddeaab1431ccafebd5a2512f3c4a6b9519969ab2a2e697392", "96529365d1d6d277714d8ff81aa7934ee142e3166a6c76d91c06c3076ecf95d0"
MARGIN, MIN_DONE, MIN_CHANNELS, MIN_QUIET = .02, 36, 18, 8
sha = lambda b: hashlib.sha256(b).hexdigest()  # noqa: E731
load = lambda p: json.loads(Path(p).read_text(encoding="utf-8"))  # noqa: E731


def ci95(delta, videos):
    """Percentile CI of mean(delta) when whole videos are resampled."""
    delta, videos = np.asarray(delta, float), np.asarray(videos)
    names = sorted(set(videos))
    total, count = np.array([delta[videos == v].sum() for v in names]), np.array([(videos == v).sum() for v in names])
    pick = np.random.default_rng(1337).integers(0, len(names), (2000, len(names)))
    return [float(x) for x in np.quantile(total[pick].sum(1) / count[pick].sum(1), [.025, .975])]


def freeze(export):
    test = HERE / "realworld_v2_test.json"
    assert not test.exists(), "already frozen"
    raw, sel = Path(export).read_bytes(), load(HERE / "selection.json")
    e = json.loads(raw.decode("utf-8"))
    assert e["schema"] == "ai44-realworld-v2-transcripts" and e["page_shows_machine_text"] is False
    assert e["rater_attests_no_ai"] is True, "rater did not attest that no AI was used: ask before scoring"
    ans = {a["id"]: a for a in e["answers"]}
    assert len(ans) == len(e["answers"]) and set(ans) == {c["id"] for c in sel["clips"]}, "clip ids differ from the selection"
    open_ = [i for i, a in ans.items() if a["answer"] not in ("done", "no_vi", "unclear") or a["answer"] == "done" and not a["text"].strip()]
    assert not open_, f"unfinished clips: {open_}"
    (HERE / "realworld_v2_received.json").write_bytes(raw)
    clips = [{**c, "answer": ans[c["id"]]["answer"], "ref": ans[c["id"]]["text"].strip() if ans[c["id"]]["answer"] == "done" else ""} for c in sel["clips"]]
    test.write_text(json.dumps({"name": "realworld_v2", "label_origin": "HUMAN_VERIFIED", "annotator": e["rater"], "source_export_sha256": sha(raw),
                                "use": "test only, never train/val/tuning", "clips": clips}, ensure_ascii=False, indent=1), encoding="utf-8")
    print({k: sum(c["answer"] == k for c in clips) for k in ("done", "no_vi", "unclear")}, "sha256", sha(test.read_bytes()))


def score(candidate, frozen_sha):
    out = HERE / "gate_report.json"
    assert not out.exists(), "already scored once"
    test = HERE / "realworld_v2_test.json"
    assert sha(test.read_bytes()) == frozen_sha, "test changed after freezing"
    assert sha(ACTIVE.read_bytes()) == V6 and sha(Path(candidate).read_bytes()) == V7
    clips = load(test)["clips"]
    done, quiet = ([c for c in clips if c["answer"] == k] for k in ("done", "no_vi"))
    valid = len(done) >= MIN_DONE and len({c["video"] for c in done}) >= MIN_CHANNELS and len(quiet) >= MIN_QUIET  # one video per channel
    sizes = {"done": len(done), "done_channels": len({c["video"] for c in done}), "no_vi": len(quiet), "unclear": len(clips) - len(done) - len(quiet)}
    assert valid, f"test not valid, nothing scored: {sizes}"
    sys.path[:0] = [str(REPO / "dist/kaggle/kernel-asr-domain-replay"), str(REPO / "ai-core")]
    from lm_tune import acoustic, score as cer_wer
    from ai_core.data.vi_numbers import verbalize
    punct = re.compile(r"[^\w\s]")
    lexv = lambda s: " ".join(punct.sub(" ", unicodedata.normalize("NFC", verbalize(s)).upper()).replace("_", " ").split())  # noqa: E731
    audio = {}
    for c in done + quiet:
        audio[c["id"]] = (CLIPS / f"{c['id']}.wav").read_bytes()
        assert sha(audio[c["id"]]) == c["wav_sha256"], c["id"]
    hyp, cer, rep = {}, {}, {"test_sha256": frozen_sha, "v6": V6, "v7": V7, "decoder": "greedy (both)", "sizes": sizes, "margin": MARGIN}
    for role, ckpt in (("v6", ACTIVE), ("v7", Path(candidate))):
        rows_of, _ = acoustic(ckpt)
        hyp[role] = {i: rows_of(io.BytesIO(b))[1] for i, b in audio.items()}
        c, w, per = cer_wer([{"ref": lexv(x["ref"])} for x in done], [lexv(hyp[role][x["id"]]) for x in done])
        cer[role] = np.array(per)
        rep[role + "_result"] = {"cer": round(c, 4), "wer": round(w, 4), "cer_by_group": {
            g: round(float(cer[role][[x["group"] == g for x in done]].mean()), 4) for g in "SDN" if any(x["group"] == g for x in done)},
            "quiet_chars": sum(len(hyp[role][x["id"]].replace(" ", "")) for x in quiet), "quiet_with_output": sum(bool(hyp[role][x["id"]].strip()) for x in quiet)}
    delta = cer["v7"] - cer["v6"]
    lo, hi = ci95(delta, [x["video"] for x in done])
    rep["delta_cer"], rep["delta_cer_ci95"] = round(float(delta.mean()), 4), [round(lo, 4), round(hi, 4)]
    rep["gate"] = {"1_non_inferior": hi <= MARGIN, "2_quiet_half": rep["v7_result"]["quiet_chars"] <= .5 * rep["v6_result"]["quiet_chars"]}
    rep["gate"]["PASS"] = all(rep["gate"].values())
    rep["clips"] = [{"id": x["id"], "group": x["group"], "answer": x["answer"], "ref": x["ref"], "v6": hyp["v6"][x["id"]], "v7": hyp["v7"][x["id"]]} for x in done + quiet]
    out.write_text(json.dumps(rep, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps({k: v for k, v in rep.items() if k != "clips"}, ensure_ascii=False, indent=1))


def selftest():
    assert np.allclose(ci95([.01] * 6, list("aabbcc")), [.01, .01])
    lo, hi = ci95([-1, -1, 1, 1], list("aabb"))  # clips of one video move together
    assert (lo, hi) == (-1, 1)
    print("OK")


{"freeze": freeze, "score": score, "selftest": selftest}[sys.argv[1]](*sys.argv[2:])
