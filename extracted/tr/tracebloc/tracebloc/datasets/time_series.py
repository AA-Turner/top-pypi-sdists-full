"""Synthetic time-series data for the upload check (RFC-0348 A.2)."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

import numpy as np
import torch
from numpy.typing import NDArray

from tracebloc.datasets.base import SyntheticDataset
from tracebloc.utils.constants import (
    TS_DEFAULT_SEQUENCE_LENGTH,
    TS_DEFAULT_FORECAST_HORIZON,
)


#: A transform applied to one ``(sequence_length, num_features)`` sequence.
SequenceTransform = Callable[[NDArray[np.float32]], Any]


class FakeTimeSeriesDataset(SyntheticDataset[tuple[torch.Tensor, torch.Tensor]]):
    """
    Generates fake time series data for model validation.

    Args:
        num_samples: Number of time series samples to generate
        sequence_length: Length of input sequence (lookback window)
        forecast_horizon: Number of future time steps to predict
        num_features: Number of features/variables in the time series
        transform: Optional transform to apply
    """

    def __init__(
        self,
        num_samples: int = 100,
        sequence_length: int = TS_DEFAULT_SEQUENCE_LENGTH,
        forecast_horizon: int = TS_DEFAULT_FORECAST_HORIZON,
        num_features: int = 1,
        transform: SequenceTransform | None = None,
    ) -> None:
        self.num_samples = num_samples
        self.sequence_length = sequence_length
        self.forecast_horizon = forecast_horizon
        self.num_features = num_features
        self.transform = transform

        # Generate synthetic time series data
        self.sequences, self.targets = self._generate_data()

    def _generate_data(self) -> tuple[NDArray[np.float32], NDArray[np.float32]]:
        """
        Generate synthetic time series data with patterns.
        Creates data with trend, seasonality, and noise components.
        """
        sequences: list[NDArray[np.float64]] = []
        targets: list[NDArray[np.float64]] = []

        total_length = self.sequence_length + self.forecast_horizon

        for _ in range(self.num_samples):
            # Generate time series with multiple components
            t = np.arange(total_length)

            # Base signal for each feature
            data = np.zeros((total_length, self.num_features))

            for f in range(self.num_features):
                # Trend component
                trend = 0.01 * t * np.random.uniform(0.5, 1.5)

                # Seasonal component (daily pattern simulation)
                seasonal = np.sin(2 * np.pi * t / 24) * np.random.uniform(0.5, 2.0)

                # Weekly pattern
                weekly = np.sin(2 * np.pi * t / 168) * np.random.uniform(0.3, 1.0)

                # Random noise
                noise = np.random.normal(0, 0.1, total_length)

                # Combine components
                data[:, f] = (
                    trend + seasonal + weekly + noise + np.random.uniform(10, 100)
                )

            # Split into input sequence and target
            seq = data[: self.sequence_length]
            target = data[self.sequence_length :, 0]  # Predict first feature by default

            sequences.append(seq)
            targets.append(target)

        return np.array(sequences, dtype=np.float32), np.array(
            targets, dtype=np.float32
        )

    def __getitem__(self, idx: int) -> tuple[torch.Tensor, torch.Tensor]:
        sequence: Any = self.sequences[idx]
        target = self.targets[idx]

        if self.transform:
            sequence = self.transform(sequence)

        return torch.tensor(sequence, dtype=torch.float32), torch.tensor(
            target, dtype=torch.float32
        )


class FakeTimeSeriesClassificationDataset(
    SyntheticDataset[tuple[torch.Tensor, torch.Tensor]]
):
    """Fake data for time series *classification* model validation.

    Contract (epic Decision-1): inputs are ``(sequence_length,
    num_features)`` float32, SCALED FIRST and then ZERO POST-PADDED;
    targets are INTEGER class labels. Models derive the padding mask
    internally via ``(x.abs().sum(-1) > 0)``, so every valid timestep
    must be non-zero after scaling and every padded timestep exactly
    zero.

    Samples get VARIABLE valid lengths on purpose: a model that reads
    ``lstm_out[:, -1, :]`` on a padded batch pools hidden state computed
    on zeros, while masked pooling reads the last *valid* timestep — the
    variable lengths make the smoke-train genuinely exercise that
    difference (a flat always-full-length loader would not).

    Args:
        num_samples: Number of sequences to generate
        sequence_length: Padded length of each sequence (pad/truncate cap)
        num_features: Number of features per timestep
        num_classes: Number of distinct integer class labels
        transform: Optional transform applied to the sequence
    """

    def __init__(
        self,
        num_samples: int = 100,
        sequence_length: int = TS_DEFAULT_SEQUENCE_LENGTH,
        num_features: int = 1,
        num_classes: int = 2,
        transform: SequenceTransform | None = None,
    ) -> None:
        self.num_samples = num_samples
        self.sequence_length = sequence_length
        self.num_features = num_features
        self.num_classes = num_classes
        self.transform = transform

        self.sequences, self.targets = self._generate_data()

    def _generate_data(self) -> tuple[NDArray[np.float32], NDArray[np.int64]]:
        """Generate class-conditioned sequences with variable valid lengths.

        Valid lengths cycle from ``sequence_length // 2`` (at least 2) up
        to the full ``sequence_length``, so every batch mixes fully-valid
        and zero-post-padded samples. Values are min-max scaled into
        [0.1, 1.0] BEFORE padding — strictly non-zero, so the models'
        ``(x.abs().sum(-1) > 0)`` mask cannot mistake a valid timestep
        for padding.
        """
        sequences = np.zeros(
            (self.num_samples, self.sequence_length, self.num_features),
            dtype=np.float32,
        )
        targets = np.zeros(self.num_samples, dtype=np.int64)

        # Valid lengths cycle over [min_valid, sequence_length]. Clamp
        # min_valid to the sequence length itself so tiny declared lengths
        # (1 or 2) stay constructible: at sequence_length=1 the modulo
        # divisor below would otherwise be zero (Bugbot, PR #281).
        min_valid = min(self.sequence_length, max(2, self.sequence_length // 2))
        for i in range(self.num_samples):
            label = i % self.num_classes
            valid_length = min_valid + (i % (self.sequence_length - min_valid + 1))
            t = np.arange(valid_length)

            data = np.zeros((valid_length, self.num_features))
            for f in range(self.num_features):
                # Class-conditioned frequency so the labels are learnable
                frequency = (label + 1) / 8.0
                signal = np.sin(2 * np.pi * frequency * t + f)
                noise = np.random.normal(0, 0.1, valid_length)
                data[:, f] = signal + noise

            # "Scale first": per-sample min-max into [0.1, 1.0] so valid
            # timesteps are strictly non-zero, then zero post-pad (the
            # trailing rows of ``sequences[i]`` stay 0.0).
            low, high = data.min(), data.max()
            span = (high - low) if high > low else 1.0
            data = 0.1 + 0.9 * (data - low) / span

            sequences[i, :valid_length, :] = data
            targets[i] = label

        return sequences, targets

    def __getitem__(self, idx: int) -> tuple[torch.Tensor, torch.Tensor]:
        sequence: Any = self.sequences[idx]
        target = self.targets[idx]

        if self.transform:
            sequence = self.transform(sequence)

        return (
            torch.tensor(sequence, dtype=torch.float32),
            torch.tensor(target, dtype=torch.long),
        )
