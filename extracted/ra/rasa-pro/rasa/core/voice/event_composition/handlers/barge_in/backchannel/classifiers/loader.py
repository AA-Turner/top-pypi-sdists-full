"""Download the files for an NLI model and build an :class:`NliModel`."""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any, Optional

import requests
import structlog

from rasa.exceptions import MissingDependencyException
from rasa.shared.engine.caching import get_local_cache_location

from .constants import (
    ARCHITECTURES_KEY,
    CONFIG_FILE_NAME,
    DOWNLOAD_TIMEOUT_SECONDS,
    ID2LABEL_KEY,
    MAX_TOKENS,
    TOKENIZER_FILE_NAME,
)
from .nli_model import NliModel

structlogger = structlog.get_logger()


def download_model_file(
    base_url: str, file_name: str, *, cache_name: Optional[str] = None
) -> Path:
    """Download a model file from ``base_url`` unless it is already cached.

    Args:
        base_url: Directory URL that contains ``file_name``.
        file_name: Path of the file relative to ``base_url``.
        cache_name: Cache folder name. Defaults to the last segment of
            ``base_url``.
    """
    model_name = cache_name or base_url.rstrip("/").rsplit("/", 1)[-1]
    model_dir = get_local_cache_location() / "models" / model_name
    target = model_dir / file_name
    if target.is_file():
        return target

    target.parent.mkdir(parents=True, exist_ok=True)
    url = f"{base_url.rstrip('/')}/{file_name}"
    partial = target.with_name(f"{target.name}.{os.getpid()}.part")
    try:
        with requests.get(
            url, stream=True, timeout=DOWNLOAD_TIMEOUT_SECONDS
        ) as response:
            response.raise_for_status()
            with open(partial, "wb") as out_file:
                for chunk in response.iter_content(chunk_size=1 << 20):
                    out_file.write(chunk)
        os.replace(partial, target)
    finally:
        partial.unlink(missing_ok=True)
    return target


def load_nli_model(
    base_url: str,
    session: Any,
    *,
    pad_batches: bool = False,
    pad_token: Optional[str] = None,
    cache_name: Optional[str] = None,
) -> NliModel:
    """Pair an open ONNX session with the tokenizer and label map at ``base_url``.

    Args:
        base_url: Directory URL that contains ``config.json`` and the tokenizer.
        session: ONNX inference session for the model at ``base_url``.
        pad_batches: Enable tokenizer padding so several pairs can share one run.
        pad_token: Pad token for this tokenizer. The model default is used
            when this is omitted.
        cache_name: Cache folder name. Defaults to the last segment of
            ``base_url``.

    Raises:
        MissingDependencyException: When the tokenizer package is missing.
        ValueError: When the Transformers architecture has no registered
            entailment index.
    """
    try:
        from tokenizers import Tokenizer
    except ImportError:
        raise MissingDependencyException(
            "Backchannel detection needs tokenizers."
        ) from None

    structlogger.info("barge_in.nli_model.loading", model=base_url)
    tokenizer_path = download_model_file(
        base_url, TOKENIZER_FILE_NAME, cache_name=cache_name
    )
    tokenizer = Tokenizer.from_file(str(tokenizer_path))
    tokenizer.enable_truncation(max_length=MAX_TOKENS)
    tokenizer.no_padding()
    with open(
        download_model_file(base_url, CONFIG_FILE_NAME, cache_name=cache_name)
    ) as config_file:
        config = json.load(config_file)
    model_class = config[ARCHITECTURES_KEY][0]
    id2label = config[ID2LABEL_KEY]
    model = NliModel(
        session,
        tokenizer,
        NliModel.entailment_index_for(model_class),
        label_count=len(id2label),
        pad_token=pad_token,
    )
    if pad_batches:
        tokenizer.enable_padding(pad_id=model.pad_token_id)
    return model
