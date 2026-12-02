"""Synthetic classification data for the NLP upload check, and its tokenizer."""

import logging
import random
from typing import Any, cast

from transformers import AutoTokenizer

from tracebloc.console.logger import say
from tracebloc.datasets.text import TextDataset, TokenClassificationDummyDataset
from tracebloc.utils.tokenizer_checks import (
    _FALLBACK_TOKENIZER,  # pyright: ignore[reportPrivateUsage]
    MASK_TOKEN_FORMS,
    PAD_TOKEN_FORMS,
)

#: A transformers tokenizer: ``from_pretrained``'s return is untyped upstream.
SmokeTokenizer = Any


def _load_smoke_tokenizer(
    model_id: str,
    tokenizer_path: str | None,
    *,
    pad_token: str,
    mask_token: str | None = None,
) -> SmokeTokenizer:
    """Load the tokenizer used for the upload-time smoke-training run (#805).

    Proves the train step against the tokenizer the federation will
    *actually* use, not a hardcoded BERT:
    - Contributor tokenizer → load strictly from the uploaded file (no Hub).
      Pad (and, for MLM, mask) is resolved FROM the shipped vocab; forcing
      the caller's BERT string onto a file lacking it would mint a NEW id
      past the embedding table. Caller strings = fallback.
    - HF tokenizer → ``model_id``, ``bert-base-uncased`` fallback on a
      Hub miss; the mandatory contract is enforced separately at upload.
    """
    if tokenizer_path:
        from tokenizers import Tokenizer
        from transformers import PreTrainedTokenizerFast

        vocab = Tokenizer.from_file(tokenizer_path).get_vocab()
        fast_kwargs: dict[str, str] = {
            "tokenizer_file": tokenizer_path,
            "pad_token": next((f for f in PAD_TOKEN_FORMS if f in vocab), pad_token),
        }
        if mask_token is not None:
            mask = next((f for f in MASK_TOKEN_FORMS if f in vocab), mask_token)
            fast_kwargs["mask_token"] = mask
        return PreTrainedTokenizerFast(**fast_kwargs)

    try:
        return cast(SmokeTokenizer, AutoTokenizer.from_pretrained(model_id))  # pyright: ignore[reportUnknownMemberType]
    except Exception as e:
        if model_id == _FALLBACK_TOKENIZER:
            # Don't loop — if the fallback itself can't load, surface it.
            raise
        say(
            f"Warning: could not load tokenizer for '{model_id}' for the "
            f"synthetic-data validation run ({type(e).__name__}: {e}). "
            f"Falling back to '{_FALLBACK_TOKENIZER}'. The user's model_id "
            f"is unchanged for backend training.",
            level=logging.WARNING,
        )
        return cast(SmokeTokenizer, AutoTokenizer.from_pretrained(_FALLBACK_TOKENIZER))  # pyright: ignore[reportUnknownMemberType]


def text_dummy_dataset(
    model_id: str = "bert-base-uncased",
    num_classes: int = 2,
    max_length: int | None = None,
    tokenizer_path: str | None = None,
) -> TextDataset:
    # Generate synthetic data
    words = [
        "apple",
        "banana",
        "car",
        "dog",
        "elephant",
        "flower",
        "giraffe",
        "happy",
        "ice",
        "jungle",
    ]
    num_samples = 100
    data: list[dict[str, Any]] = [
        {
            "text": " ".join(
                random.choice(words) for _ in range(random.randint(4, 10))
            ),
            "label": random.randint(0, num_classes - 1),
        }
        for _ in range(num_samples)
    ]  # Labels are dynamic based on num_classes

    # Tokenizer — used to tokenize the synthetic strings above with the
    # tokenizer the federation will actually use (#805): the contributor's
    # ``tokenizer.json`` for non-HF models, else the HF ``model_id``.
    tokenizer = _load_smoke_tokenizer(model_id, tokenizer_path, pad_token="[PAD]")

    # Prepare dataset
    if max_length is not None:
        # If max_length is specified, enable truncation and padding to max_length
        encodings = tokenizer(
            [x["text"] for x in data],
            max_length=max_length,
            truncation=True,
            padding="max_length",
        )
    else:
        # If max_length is None, do not explicitly set truncation and padding to max_length
        encodings = tokenizer([x["text"] for x in data], padding=True)
    labels = [x["label"] for x in data]
    return TextDataset(encodings, labels)


