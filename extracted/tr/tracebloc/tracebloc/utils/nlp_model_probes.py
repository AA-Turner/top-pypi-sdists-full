"""Probes of an NLP model: its word-embedding table and its forward signature."""

from __future__ import annotations

import inspect
import re
from collections.abc import Mapping
from typing import Any

import torch

#: The user's ``torch.nn.Module``: typed only by its model file.
UserModel = Any


def call_model_with_optional_mask(
    model: UserModel, input_ids: Any, attention_mask: Any = None
) -> Any:
    """Forward a non-HF NLP model, passing ``attention_mask`` only if its
    ``forward`` actually accepts it.

    Mirrors the training edge (tracebloc-engine
    ``core/domains/nlp/pytorch_strategy.py``): the client introspects the
    model's ``forward`` signature and omits ``attention_mask`` for a model
    whose ``forward(self, input_ids)`` doesn't declare it (and has no
    ``**kwargs``). The upload smoke-train must do the same — otherwise a valid
    "mask-less" model that trains fine on the edge is falsely rejected at
    upload with ``TypeError: forward() got an unexpected keyword argument
    'attention_mask'``.

    ``input_ids`` is passed positionally so a model whose first argument has
    any name (``x``, ``inputs``, ...) still works. PEFT wraps ``forward`` with
    ``**kwargs`` on the outer module, so introspect the base model when one is
    exposed (matches the edge).
    """
    base: UserModel = model.get_base_model() if hasattr(model, "get_base_model") else model
    params: Mapping[str, inspect.Parameter]
    try:
        params = inspect.signature(base.forward).parameters
    except (TypeError, ValueError):
        params = {}
    accepts_kwargs = any(
        p.kind == inspect.Parameter.VAR_KEYWORD for p in params.values()
    )
    if attention_mask is not None and (
        "attention_mask" in params or accepts_kwargs
    ):
        return model(input_ids, attention_mask=attention_mask)
    return model(input_ids)


# Name substrings that mark an ``nn.Embedding`` as the WORD/token table — the
# one ``input_ids`` index into — as opposed to position/segment/type tables.
# Mirrors the hints used by the embeddings handler (PR #262, torch_embeddings.py
# ``_validate_structure`` check #3) so every NLP handler agrees.
_WORD_EMBEDDING_NAME_HINTS = ("word", "token", "wte", "embed_tokens", "tok_emb")

#: Name parts of the tables ``input_ids`` do not index: positions, segments and
#: token types. Checked before the hints: ``token_type_embedding`` holds ``token``.
NOT_WORD_TABLES = ("pos", "type", "tokentype", "segment", "wpe")


def _looks_like_word_embedding(name: str) -> bool:
    """True if a submodule name names the word/token embedding table."""
    n = name.lower()
    return any(hint in n for hint in _WORD_EMBEDDING_NAME_HINTS)


def is_position_or_segment_table(name: str) -> bool:
    """Whether a part of the module's name marks a position, segment or token-type table."""
    parts = re.split(r"[._]", name.lower())
    return any(part.startswith(word) for part in parts for word in NOT_WORD_TABLES)


def find_word_embedding(
    model: UserModel, declared_vocab: int | None = None
) -> tuple[str, torch.nn.Embedding] | None:
    """Return ``(name, nn.Embedding)`` for the model's word/token table, or
    ``None`` if it has no embedding layers.

    The word/token table is the one ``input_ids`` index into; its
    ``num_embeddings`` is the real token capacity. Do NOT assume it is the
    largest table: a small-vocab encoder (char/byte-level, or a domain vocab
    < 512) can have a POSITION table larger than its vocab, so a
    "largest embedding" heuristic would mis-identify the position table as the
    word table — falsely rejecting a valid model (bug A) or over-reporting
    capacity and accepting a tokenizer that then crashes on the edge (bug B).

    Position, segment and token-type tables are left out first, unless the model
    has no other table: ``token_type_embedding`` matches the ``token`` hint.

    Identification, in order (same precedence as PR #262's embeddings handler):

    1. By NAME — the largest table whose submodule name matches a word/token
       hint (``word``/``token``/``wte``/``embed_tokens``/``tok_emb``).
    2. If no name hint and ``declared_vocab`` is given, the table whose size
       equals ``declared_vocab`` (that IS the word table — accept, don't
       false-reject).
    3. Last resort, the largest table.
    """
    embeddings: list[tuple[str, torch.nn.Embedding]] = [
        (name, m)
        for name, m in model.named_modules()
        if isinstance(m, torch.nn.Embedding)
    ]
    if not embeddings:
        return None
    embeddings = [
        (n, m) for n, m in embeddings if not is_position_or_segment_table(n)
    ] or embeddings
    named = [(n, m) for n, m in embeddings if _looks_like_word_embedding(n)]
    if named:
        return max(named, key=lambda x: x[1].num_embeddings)
    if declared_vocab is not None:
        match = next(
            ((n, m) for n, m in embeddings if m.num_embeddings == declared_vocab),
            None,
        )
        if match is not None:
            return match
    return max(embeddings, key=lambda x: x[1].num_embeddings)


def resolve_word_embedding_capacity(model: UserModel, declared_vocab: int | None = None) -> Any:
    """Token capacity of ``model`` (the word/token embedding size), or ``None``.

    HF models report it via ``config.vocab_size``; for non-HF models it is the
    ``num_embeddings`` of the word/token table identified by
    :func:`find_word_embedding` — NOT the largest table (see that function for
    why the small-vocab case breaks the largest-table heuristic). ``None`` means
    the capacity can't be determined and the caller should skip the check.
    """
    if hasattr(model, "config"):
        return getattr(model.config, "vocab_size", None)
    word_emb = find_word_embedding(model, declared_vocab)
    if word_emb is not None:
        return word_emb[1].num_embeddings
    return None


def _resolve_model_embedding_vocab(model: UserModel) -> Any:  # pyright: ignore[reportUnusedFunction] - tokenizer_checks imports it
    """Token capacity of ``model``, or ``None``. Thin wrapper over
    :func:`resolve_word_embedding_capacity` (kept for the tokenizer-fit
    validators that have no declared vocab to disambiguate with)."""
    return resolve_word_embedding_capacity(model)
