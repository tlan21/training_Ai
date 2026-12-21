"""AI-43 (Kaggle GPU): TEACHER_PSEUDO_LABEL for CC BY sports speech (source A) + non-Vietnamese / no-speech audio (source B) — the AI-36
kernel with the SAME teachers, windows and keep filter; added (TASKS §AI-43, registered before any decode): Whisper large-v3 language
detection per window, and every REJECTED window that is quiet — P(vi) < 0.05, or (checker VAD transcript empty AND teacher max
no_speech_prob ≥ 0.8) — saved as FLAC with an empty label (quiet_labels.jsonl, provenance QUIET_WINDOW). Kept windows are exactly the v2 rule.

Each video → non-overlapping 20 s windows (the shape the filter was calibrated on: 20 s football test clips). Per window:
  teacher  = vinai/PhoWhisper-large (CTranslate2 float16), decode as phase 1 (vi, beam 5, no VAD, no previous-text conditioning);
  checker  = openai/whisper-large-v3 + Silero VAD + hallucination_silence_threshold 2 s (phase-1 kernel v4 decode);
  keep iff  max compression_ratio ≤ 2.4, min avg_logprob ≥ −1.0, max no_speech_prob ≤ 0.6, 3–25 chars/s (Pho text, window seconds),
            no outro/subscribe text in either transcript, CER(Pho→Whisper) < 0.15 (punctuation-free, uppercase NFC).
Thresholds were fixed before any pseudo-label existed (TASKS AI-34, 2026-12-10). Outputs (/kaggle/working, written incrementally):
  windows/<video>_<k>.flac (kept only), pseudo_labels.jsonl (kept, with provenance), all_windows.jsonl (every window's features), summary.json.
"""
import io, json, os, re, shutil, subprocess, sys, time, unicodedata, hashlib
from pathlib import Path

if os.environ.get("AI34_CUDA12") != "1":   # same CUDA-12 runtime fix as the phase-1 kernel (v3)
    subprocess.run([sys.executable, "-m", "pip", "install", "-q", "faster-whisper>=1.1", "nvidia-cublas-cu12", "nvidia-cudnn-cu12==9.*"], check=True)
    import nvidia.cublas.lib, nvidia.cudnn.lib  # noqa: E401
    os.environ["LD_LIBRARY_PATH"] = ":".join([list(m.__path__)[0] for m in (nvidia.cublas.lib, nvidia.cudnn.lib)] + [os.environ.get("LD_LIBRARY_PATH", "")])
    os.environ["AI34_CUDA12"] = "1"
    os.execv(sys.executable, [sys.executable] + sys.argv)
import numpy as np  # noqa: E402
import soundfile as sf  # noqa: E402
from faster_whisper import WhisperModel  # noqa: E402

ROOT, WORK = Path("/kaggle/input"), Path("/kaggle/working")
(WORK / "windows").mkdir(exist_ok=True)
selection = json.loads(next(ROOT.rglob("selection.json")).read_text(encoding="utf-8"))
channel = {i["id"]: i["channel"] for i in selection["items"]}
files = sorted(ROOT.rglob("*.opus"))
assert files and shutil.which("ffmpeg"), (len(files), shutil.which("ffmpeg"))


def read_opus(path):  # 16 kHz mono float32 via ffmpeg (libsndfile on Kaggle may lack Opus)
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-f", "f32le", "-ac", "1", "-ar", "16000", "-"], check=True, capture_output=True).stdout
    return np.frombuffer(raw, dtype=np.float32).copy(), 16000
PHO = "/tmp/phowhisper_large_ct2"
# vinai/PhoWhisper-large became a gated HF repo after AI-34 (kernel v1 401): token from the Kaggle secret HF_TOKEN (user's own HF account).
from kaggle_secrets import UserSecretsClient  # noqa: E402
os.environ["HF_TOKEN"] = UserSecretsClient().get_secret("HF_TOKEN")
subprocess.run(["ct2-transformers-converter", "--model", "vinai/PhoWhisper-large", "--output_dir", PHO, "--quantization", "float16",
                "--copy_files", "tokenizer.json", "preprocessor_config.json"], check=True)
teacher = WhisperModel(PHO, device="cuda", compute_type="float16")
checker = WhisperModel("large-v3", device="cuda", compute_type="float16")
BASE = dict(language="vi", task="transcribe", beam_size=5, condition_on_previous_text=False)
FILTER = dict(max_compression_ratio=2.4, min_avg_logprob=-1.0, max_no_speech_prob=0.6, chars_per_s=[3, 25], max_teacher_cer=0.15, window_s=20)
P = re.compile(r"[^\w\s]")
lex = lambda s: " ".join(P.sub(" ", unicodedata.normalize("NFC", s).upper()).replace("_", " ").split())
HALL = re.compile(r"SUBSCRIBE|ĐĂNG KÝ KÊNH|KÊNH .{0,30}(ĐỂ KHÔNG BỎ LỠ|YOUTUBE)|HẸN GẶP LẠI|CẢM ƠN CÁC BẠN ĐÃ (THEO DÕI|XEM)")


def cer(ref, hyp):          # character edit distance / len(ref), as ai_core.scripts.evaluate.cer
    r, h = list(ref), list(hyp)
    prev = list(range(len(h) + 1))
    for i, a in enumerate(r, 1):
        cur = [i] + [0] * len(h)
        for j, b in enumerate(h, 1):
            cur[j] = min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (a != b))
        prev = cur
    return prev[-1] / max(1, len(r))


