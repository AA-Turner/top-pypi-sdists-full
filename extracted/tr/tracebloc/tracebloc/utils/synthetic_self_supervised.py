"""Synthetic data for the self-supervised NLP families: MLM, causal LM,
embeddings and seq2seq."""

import random
from typing import Any

from tracebloc.datasets.text import (
    MaskedLanguageModelingDataset,
    CausalLanguageModelingDataset,
    EmbeddingsDummyDataset,
    Seq2SeqDummyDataset,
)
from tracebloc.utils.synthetic_text import (
    _load_smoke_tokenizer,  # pyright: ignore[reportPrivateUsage]
)


def mlm_dummy_dataset(
    model_id: str = "bert-base-uncased",
    max_length: int | None = None,
    mask_prob: float = 0.15,
    seed: int = 42,
    tokenizer_path: str | None = None,
) -> MaskedLanguageModelingDataset:
    """Build a synthetic dataset for masked-language-modeling validation.

    Mirrors ``text_dummy_dataset`` but with BERT-style on-the-fly masking
    (80/10/10) instead of supervised labels: ~``mask_prob`` of tokens are
    replaced with ``[MASK]`` and the original token ids become the labels.
    Non-masked positions get label ``-100`` so ``CrossEntropyLoss`` ignores
    them. Returned items contain ``input_ids``, ``attention_mask`` and
    ``labels`` — the same keys the backend MLM dataset produces.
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

    # MLM masking needs [MASK]/[PAD]; load them onto the wrapper so the ids
    # resolve against the contributor tokenizer's shipped vocab (#805).
    tokenizer = _load_smoke_tokenizer(
        model_id, tokenizer_path, pad_token="[PAD]", mask_token="[MASK]"
    )

    if tokenizer.mask_token_id is None or tokenizer.pad_token_id is None:
        # Guards custom user tokenizers that pass id validation but lack the
        # special tokens needed by MLM masking.
        raise ValueError("Tokenizer for MLM must define both [MASK] and [PAD] tokens.")

    if max_length is not None:
        encodings = tokenizer(
            texts,
            max_length=max_length,
            truncation=True,
            padding="max_length",
        )
    else:
        encodings = tokenizer(texts, padding=True)

    return MaskedLanguageModelingDataset(
        encodings=encodings,
        mask_token_id=tokenizer.mask_token_id,
        pad_token_id=tokenizer.pad_token_id,
        vocab_size=tokenizer.vocab_size,
        mask_prob=mask_prob,
        seed=seed,
    )


def causal_dummy_dataset(
    model_id: str = "bert-base-uncased",
    max_length: int | None = None,
    seed: int = 42,
    tokenizer_path: str | None = None,
) -> CausalLanguageModelingDataset:
    """Build a synthetic dataset for causal-language-modeling validation.

    Causal LM is self-supervised next-token prediction (decoder-only,
    ``AutoModelForCausalLM``-style). Mirrors ``mlm_dummy_dataset`` but with no
    masking: every non-padding position is a supervised target and the labels
    are the **unshifted** ``input_ids`` (the single next-token shift is applied
    downstream in the training loop / loss, never here — pre-shifting would
    double-shift). Padding positions carry ``-100`` so ``CrossEntropyLoss``
    ignores them. Returned items contain ``input_ids``, ``attention_mask`` and
    ``labels`` — the same keys the backend causal-LM dataset produces.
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

    # Load the tokenizer the federation will actually use (#805): a contributor
    # ``tokenizer.json`` (pad="[PAD]") for non-HF models, else the HF
    # ``model_id``. Decoder-only HF tokenizers (GPT-2, Llama) frequently lack a
    # pad token; the causal-LM convention — and the client — set
    # ``pad_token = eos_token`` so batches can be padded.
    tokenizer = _load_smoke_tokenizer(model_id, tokenizer_path, pad_token="[PAD]")
    if tokenizer.pad_token is None:
        if tokenizer.eos_token is not None:
            tokenizer.pad_token = tokenizer.eos_token
        else:
            raise ValueError(
                "Tokenizer for causal LM has neither a pad nor an eos token; "
                "one is required to pad batches for decoder-only training."
            )

    if max_length is not None:
        encodings = tokenizer(
            texts,
            max_length=max_length,
            truncation=True,
            padding="max_length",
        )
    else:
        encodings = tokenizer(texts, padding=True)

    return CausalLanguageModelingDataset(
        encodings=encodings,
        pad_token_id=tokenizer.pad_token_id,
    )


def _contrastive_pairs(seed: int, num_samples: int = 100) -> tuple[list[str], list[str]]:
    """``num_samples`` synthetic anchor sentences, and for each a positive: the
    anchor's words reordered plus one more, so the pair is related but not byte
    identical — closer to a real contrastive pair than a copy."""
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
    rng = random.Random(seed)
    anchors = [
        " ".join(rng.choice(words) for _ in range(rng.randint(4, 10)))
        for _ in range(num_samples)
    ]
    positives = [
        " ".join(rng.sample(a.split(), len(a.split())) + [rng.choice(words)])
        for a in anchors
    ]
    return anchors, positives


