"""Synthetic NLP datasets for the upload check (RFC-0348 A.2).

The builders that tokenize text and return these are in
tracebloc.utils.synthetic_text and tracebloc.utils.synthetic_self_supervised.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import ClassVar, cast

import torch

from tracebloc.datasets.base import (
    EncodedDataset,
    Encodings,
    SpecialTokenId,
    SyntheticDataset,
    TensorDict,
    UnshiftedLabelsDataset,
)


# Dataset
class TextDataset(SyntheticDataset[TensorDict]):
    _size_attr: ClassVar[str] = "labels"
    _size_is_count: ClassVar[bool] = False

    def __init__(self, encodings: Encodings, labels: Sequence[float]) -> None:
        self.encodings = encodings
        self.labels = labels

    def __getitem__(self, idx: int) -> TensorDict:
        item = {key: torch.tensor(val[idx]) for key, val in self.encodings.items()}
        item["labels"] = torch.tensor(self.labels[idx])
        return item


class MaskedLanguageModelingDataset(EncodedDataset[TensorDict]):
    """Synthetic MLM dataset: applies 80/10/10 masking on-the-fly.

    Used only for the SDK-side functional check (small training loop) so
    the upload pipeline can validate that the user's model accepts MLM
    inputs and produces a per-token logits tensor.
    """

    def __init__(
        self,
        encodings: Encodings,
        mask_token_id: SpecialTokenId,
        pad_token_id: SpecialTokenId,
        vocab_size: int,
        mask_prob: float = 0.15,
        seed: int = 42,
    ) -> None:
        import numpy as np

        self.encodings = encodings
        self.mask_token_id = mask_token_id
        self.pad_token_id = pad_token_id
        self.vocab_size = vocab_size
        self.mask_prob = mask_prob
        self._rng = np.random.default_rng(seed)

    def __getitem__(self, idx: int) -> TensorDict:
        input_ids = list(self.encodings["input_ids"][idx])
        attention_mask = list(self.encodings["attention_mask"][idx])
        labels = [-100] * len(input_ids)

        for i, token_id in enumerate(input_ids):
            # Don't mask padding tokens.
            if token_id == self.pad_token_id:
                continue
            if self._rng.random() < self.mask_prob:
                labels[i] = token_id
                rand = self._rng.random()
                if rand < 0.8:
                    # The one [MASK] token's id, an int: see SpecialTokenId.
                    input_ids[i] = cast(int, self.mask_token_id)
                elif rand < 0.9:
                    input_ids[i] = int(self._rng.integers(0, self.vocab_size))
                # else: keep original — model still predicts it.

        return {
            "input_ids": torch.tensor(input_ids, dtype=torch.long),
            "attention_mask": torch.tensor(attention_mask, dtype=torch.long),
            "labels": torch.tensor(labels, dtype=torch.long),
        }


class TokenClassificationDummyDataset(EncodedDataset[TensorDict]):
    """Synthetic token-classification dataset: random per-token tag ids.

    Used only for the SDK-side functional check (small training loop) so
    the upload pipeline can validate that the user's model accepts token
    inputs and produces ``(batch, seq_len, num_classes)`` logits.
    """

    def __init__(
        self,
        encodings: Encodings,
        num_classes: int,
        pad_token_id: SpecialTokenId,
        seed: int = 42,
    ) -> None:
        import numpy as np

        self.encodings = encodings
        self.num_classes = num_classes
        self.pad_token_id = pad_token_id
        self._rng = np.random.default_rng(seed)

    def __getitem__(self, idx: int) -> TensorDict:
        # Return EVERY tokenizer output key (e.g. token_type_ids for
        # BERT-family tokenizers), not just input_ids/attention_mask: the
        # client's dataset does the same and its HF path forwards
        # ``model(**batch)``, so the upload-time validation batch must
        # carry the same keys the model will see at training time.
        item = {
            key: torch.tensor(values[idx], dtype=torch.long)
            for key, values in self.encodings.items()
        }
        input_ids = list(self.encodings["input_ids"][idx])
        labels = [
            (
                -100
                if token_id == self.pad_token_id
                else int(self._rng.integers(0, self.num_classes))
            )
            for token_id in input_ids
        ]
        item["labels"] = torch.tensor(labels, dtype=torch.long)
        return item


class CausalLanguageModelingDataset(UnshiftedLabelsDataset):
    """Synthetic causal-LM dataset: labels are the (unshifted) input_ids.

    Used only for the SDK-side functional check (small training loop) so the
    upload pipeline can validate that the user's decoder-only model accepts
    causal-LM inputs and produces ``(batch, seq_len, vocab_size)`` logits.

    Following the Hugging Face convention (and the client's
    ``CausalLanguageModelingDataset``), ``labels[i] == input_ids[i]`` on real
    tokens — NOT pre-shifted. The one-position next-token shift is applied
    exactly once downstream (HF models shift internally when given ``labels``;
    the non-HF training branch shifts explicitly). Padding positions carry
    ``-100`` so they are ignored by the loss.
    """


class EmbeddingsDummyDataset(SyntheticDataset[TensorDict]):
    """Synthetic contrastive-embeddings dataset: anchor / positive text pairs.

    Used only for the SDK-side functional check (small training loop) so the
    upload pipeline can validate that the user's text encoder accepts a
    tokenized batch, exposes ``last_hidden_state``, mean-pools to one embedding
    per example, and trains under the in-batch contrastive (InfoNCE) objective.

    Each item carries the anchor / positive ``input_ids`` and ``attention_mask``
    (the keys the backend ``EmbeddingsDataset`` produces). There are no labels —
    embeddings is self-supervised; the target for anchor ``i`` is positive ``i``,
    derived from the pairing at loss time.
    """

    _size_attr: ClassVar[str] = "anchor_encodings"
    _size_is_count: ClassVar[bool] = False
    _size_key: ClassVar[str | None] = "input_ids"

    def __init__(
        self, anchor_encodings: Encodings, positive_encodings: Encodings
    ) -> None:
        self.anchor_encodings = anchor_encodings
        self.positive_encodings = positive_encodings

    def __getitem__(self, idx: int) -> TensorDict:
        return {
            "anchor_input_ids": torch.tensor(
                self.anchor_encodings["input_ids"][idx], dtype=torch.long
            ),
            "anchor_attention_mask": torch.tensor(
                self.anchor_encodings["attention_mask"][idx], dtype=torch.long
            ),
            "positive_input_ids": torch.tensor(
                self.positive_encodings["input_ids"][idx], dtype=torch.long
            ),
            "positive_attention_mask": torch.tensor(
                self.positive_encodings["attention_mask"][idx], dtype=torch.long
            ),
        }


class Seq2SeqDummyDataset(UnshiftedLabelsDataset):
    """Synthetic seq2seq dataset: labels are the (unshifted) input_ids.

    Used only for the SDK-side functional check (small training loop) so the
    upload pipeline can validate that the user's encoder-decoder model accepts
    seq2seq inputs and produces ``(batch, target_seq_len, vocab_size)`` logits.

    The target sequence equals the source (a copy/denoise smoke objective), so
    ``labels[i] == input_ids[i]`` on real tokens — NOT pre-shifted. HF seq2seq
    models build ``decoder_input_ids`` from ``labels`` internally; the non-HF
    training branch teacher-forces on the source and compares logits to labels
    directly (no external shift). Padding positions carry ``-100`` so they are
    ignored by the loss.
    """
