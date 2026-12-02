"""Tabular datasets for the upload check (RFC-0348 A.2)."""

from __future__ import annotations

from typing import Any, ClassVar, Protocol

import numpy as np
import torch
from numpy.typing import NDArray

from tracebloc.datasets.base import SyntheticDataset


class Float32Castable(Protocol):
    """An array ``.astype(np.float32)`` reads: an ndarray, or a pandas ExtensionArray."""

    def astype(self, dtype: type[np.float32]) -> NDArray[np.float32]: ...

#: One row: its features and its target.
TabularItem = tuple[torch.Tensor, torch.Tensor]


# Custom dataset for regression
class TabularRegressionDataset(SyntheticDataset[TabularItem]):
    _size_attr: ClassVar[str] = "targets"
    _size_is_count: ClassVar[bool] = False

    def __init__(self, features: NDArray[Any], targets: NDArray[Any]) -> None:
        self.features = features.astype(np.float32)
        self.targets = targets.astype(np.float32)  # Continuous values, not classes

    def __getitem__(self, idx: int) -> TabularItem:
        return torch.tensor(self.features[idx]), torch.tensor(self.targets[idx])


class TabularClassificationDataset(SyntheticDataset[TabularItem]):
    """Tabular classification rows (features, float32 labels)."""

    _size_attr: ClassVar[str] = "labels"
    _size_is_count: ClassVar[bool] = False

    def __init__(
        self,
        features: NDArray[Any],
        # A DataFrame column's ``.values``, which pandas types as either.
        labels: Float32Castable,
    ) -> None:
        self.features = features.astype(np.float32)
        self.labels = labels.astype(np.float32)

    def __getitem__(self, idx: int) -> TabularItem:
        return torch.tensor(self.features[idx]), torch.tensor(self.labels[idx])
