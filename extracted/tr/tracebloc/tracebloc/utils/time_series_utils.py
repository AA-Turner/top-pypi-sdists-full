from typing import Any

from torch.utils.data import DataLoader

from tracebloc.utils.constants import (
    TS_DEFAULT_SEQUENCE_LENGTH,
    TS_DEFAULT_FORECAST_HORIZON,
)


from tracebloc.datasets.time_series import (
    FakeTimeSeriesDataset,
    FakeTimeSeriesClassificationDataset,
)


def get_time_series_dataloader(
    num_samples: int = 50,
    sequence_length: int = TS_DEFAULT_SEQUENCE_LENGTH,
    forecast_horizon: int = TS_DEFAULT_FORECAST_HORIZON,
    num_features: int = 1,
    batch_size: int = 8,
) -> DataLoader[Any]:
    """
    Create a DataLoader for time series data.
    
    Args:
        num_samples: Number of samples to generate
        sequence_length: Length of input sequences (lookback window)
        forecast_horizon: Number of steps to forecast
        num_features: Number of features in the time series
        batch_size: Batch size for the DataLoader
    
    Returns:
        DataLoader: PyTorch DataLoader with time series data
    """
    dataset = FakeTimeSeriesDataset(
        num_samples=num_samples,
        sequence_length=sequence_length,
        forecast_horizon=forecast_horizon,
        num_features=num_features,
    )
    return DataLoader(dataset, batch_size=batch_size, shuffle=True)


def get_time_series_classification_dataloader(
    num_samples: int = 50,
    sequence_length: int = TS_DEFAULT_SEQUENCE_LENGTH,
    num_features: int = 1,
    num_classes: int = 2,
    batch_size: int = 8,
) -> DataLoader[Any]:
    """Create a DataLoader of fake time series classification data.

    Batches are ``(B, sequence_length, num_features)`` float32 inputs
    (scaled first, zero post-padded, variable valid lengths) and ``(B,)``
    integer class targets.

    Args:
        num_samples: Number of sequences to generate
        sequence_length: Padded length of each sequence (pad/truncate cap)
        num_features: Number of features per timestep
        num_classes: Number of distinct integer class labels
        batch_size: Batch size for the DataLoader

    Returns:
        DataLoader: PyTorch DataLoader with fake classification data
    """
    dataset = FakeTimeSeriesClassificationDataset(
        num_samples=num_samples,
        sequence_length=sequence_length,
        num_features=num_features,
        num_classes=num_classes,
    )
    return DataLoader(dataset, batch_size=batch_size, shuffle=True)
