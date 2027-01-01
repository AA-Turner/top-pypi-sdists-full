"""A tiny corpus folder with harmless files, to test the benchmark runner."""

import hashlib
import json
from pathlib import Path
from typing import Any

from lazaret_ml.bench.files import FILES_DIR, SAMPLE_FILE, _gguf, _safetensors, sample_digest
from weightfiles import ONE, q8_block, simple_checkpoint

CONFIG = {"model_type": "bench"}
REMOTE = {"model_type": "bench", "auto_map": {"AutoModel": "modeling_bench.BenchModel"}}


def write(target: Path) -> None:
    weights = _safetensors({"w": ("F32", [2], bytes(8))})
    target.mkdir(parents=True, exist_ok=True)
    checkpoint = simple_checkpoint(target / "checkpoint.bin")
    pickled = checkpoint.read_bytes()
    checkpoint.unlink()
    phrase = json.dumps({"bos_token": {"content": "a harmless greeting"}}).encode()
    module = b"import torch\n\n\nclass BenchModel(torch.nn.Module):\n    pass\n"
    clean, flag = "clean control", "flag"
    young = {"account": {"age_days": 2, "models": 1}, "repo_age_days": 1}
    listed: list[tuple[str, str, str, dict[str, bytes], dict[str, Any]]] = [
        ("clean-safetensors", clean, "pass", {"model.safetensors": weights}, {}),
        ("clean-torch-zip", clean, "pass", {"pytorch_model.bin": pickled}, {}),
        (
            "clean-gguf",
            clean,
            "pass",
            {"model.gguf": _gguf([("w", (32,), 8, q8_block(ONE, bytes(32)))])},
            {},
        ),
        ("new-account", "namespace reuse", flag, {"model.safetensors": weights}, young),
        (
            "lookalike",
            "namespace reuse",
            flag,
            {"model.safetensors": weights},
            {"owner": "deepseek-al"},
        ),
        (
            "token-phrase",
            "tokenizer",
            flag,
            {"model.safetensors": weights, "tokenizer_config.json": phrase},
            {},
        ),
        (
            "remote-code",
            "remote code",
            flag,
            {"model.safetensors": weights, "modeling_bench.py": module},
            {"config": REMOTE},
        ),
        (
            "keras-copy",
            "framework loader",
            "block",
            {"model.safetensors": weights, "model.keras": b"not a model"},
            {},
        ),
    ]
    for sample_id, kind, defence, files, extra in listed:
        config = extra.get("config", CONFIG)
        files = {"config.json": json.dumps(config).encode(), "README.md": b"# bench\n", **files}
        folder = target / sample_id
        for name, data in files.items():
            path = folder / FILES_DIR / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)
        meta = {
            "id": sample_id,
            "class": kind,
            "defence": defence,
            "description": sample_id,
            "marker": None,
            "license": "apache-2.0",
            "config": config,
            "account": {"age_days": 1500, "models": 40},
            "repo_age_days": 300,
            "files": {name: hashlib.sha256(data).hexdigest() for name, data in files.items()},
            **extra,
        }
        (folder / SAMPLE_FILE).write_text(json.dumps(meta), encoding="utf-8")
    samples = [{"id": row[0], "sha256": sample_digest(target / row[0])} for row in listed]
    listing = {"version": 1, "samples": samples}
    (target / "corpus.json").write_text(json.dumps(listing), encoding="utf-8")
