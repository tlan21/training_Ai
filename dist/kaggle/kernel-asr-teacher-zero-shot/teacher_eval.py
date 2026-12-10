"""AI-34 phase 1 (Kaggle GPU): zero-shot transcription of the human-transcribed ASR tests by two teachers, no training.

Teachers: openai/whisper-large-v3 (faster-whisper "large-v3", apache-2.0) and vinai/PhoWhisper-large (bsd-3-clause, converted to
CTranslate2 float16 here). Same decode for both: language=vi, task=transcribe, beam 5, default temperature fallback, no VAD,
no previous-text conditioning. Output /kaggle/working/hyps_<teacher>.jsonl: text + per-segment avg_logprob / no_speech_prob /
compression_ratio (for phase-2 filter thresholds) and wall seconds; summary.json with real-time factor and GPU memory.
Scoring is done locally with the same lm_tune.score used for asr_ctc (AI-27/AI-30).
"""
import io, json, os, subprocess, sys, time, zipfile
from pathlib import Path

if os.environ.get("AI34_CUDA12") != "1":
    # v2 failed: CTranslate2 wheels need CUDA 12 cuBLAS/cuDNN 9, absent from the current Kaggle image. Install them from pip and
    # re-exec with LD_LIBRARY_PATH set (the loader reads it only at process start).
    subprocess.run([sys.executable, "-m", "pip", "install", "-q", "faster-whisper>=1.1", "nvidia-cublas-cu12", "nvidia-cudnn-cu12==9.*"], check=True)
    import nvidia.cublas.lib, nvidia.cudnn.lib  # noqa: E401
    libs = [list(m.__path__)[0] for m in (nvidia.cublas.lib, nvidia.cudnn.lib)]   # namespace packages: __file__ may be None
    os.environ["LD_LIBRARY_PATH"] = ":".join(libs + [os.environ.get("LD_LIBRARY_PATH", "")])
    os.environ["AI34_CUDA12"] = "1"
    os.execv(sys.executable, [sys.executable] + sys.argv)
from faster_whisper import WhisperModel  # noqa: E402
import soundfile as sf  # noqa: E402

root = Path("/kaggle/input")
items_file = next(root.rglob("eval_items.jsonl"))
items = [json.loads(l) for l in items_file.read_text(encoding="utf-8").splitlines() if l.strip()]
zipped = list(root.rglob("eval_audio.zip"))       # Kaggle unpacks uploaded zips into eval_audio/<member>
read_audio = zipfile.ZipFile(zipped[0]).read if zipped else (lambda m: (next(root.rglob("eval_audio")) / m).read_bytes())
work = Path("/kaggle/working")
pho = Path("/tmp/phowhisper_large_ct2")
BASE = dict(language="vi", task="transcribe", beam_size=5, vad_filter=False, condition_on_previous_text=False)
# v3 (results in evidence/AI-34 kaggle_v3): both teachers with BASE. v4: only Whisper large-v3 + Silero VAD + hallucination guard
# (v3: "HÃY SUBSCRIBE CHO KÊNH …" on 38/59 football clips). hallucination_silence_threshold needs word timestamps.
RUNS = [("whisper_large_v3_vad", "large-v3", dict(BASE, vad_filter=True, word_timestamps=True, hallucination_silence_threshold=2.0))]
if any(path == "phowhisper" for _, path, _ in RUNS):
    subprocess.run(["ct2-transformers-converter", "--model", "vinai/PhoWhisper-large", "--output_dir", str(pho), "--quantization", "float16",
                    "--copy_files", "tokenizer.json", "preprocessor_config.json"], check=True)


def gpu_mb():
    out = subprocess.run(["nvidia-smi", "--query-gpu=memory.used", "--format=csv,noheader,nounits"], capture_output=True, text=True).stdout
    return int(out.split()[0]) if out.strip() else None


summary = {"items": {s: sum(i["set"] == s for i in items) for s in sorted({i["set"] for i in items})}, "teachers": {}}
for name, path, decode in RUNS:
    model = WhisperModel(str(pho) if path == "phowhisper" else path, device="cuda", compute_type="float16")
    loaded_mb = gpu_mb()
    t0, audio_seconds, peak = time.time(), 0.0, loaded_mb or 0
    with open(work / f"hyps_{name}.jsonl", "w", encoding="utf-8") as out:
        for n, it in enumerate(items):
            t = time.time()
            wav, sr = sf.read(io.BytesIO(read_audio(it["member"])), dtype="float32")   # v1 failed: Kaggle PyAV lacks metadata_errors
            assert sr == 16000, (it["member"], sr)                                     # all three tests are 16 kHz (checked locally)
            segments, info = model.transcribe(wav if wav.ndim == 1 else wav.mean(axis=1), **decode)
            segs = [{"start": round(s.start, 2), "end": round(s.end, 2), "text": s.text, "avg_logprob": s.avg_logprob,
                     "no_speech_prob": s.no_speech_prob, "compression_ratio": s.compression_ratio} for s in segments]
            audio_seconds += info.duration
            out.write(json.dumps({"set": it["set"], "id": it["id"], "text": " ".join(s["text"].strip() for s in segs).strip(),
                                  "segments": segs, "duration": info.duration, "seconds": round(time.time() - t, 3)}, ensure_ascii=False) + "\n")
            if n % 200 == 0:
                peak = max(peak, gpu_mb() or 0)
                print(name, n, len(items), round(time.time() - t0), "s", flush=True)
    wall = time.time() - t0
    summary["teachers"][name] = {"model": "vinai/PhoWhisper-large (ct2 float16)" if path == "phowhisper" else path,
                                 "decode": {k: v for k, v in decode.items()},
                                 "wall_seconds": round(wall, 1), "audio_seconds": round(audio_seconds, 1),
                                 "rtf": round(wall / audio_seconds, 4), "gpu_mb_after_load": loaded_mb, "gpu_mb_peak_sampled": peak}
    del model
    (work / "summary.json").write_text(json.dumps(summary, indent=1), encoding="utf-8")
print(json.dumps(summary, indent=1))