QUIET = dict(max_p_vi=0.05, min_no_speech_prob_if_checker_empty=0.8)
stats = {"videos": 0, "windows": 0, "kept": 0, "kept_seconds": 0.0, "quiet": 0, "quiet_seconds": 0.0, "reasons": {}}
t0 = time.time()
with open(WORK / "pseudo_labels.jsonl", "w", encoding="utf-8") as kept_f, open(WORK / "all_windows.jsonl", "w", encoding="utf-8") as all_f, \
        open(WORK / "quiet_labels.jsonl", "w", encoding="utf-8") as quiet_f:
    for f in files:
        vid = f.stem
        wav, sr = read_opus(f)
        assert sr == 16000, (f, sr)
        wav = wav if wav.ndim == 1 else wav.mean(axis=1)
        stats["videos"] += 1
        for k, start in enumerate(range(0, len(wav) - 2 * sr, FILTER["window_s"] * sr)):
            win = wav[start:start + FILTER["window_s"] * sr]
            secs = len(win) / sr
            segs = list(teacher.transcribe(win, vad_filter=False, **BASE)[0])
            text = " ".join(s.text.strip() for s in segs).strip()
            check = " ".join(s.text.strip() for s in checker.transcribe(win, vad_filter=True, word_timestamps=True,
                                                                         hallucination_silence_threshold=2.0, **BASE)[0]).strip()
            t, c = lex(text), lex(check)
            feat = {"min_avg_logprob": min((s.avg_logprob for s in segs), default=-9.0), "max_no_speech_prob": max((s.no_speech_prob for s in segs), default=1.0),
                    "max_compression_ratio": max((s.compression_ratio for s in segs), default=9.0), "chars_per_s": len(t.replace(" ", "")) / secs,
                    "teacher_cer": cer(t or "-", c), "outro": bool(HALL.search(t) or HALL.search(c))}
            reasons = [n for n, bad in (("compression", feat["max_compression_ratio"] > 2.4), ("logprob", feat["min_avg_logprob"] < -1.0),
                                        ("no_speech", feat["max_no_speech_prob"] > 0.6), ("rate", not 3 <= feat["chars_per_s"] <= 25),
                                        ("outro", feat["outro"]), ("disagree", feat["teacher_cer"] >= 0.15), ("empty", not t)) if bad]
            # language detection only (the generator is never iterated, so nothing is decoded)
            p_vi = dict(checker.transcribe(win, language=None, beam_size=1, condition_on_previous_text=False)[1].all_language_probs or []).get("vi", 0.0)
            quiet = bool(reasons) and (p_vi < QUIET["max_p_vi"] or (not c and feat["max_no_speech_prob"] >= QUIET["min_no_speech_prob_if_checker_empty"]))
            wid = f"{vid}_{k:04d}"
            all_f.write(json.dumps({"window_id": wid, "video_id": vid, "start": start / sr, "end": start / sr + secs, "pho": text, "whisper": check,
                                    **{k2: round(v, 4) if isinstance(v, float) else v for k2, v in feat.items()}, "p_vi": round(p_vi, 4),
                                    "quiet": quiet, "reject": reasons}, ensure_ascii=False) + "\n")
            stats["windows"] += 1
            for r in reasons:
                stats["reasons"][r] = stats["reasons"].get(r, 0) + 1
            if quiet:
                buf = io.BytesIO()
                sf.write(buf, win, sr, format="FLAC")
                (WORK / "windows" / f"{wid}.flac").write_bytes(buf.getvalue())
                quiet_f.write(json.dumps({"window_id": wid, "video_id": vid, "channel": channel.get(vid), "start": start / sr, "end": start / sr + secs,
                                          "text": "", "provenance": {"label": "QUIET_WINDOW", "rule": QUIET, "p_vi": round(p_vi, 4),
                                          "max_no_speech_prob": round(feat["max_no_speech_prob"], 4), "checker_text": check, "teacher_text": text,
                                          "audio_sha256": hashlib.sha256(buf.getvalue()).hexdigest()}}, ensure_ascii=False) + "\n")
                stats["quiet"] += 1
                stats["quiet_seconds"] += secs
            if reasons:
                continue
            buf = io.BytesIO()
            sf.write(buf, win, sr, format="FLAC")
            (WORK / "windows" / f"{wid}.flac").write_bytes(buf.getvalue())
            kept_f.write(json.dumps({"window_id": wid, "video_id": vid, "channel": channel.get(vid), "start": start / sr, "end": start / sr + secs,
                                     "text": text, "provenance": {"label": "TEACHER_PSEUDO_LABEL", "teacher": "vinai/PhoWhisper-large (ct2 float16)",
                                     "checker": "openai/whisper-large-v3 (faster-whisper, VAD, hallucination_silence_threshold=2.0)", "filter": FILTER,
                                     "audio_sha256": hashlib.sha256(buf.getvalue()).hexdigest()}}, ensure_ascii=False) + "\n")
            stats["kept"] += 1
            stats["kept_seconds"] += secs
        kept_f.flush(); all_f.flush(); quiet_f.flush()
        stats["elapsed_s"] = round(time.time() - t0)
        (WORK / "summary.json").write_text(json.dumps(stats, indent=1), encoding="utf-8")
        print(f"{stats['videos']}/{len(files)} {vid} windows {stats['windows']} kept {stats['kept']} ({stats['kept_seconds'] / 3600:.2f} h) "
              f"quiet {stats['quiet']} {stats['elapsed_s']} s", flush=True)
print(json.dumps(stats, indent=1))
