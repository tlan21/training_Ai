"""AI-33: prepare_news.extract() (refactor) must reproduce the AI-32 features already saved for one video."""
import importlib.util
import shutil
import sys
from pathlib import Path

import torch


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


prep = load("prepare_news", "E:/traning_ai/dist/kaggle/kernel-fusion-r8/prepare_news.py")
ingest = load("ingest", "E:/traning_ai/backend/ingest-worker/main.py")
prep.registry.load_all()
assert not prep.registry.stub_mode, prep.registry.load_error
vid = sys.argv[1]
saved = torch.load("D:/data_training_ai/highlight_news_v2/features_news.pt", weights_only=False)[vid]
work = Path("C:/tmp/ai33_parity")
vision, audio, category, _ = prep.extract(ingest, Path(f"D:/data_training_ai/highlight_news_v2/raw/{vid}.mp4"), work / vid)
shutil.rmtree(work)
n = min(len(vision), len(audio))
dv = (torch.tensor(vision[:n]) - saved["vision"]).abs().max().item()
da = (torch.tensor(audio[:n]) - saved["audio"]).abs().max().item()
print(vid, "n", n, saved["vision"].shape[0], "max|dv|", dv, "max|da|", da, "category", category, saved["category"])
print("PARITY", "PASS" if n == saved["vision"].shape[0] and dv < 1e-5 and da < 1e-5 and category == saved["category"] else "FAIL")
