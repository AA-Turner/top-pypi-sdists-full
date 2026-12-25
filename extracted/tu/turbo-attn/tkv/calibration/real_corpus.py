# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Arbi City (Dmitri Evseev <dmitri@arbi.city>)
"Access the cached calibration corpus."

from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path

import torch

from tkv.errors import TkvCalibrationError

DOMAIN_ORDER: tuple[str, ...] = ("chat", "code", "retrieval")
DEFAULT_REAL_COUNTS: dict[str, int] = {d: 1 for d in DOMAIN_ORDER}


#: The corpus version this runtime reads; also the directory name under every root.
CORPUS_VERSION = "real-corpus-v2"

#: Optional shared, read-only corpus root configured via
#: ``TKV_SHARED_CORPUS_ROOT``. ``None`` unless configured; read only when it
#: exists, never written by a serving process, and nothing is ever downloaded
#: at serve time.
SHARED_CORPUS_ROOT: Path | None = None


def _shared_corpus_root() -> Path | None:
    if SHARED_CORPUS_ROOT is not None:
        return SHARED_CORPUS_ROOT
    from tkv.config import tkv_flags

    configured = tkv_flags().calibration_shared_corpus_root
    return Path(configured).expanduser() if configured else None


def local_corpus_dir() -> Path:
    "Return the local corpus preparation directory."
    from tkv.config import tkv_flags

    configured = tkv_flags().calibration_corpus_dir
    if configured:
        return Path(configured).expanduser()
    hf_home = Path(os.environ.get("HF_HOME", "~/.cache/huggingface")).expanduser()
    return hf_home / "turbo-attn" / "calibration" / CORPUS_VERSION


def corpus_dir() -> Path:
    "Return the directory containing the calibration corpus."
    from tkv.config import tkv_flags

    local = local_corpus_dir()
    if tkv_flags().calibration_corpus_dir:
        return local
    if (local / "manifest.json").is_file():
        return local
    shared_root = _shared_corpus_root()
    if shared_root is not None:
        shared = shared_root / CORPUS_VERSION
        try:
            if (shared / "manifest.json").is_file():
                return shared
        except OSError:
            pass
    return local


def _load_manifest() -> dict:
    path = corpus_dir() / "manifest.json"
    if not path.is_file():
        shared_root = _shared_corpus_root()
        shared_hint = (
            f" (nor at the shared {shared_root / CORPUS_VERSION})"
            if shared_root is not None
            else ""
        )
        raise FileNotFoundError(
            f"real calibration corpus is not prepared at {corpus_dir()}{shared_hint}. "
            "Install the optional data dependencies and run "
            "`python -m tkv.calibration.fetch_real_corpus` before calibration. "
            "The fetch is an explicit setup step; serving does not download data."
        )
    manifest = json.loads(path.read_text(encoding="utf-8"))
    if manifest.get("schema_version") != 2 or set(DOMAIN_ORDER) - set(manifest):
        raise ValueError(
            f"unsupported or incomplete real calibration corpus manifest at {path}; "
            "rebuild it with python -m tkv.calibration.fetch_real_corpus"
        )
    return manifest


class CorpusFingerprintError(TkvCalibrationError, RuntimeError):
    """Raised when cached calibration text differs from its manifest."""


def corpus_fingerprint() -> dict:
    """Return the corpus identity and pinned source details for bundle metadata."""
    manifest = _load_manifest()
    domains = {d: manifest[d] for d in DOMAIN_ORDER}
    h = hashlib.sha256()
    for domain in DOMAIN_ORDER:
        h.update(domain.encode())
        h.update(domains[domain]["sha256"].encode())
    grand = manifest.get("_grand", {})
    return {
        "corpus_id": h.hexdigest(),
        "domains": domains,
        "total_tokens": grand.get("total_tokens"),
        "total_chars": int(grand.get("total_chars", 0)),
        "distinct_vocab": int(grand.get("distinct_vocab", 0)),
        "source": manifest["source"],
    }


def load_domain_text(domain: str, *, verify: bool = True) -> str:
    "Load and optionally verify a cached corpus domain."
    if domain not in DOMAIN_ORDER:
        raise ValueError(f"unknown real-corpus domain {domain!r}; known: {DOMAIN_ORDER}")
    manifest = _load_manifest()
    path = corpus_dir() / f"{domain}.txt"
    if not path.is_file():
        raise FileNotFoundError(
            f"real calibration domain {domain!r} is missing at {path}; "
            "rebuild the cache with python -m tkv.calibration.fetch_real_corpus"
        )
    # Hash the exact bytes written by the materializer. ``Path.read_text``
    # performs universal-newline conversion, which changes CRLF corpus files
    # before verification on POSIX and caused valid caches to be rejected.
    raw = path.read_bytes()
    text = raw.decode("utf-8")
    if verify:
        want = manifest[domain].get("sha256")
        got = hashlib.sha256(raw).hexdigest()
        if got != want:
            raise CorpusFingerprintError(
                f"real-corpus domain {domain!r} sha256 mismatch: file={got} manifest={want}; "
                "refusing to calibrate on changed input"
            )
    return text


def domain_token_stream(domain: str, tokenizer) -> torch.Tensor:
    """Tokenize one cached domain as a 1-D token-ID stream."""
    text = load_domain_text(domain)
    enc = tokenizer(text, add_special_tokens=False)
    ids = enc["input_ids"] if isinstance(enc, dict) else enc.input_ids
    if hasattr(ids, "ndim"):
        return ids.view(-1).to(torch.long)
    if ids and isinstance(ids[0], list | tuple):
        ids = ids[0]
    return torch.tensor(ids, dtype=torch.long)
