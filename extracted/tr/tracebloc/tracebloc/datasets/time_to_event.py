"""Time-to-event dataset for the upload check (RFC-0348 A.2)."""

from __future__ import annotations

from typing import Any, ClassVar

import numpy as np
import torch
from numpy.typing import NDArray

from tracebloc.datasets.base import SyntheticDataset


# Custom dataset for time-to-event prediction
class TimeToEventDataset(
    SyntheticDataset[tuple[torch.Tensor, torch.Tensor, torch.Tensor]]
):
    _size_attr: ClassVar[str] = "duration"
    _size_is_count: ClassVar[bool] = False

    def __init__(
        self, features: NDArray[Any], duration: NDArray[Any], event: NDArray[Any]
    ) -> None:
        """
        Initialize time-to-event dataset.

        Args:
            features: numpy array of shape (n_samples, n_features) - covariates
            duration: numpy array of shape (n_samples,) - time until event or censoring
            event: numpy array of shape (n_samples,) - binary indicator (1 = event, 0 = censored)
        """
        self.features = features.astype(np.float32)
        self.duration = duration.astype(np.float32)
        self.event = event.astype(np.float32)

    def __getitem__(self, idx: int) -> tuple[torch.Tensor, torch.Tensor, torch.Tensor]:
        return (
            torch.tensor(self.features[idx]),
            torch.tensor(self.duration[idx]),
            torch.tensor(self.event[idx]),
        )
