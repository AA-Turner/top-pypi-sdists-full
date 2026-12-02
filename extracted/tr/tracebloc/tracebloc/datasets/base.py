"""Shared bases for the synthetic datasets (RFC-0348 A.2)."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Any, ClassVar, TypeVar

import torch
from torch.utils.data import Dataset

#: What one ``__getitem__`` returns.
ItemT_co = TypeVar("ItemT_co", covariant=True)

#: A tokenizer's output: each key (``input_ids``, ``attention_mask``, ...) maps
#: to one row of token ids per example.
Encodings = Mapping[str, Sequence[Sequence[int]]]

#: The tensors one encoded example is made of, by name.
TensorDict = dict[str, torch.Tensor]

#: A special token's id (``tokenizer.pad_token_id``) as ``transformers`` types it:
#: read through an untyped ``__getattr__`` that can answer any shape
#: ``convert_tokens_to_ids`` returns. A single token's id is an ``int`` or ``None``.
SpecialTokenId = int | list[int] | str | list[str] | None


class SyntheticDataset(Dataset[ItemT_co]):
    """Dataset whose length comes from one attribute.

    ``_size_attr`` names the attribute. When ``_size_is_count`` is true the
    attribute already holds the count (e.g. ``num_samples``); otherwise the
    length of the attribute is used, indexing ``_size_key`` first when set
    (e.g. ``encodings["input_ids"]``).
    """

    _size_attr: ClassVar[str] = "num_samples"
    _size_is_count: ClassVar[bool] = True
    _size_key: ClassVar[str | None] = None

    def __len__(self) -> int:
        size: Any = getattr(self, self._size_attr)
        if self._size_is_count:
            return size
        if self._size_key is not None:
            size = size[self._size_key]
        return len(size)


class EncodedDataset(SyntheticDataset[ItemT_co]):
    """Dataset over tokenizer ``encodings``; length is the number of input_ids rows."""

    _size_attr: ClassVar[str] = "encodings"
    _size_is_count: ClassVar[bool] = False
    _size_key: ClassVar[str | None] = "input_ids"


class UnshiftedLabelsDataset(EncodedDataset[TensorDict]):
    """Encoded dataset whose labels are the unshifted input_ids, padding -> -100."""

    def __init__(self, encodings: Encodings, pad_token_id: SpecialTokenId) -> None:
        self.encodings = encodings
        self.pad_token_id = pad_token_id

    def __getitem__(self, idx: int) -> TensorDict:
        input_ids = list(self.encodings["input_ids"][idx])
        attention_mask = list(self.encodings["attention_mask"][idx])
        labels = [
            -100 if token_id == self.pad_token_id else token_id
            for token_id in input_ids
        ]
        return {
            "input_ids": torch.tensor(input_ids, dtype=torch.long),
            "attention_mask": torch.tensor(attention_mask, dtype=torch.long),
            "labels": torch.tensor(labels, dtype=torch.long),
        }