def sentence_pair_dummy_dataset(
    model_id: str = "bert-base-uncased",
    num_classes: int = 2,
    max_length: int | None = None,
    tokenizer_path: str | None = None,
) -> TextDataset:
    """Build a synthetic dataset for sentence-pair-classification validation.

    Mirrors ``text_dummy_dataset`` but tokenizes two sentences per sample as a
    *pair* (``tokenizer(text_a, text_b)``) — the encoding the federation
    produces from the dataset's tab-separated ``sentence_a\\tsentence_b``
    rows. The tokenizer joins the pair with ``[SEP]`` (and emits
    ``token_type_ids`` for models that use them) but still yields a single
    ``input_ids`` sequence, so the sequence-classification forward/backward
    path exercised here is identical to text classification. Returned items
    carry ``input_ids``/``attention_mask`` (+ ``token_type_ids`` when present)
    and an integer ``labels`` — the same keys the backend sentence-pair
    dataset produces.
    """
    words = [
        "apple",
        "banana",
        "car",
        "dog",
        "elephant",
        "flower",
        "giraffe",
        "happy",
        "ice",
        "jungle",
    ]
    num_samples = 100
    data: list[dict[str, Any]] = [
        {
            "text_a": " ".join(
                random.choice(words) for _ in range(random.randint(4, 10))
            ),
            "text_b": " ".join(
                random.choice(words) for _ in range(random.randint(4, 10))
            ),
            "label": random.randint(0, num_classes - 1),
        }
        for _ in range(num_samples)
    ]

    tokenizer = _load_smoke_tokenizer(model_id, tokenizer_path, pad_token="[PAD]")

    text_a = [x["text_a"] for x in data]
    text_b = [x["text_b"] for x in data]
    if max_length is not None:
        encodings = tokenizer(
            text_a,
            text_b,
            max_length=max_length,
            truncation=True,
            padding="max_length",
        )
    else:
        encodings = tokenizer(text_a, text_b, padding=True)
    labels = [x["label"] for x in data]
    return TextDataset(encodings, labels)


def token_dummy_dataset(
    model_id: str = "bert-base-uncased",
    num_classes: int = 5,
    max_length: int | None = None,
    seed: int = 42,
    tokenizer_path: str | None = None,
) -> TokenClassificationDummyDataset:
    """Build a synthetic dataset for token-classification validation.

    Mirrors ``text_dummy_dataset`` but with **per-token** labels instead of
    one label per sequence: every non-padding position gets a random tag id
    in ``[0, num_classes)`` and padding positions get ``-100`` so
    ``CrossEntropyLoss`` ignores them — the same convention the backend
    token-classification dataset produces (``input_ids``,
    ``attention_mask``, ``labels`` of shape ``(seq_len,)``).
    """
    words = [
        "apple",
        "banana",
        "car",
        "dog",
        "elephant",
        "flower",
        "giraffe",
        "happy",
        "ice",
        "jungle",
    ]
    num_samples = 100
    texts = [
        " ".join(random.choice(words) for _ in range(random.randint(4, 10)))
        for _ in range(num_samples)
    ]

    tokenizer = _load_smoke_tokenizer(model_id, tokenizer_path, pad_token="[PAD]")

    if max_length is not None:
        encodings = tokenizer(
            texts,
            max_length=max_length,
            truncation=True,
            padding="max_length",
        )
    else:
        encodings = tokenizer(texts, padding=True)

    return TokenClassificationDummyDataset(
        encodings=encodings,
        num_classes=num_classes,
        pad_token_id=tokenizer.pad_token_id,
        seed=seed,
    )
