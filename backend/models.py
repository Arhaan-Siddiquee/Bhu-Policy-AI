"""Download pinned public weights at build time. Fail closed on a mismatch."""

import hashlib
import os
import time
import urllib.request
from pathlib import Path

folder = Path(os.getenv("MODEL_DIR", "ml_models"))
folder.mkdir(exist_ok=True)
mini = "Xenova/all-MiniLM-L6-v2/resolve/751bff37182d3f1213fa05d7196b954e230abad9/"
assets = {
    "tokenizer.json": (
        mini + "tokenizer.json",
        "da0e79933b9ed51798a3ae27893d3c5fa4a201126cef75586296df9b4d2c62a0",
    ),
    "model_quantized.onnx": (
        mini + "onnx/model_quantized.onnx",
        "afdb6f1a0e45b715d0bb9b11772f032c399babd23bfc31fed1c170afc848bdb1",
    ),
    "model.gguf": (
        "bartowski/SmolLM2-135M-Instruct-GGUF/resolve/09816acd5d99df7be770d85ea30822623dab342c/SmolLM2-135M-Instruct-Q5_K_M.gguf",
        "731d0c9cf598dada9712242ceddcca88aa0502fc8f9b8f773917df9f9113463a",
    ),
}
for name, (path, digest) in assets.items():
    target = folder / name
    for attempt in range(4):
        try:
            if not target.exists():
                urllib.request.urlretrieve("https://huggingface.co/" + path, target)
            with target.open("rb") as f:
                if hashlib.file_digest(f, "sha256").hexdigest() != digest:
                    raise ValueError(name + " failed integrity check")
            break
        except Exception:
            target.unlink(missing_ok=True)
            if attempt == 3:
                raise
            time.sleep(3 * 2**attempt)
