"""Model registry: nạp 6 checkpoint thật từ ai-core, hoặc STUB khi thiếu file/torch/GPU.

Master plan §2.4: 1 process nạp cả 6 model (~120MB fp16). Thiếu checkpoint → endpoint
vẫn trả đúng schema (mock) để backend/UI code song song trước khi AI train xong.
"""

import hashlib
import os
import sys

from .config import resolve_device, settings

_MODEL_FILES = {
    "vit": "vit/best.pt",
    "siamese": "siamese/best.pt",
    "asr_ctc": "asr_ctc/best.pt",
    "highlight_fusion": "highlight_fusion/best.pt",
    "minigpt": "minigpt/best.pt",
    "two_tower": "two_tower/best.pt",
}


def _sha256(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


class ModelRegistry:
    def __init__(self) -> None:
        self.device = resolve_device(settings.device)
        self.models: dict[str, object] = {}      # name → model đã .eval() (chỉ khi real)
        self.tokenizer = None                     # BPE cho minigpt (real)
        self.minigpt_metadata: dict = {}
        self.asr_vocab: list[str] | None = None   # char vocab cho ASR (index 0 = blank)
        self.asr_lm = None                        # AI-41: SyllableLM for beam + LM decoding (None = greedy only)
        self.asr_lm_settings: dict = {}           # AI-41: asr_ctc/lm_decoder.json (alpha, beta, partial, oov, beam)
        self.vit_classes: list[str] | None = None # tên danh mục ViT (theo class index)
        self.highlight_members: list = []         # AI-16: Fusion seed ensemble (postproc.json); [] = single model
        self.highlight_postproc: dict = {}        # AI-16: evaluated scoring/clip recipe; {} = legacy (no smoothing, threshold 75)
        self.loaded: list[str] = []               # tên model nạp THẬT
        self.checkpoints: dict[str, dict] = {}    # AI-API v3.3: name → {"file", "sha256"} của checkpoint đã nạp
        self.degraded: set[str] = set()           # model có lần inference lỗi thật, gỡ khi lần sau chạy được
        self.dependencies: dict[str, str] = {}    # AI-API v3.0: only model_worker (remote worker mode) → ok|unavailable
        self.stub_mode = True
        self.load_error: str | None = None

    @property
    def model_dtype(self):
        """dtype trọng số model đã nạp (half trên CUDA, float32 trên CPU) — để cast input khớp."""
        import torch
        return torch.float16 if self.device == "cuda" else torch.float32

    def mark_degraded(self, name: str) -> None:
        self.degraded.add(name)

    def _ensure_ai_core_on_path(self) -> bool:
        try:
            import ai_core  # noqa: F401
            return True
        except ImportError:
            here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
            ai_core_root = os.path.abspath(os.path.join(here, "..", "ai-core"))
            if os.path.isdir(ai_core_root):
                sys.path.insert(0, ai_core_root)
            try:
                import ai_core  # noqa: F401
                return True
            except ImportError:
                return False

    def load_all(self) -> None:
        """Thử nạp thật; bất kỳ lỗi nào → giữ stub cho model đó."""
        self.models.clear()
        self.loaded.clear()
        self.checkpoints.clear()
        self.degraded.clear()
        self.load_error = None
        self.tokenizer = None
        self.minigpt_metadata = {}
        if settings.force_stub or not self._ensure_ai_core_on_path():
            self.stub_mode = True
            self.load_error = "stub forced or ai-core unavailable"
            return
        try:
            import torch  # noqa: F401
            from ai_core import build_model  # noqa: F401
        except Exception:
            self.stub_mode = True
            self.load_error = "torch/ai-core import failed"
            return

        for name, rel in _MODEL_FILES.items():
            path = os.path.join(settings.checkpoint_dir, rel)
            if not os.path.exists(path):
                last = os.path.join(settings.checkpoint_dir, os.path.dirname(rel), "last.pt")
                if os.path.exists(last):
                    path = last          # fallback last.pt khi chưa có best.pt
                else:
                    continue
            try:
                ckpt, model = self._build(path)
                self.models[name] = model
                self.loaded.append(name)
                self.checkpoints[name] = {"file": os.path.basename(path), "sha256": _sha256(path)}
                metadata = ckpt.get("metadata") or {}
                if name == "minigpt":
                    self.minigpt_metadata = metadata
                if name == "minigpt" and (ckpt.get("bpe_vocab") or metadata.get("bpe_vocab")):
                    self.tokenizer = self._rebuild_tokenizer(ckpt.get("bpe_vocab") or metadata["bpe_vocab"])
                if name == "asr_ctc":
                    self.asr_vocab = ckpt.get("char_vocab") or metadata.get("char_vocab") or self._load_sidecar(rel, "vocab.json")
                if name == "vit":
                    self.vit_classes = ckpt.get("classes") or metadata.get("classes") or self._load_sidecar(rel, "classes.json")
            except Exception as e:  # noqa: BLE001
                print(f"[registry] nạp {name} lỗi ({e}) → stub cho model này")
        try:
            self._load_highlight_postproc()
        except Exception as e:  # noqa: BLE001 — a broken recipe must not silently fall back to legacy scoring
            print(f"[registry] highlight postproc lỗi ({e}) → highlight_fusion không nạp")
            self.models.pop("highlight_fusion", None)
            self.loaded = [n for n in self.loaded if n != "highlight_fusion"]
            self.checkpoints.pop("highlight_fusion", None)
        try:
            self._load_asr_lm()
        except Exception as e:  # noqa: BLE001 — a broken LM recipe must not silently serve greedy text as if it were the gated decoder
            print(f"[registry] ASR LM lỗi ({e}) → asr_ctc không nạp")
            self.models.pop("asr_ctc", None)
            self.loaded = [n for n in self.loaded if n != "asr_ctc"]
            self.checkpoints.pop("asr_ctc", None)

        self.stub_mode = len(self.loaded) < len(_MODEL_FILES)
        if self.stub_mode:
            missing = sorted(set(_MODEL_FILES) - set(self.loaded))
            self.load_error = f"missing or invalid checkpoints: {', '.join(missing)}"

    def _build(self, path: str):
        from ai_core import build_model
        from ai_core.config import ModelConfig
        from ai_core.training.checkpoint import load_checkpoint
        ckpt = load_checkpoint(path, map_location=self.device)
        cfg = ModelConfig(**ckpt["config"])
        model = build_model(cfg.name, cfg)
        model.load_state_dict(ckpt["state_dict"])
        model.eval().to(self.device)
        if self.device == "cuda":
            model.half()
        return ckpt, model

    def _load_highlight_postproc(self) -> None:
        """AI-16: optional `highlight_fusion/postproc.json` = the recipe the DoD was measured with
        (seed ensemble, overlapping windows, smoothing, τ, clip rules). Absent → legacy single-model scoring."""
        import json
        self.highlight_members, self.highlight_postproc = [], {}
        root = os.path.join(settings.checkpoint_dir, "highlight_fusion")
        path = os.path.join(root, "postproc.json")
        if "highlight_fusion" not in self.models or not os.path.exists(path):
            return
        with open(path, encoding="utf-8") as f:
            recipe = json.load(f)
        members = [self.models["highlight_fusion"]] + [self._build(os.path.join(root, rel))[1] for rel in recipe.get("extra_members", [])]
        self.highlight_members, self.highlight_postproc = members, recipe

    def _load_asr_lm(self) -> None:
        """AI-41: optional `asr_ctc/lm_decoder.json` = the gated beam + LM setting (+ sha256 of its LM file). Absent → greedy."""
        import json
        self.asr_lm, self.asr_lm_settings = None, {}
        path = os.path.join(settings.checkpoint_dir, "asr_ctc", "lm_decoder.json")
        if "asr_ctc" not in self.models or not os.path.exists(path):
            return
        from ai_core.models.ctc_lm import SyllableLM
        with open(path, encoding="utf-8") as f:
            recipe = json.load(f)
        lm_path = os.path.join(settings.checkpoint_dir, "asr_ctc", recipe["lm"])
        if _sha256(lm_path) != recipe["lm_sha256"]:
            raise ValueError("lm sha256 mismatch")
        self.asr_lm = SyllableLM.load(lm_path)
        self.asr_lm_settings = {k: recipe[k] for k in ("alpha", "beta", "partial", "oov", "beam")}

    def _load_sidecar(self, model_rel: str, fname: str):
        """Đọc file JSON cạnh checkpoint (vd checkpoints/asr_ctc/vocab.json). None nếu không có."""
        import json
        path = os.path.join(settings.checkpoint_dir, os.path.dirname(model_rel), fname)
        if os.path.exists(path):
            with open(path, encoding="utf-8") as f:
                return json.load(f)
        return None

    @staticmethod
    def _rebuild_tokenizer(bpe_vocab: dict):
        from ai_core.tokenizer import BPETokenizer
        tok = BPETokenizer(vocab_size=bpe_vocab.get("vocab_size", 8192))
        tok.special_tokens = {k: int(v) for k, v in bpe_vocab["special_tokens"].items()}
        for i, (a, b) in enumerate(bpe_vocab["merges"]):
            new_id = 260 + i
            tok.merges[(a, b)] = new_id
            tok._token_bytes[new_id] = tok._token_bytes[a] + tok._token_bytes[b]
        return tok

    def is_real(self, name: str) -> bool:
        return name in self.models

    def gpu_stats(self) -> tuple[float, float]:
        """(vram_used_MB, gpu_util_%). Non-CUDA → (0,0)."""
        if self.device != "cuda":
            return 0.0, 0.0
        try:
            import torch
            vram = torch.cuda.memory_allocated() / (1024 ** 2)
            util = 0.0
            try:
                import pynvml
                pynvml.nvmlInit()
                h = pynvml.nvmlDeviceGetHandleByIndex(0)
                util = float(pynvml.nvmlDeviceGetUtilizationRates(h).gpu)
            except Exception:
                pass
            return vram, util
        except Exception:
            return 0.0, 0.0

    def memory_snapshot(self) -> dict:
        """Internal benchmark logs, not API fields. CPU VRAM is unmeasured rather than a pass."""
        status = {}
        with open("/proc/self/status", encoding="utf-8") as source:
            for line in source:
                key, _, value = line.partition(":")
                if key in ("VmRSS", "VmHWM"):
                    status[key] = int(value.split()[0])*1024
        snapshot = {"pid":os.getpid(), "device":self.device, "rss_bytes":status["VmRSS"],
                    "rss_peak_bytes":status["VmHWM"], "cuda_allocated_bytes":None,
                    "cuda_reserved_bytes":None, "cuda_peak_allocated_bytes":None,
                    "cuda_peak_reserved_bytes":None}
        if self.device == "cuda":
            import torch
            snapshot.update(cuda_allocated_bytes=torch.cuda.memory_allocated(),
                            cuda_reserved_bytes=torch.cuda.memory_reserved(),
                            cuda_peak_allocated_bytes=torch.cuda.max_memory_allocated(),
                            cuda_peak_reserved_bytes=torch.cuda.max_memory_reserved())
        return snapshot


registry = ModelRegistry()