def embeddings_dummy_dataset(
    model_id: str = "bert-base-uncased",
    max_length: int | None = None,
    seed: int = 42,
    tokenizer_path: str | None = None,
) -> EmbeddingsDummyDataset:
    """Build a synthetic dataset for contrastive-embeddings validation.

    Embeddings is a self-supervised contrastive NLP shape: the model is a plain
    text encoder (``AutoModel``-style, e.g. MiniLM/BERT) that exposes
    ``last_hidden_state`` — there is no classification / language-model head and
    no label column. The on-disk contract is a ``.txt`` per sample holding a
    tab-separated pair (``anchor\\tpositive``) or triplet
    (``anchor\\tpositive\\tnegative``); the training container mean-pools the
    encoder output (attention-mask aware) and applies an in-batch (+ optional
    hard-negative) InfoNCE loss.

    The upload-time functional check only needs to prove the model accepts a
    tokenized batch and produces a ``(batch, seq_len, hidden)`` hidden-state
    tensor that mean-pools and trains under the contrastive objective, so this
    emits **anchor/positive** pairs only (the common case — the uploader uses
    in-batch negatives). Each pair is two short synthetic sentences. Returned
    items carry ``anchor_input_ids`` / ``anchor_attention_mask`` /
    ``positive_input_ids`` / ``positive_attention_mask`` — the same anchor /
    positive keys the backend ``EmbeddingsDataset`` produces.
    """
    anchors, positives = _contrastive_pairs(seed)

    # Load the tokenizer the federation will actually use (#805): a contributor
    # ``tokenizer.json`` (pad="[PAD]") for non-HF models, else the HF
    # ``model_id``. Sentence-embedding HF tokenizers usually ship a pad token
    # (MiniLM/BERT), but mirror the causal-LM/seq2seq fallback (pad=eos) for any
    # that don't — mean pooling needs a pad token to build the attention mask.
    tokenizer = _load_smoke_tokenizer(model_id, tokenizer_path, pad_token="[PAD]")
    if tokenizer.pad_token is None:
        if tokenizer.eos_token is not None:
            tokenizer.pad_token = tokenizer.eos_token
        else:
            raise ValueError(
                "Tokenizer for embeddings has neither a pad nor an eos token; "
                "one is required to pad batches and mask padding during mean "
                "pooling."
            )

    tok_kwargs: dict[str, Any] = {}
    if max_length is not None:
        tok_kwargs = {
            "max_length": max_length,
            "truncation": True,
            "padding": "max_length",
        }
    else:
        tok_kwargs = {"padding": True}
    anchor_enc = tokenizer(anchors, **tok_kwargs)
    positive_enc = tokenizer(positives, **tok_kwargs)

    return EmbeddingsDummyDataset(anchor_enc, positive_enc)


def seq2seq_dummy_dataset(
    model_id: str = "bert-base-uncased",
    max_length: int | None = None,
    seed: int = 42,
    tokenizer_path: str | None = None,
) -> Seq2SeqDummyDataset:
    """Build a synthetic dataset for sequence-to-sequence validation.

    Seq2seq is encoder-decoder (``AutoModelForSeq2SeqLM``-style, e.g. T5/BART).
    The upload-time functional check only needs to prove the model accepts a
    source sequence, runs teacher-forced decoding, and produces ``(batch,
    target_seq_len, vocab_size)`` logits — so this mirrors ``causal_dummy_dataset``
    with a trivial self-supervised copy/denoise objective: the target equals the
    source, so ``labels`` are the **unshifted** ``input_ids``. Unlike causal LM
    there is no external next-token shift — HF seq2seq models build
    ``decoder_input_ids`` from ``labels`` internally (shift-right + start token)
    and the logits align directly with the labels; the non-HF training branch
    feeds the source as decoder input and compares logits to labels directly.
    Padding positions carry ``-100`` so ``CrossEntropyLoss`` ignores them.
    Returned items contain ``input_ids``, ``attention_mask`` and ``labels``.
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

    # Load the tokenizer the federation will actually use (#805): a contributor
    # ``tokenizer.json`` (pad="[PAD]") for non-HF models, else the HF
    # ``model_id``. Seq2seq HF tokenizers usually ship a pad token (T5/BART),
    # but mirror the causal-LM fallback (pad=eos) for any that don't.
    tokenizer = _load_smoke_tokenizer(model_id, tokenizer_path, pad_token="[PAD]")
    if tokenizer.pad_token is None:
        if tokenizer.eos_token is not None:
            tokenizer.pad_token = tokenizer.eos_token
        else:
            raise ValueError(
                "Tokenizer for seq2seq has neither a pad nor an eos token; "
                "one is required to pad batches for encoder-decoder training."
            )

    if max_length is not None:
        encodings = tokenizer(
            texts,
            max_length=max_length,
            truncation=True,
            padding="max_length",
        )
    else:
        encodings = tokenizer(texts, padding=True)

    return Seq2SeqDummyDataset(
        encodings=encodings,
        pad_token_id=tokenizer.pad_token_id,
    )
