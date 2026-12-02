from typing import TYPE_CHECKING, Any, cast

import numpy as np
import pandas as pd  # pyright: ignore[reportMissingTypeStubs]

if TYPE_CHECKING:
    from torch.utils.data import DataLoader


def __getattr__(name: str) -> Any:
    # Keeps the old import path for TimeToEventDataset without importing torch
    # when this module loads.
    if name == "TimeToEventDataset":
        from tracebloc.datasets.time_to_event import TimeToEventDataset

        return TimeToEventDataset
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")


def generate_time_to_event_data(
    num_samples: int, num_feature_points: int
) -> tuple[Any, Any, Any]:
    """
    Generate dummy time-to-event data for testing.
    
    Args:
        num_samples: Number of data samples to generate
        num_feature_points: Number of input features/columns (covariates like Age, Treatment, etc.)
    
    Returns:
        features: numpy array of shape (num_samples, num_feature_points) - covariates
        duration: numpy array of shape (num_samples,) - time until event or censoring
        event: numpy array of shape (num_samples,) - binary indicator (1 = event occurred, 0 = censored)
    """
    # Generate dummy features (covariates)
    dummy_data = {
        f"feature_{i}": np.random.uniform(0, 100, num_samples)
        for i in range(num_feature_points)
    }
    
    # Generate duration (time until event or censoring)
    # Using exponential distribution to simulate realistic survival times
    # Scale factor makes times more realistic (e.g., days, months)
    duration = np.random.exponential(scale=100, size=num_samples)
    # Ensure minimum duration of 1
    duration = np.maximum(duration, 1.0)
    
    # Generate event indicators (1 = event occurred, 0 = censored)
    # Approximately 70% events, 30% censored (typical in survival analysis)
    event = np.random.binomial(1, 0.7, num_samples).astype(np.float32)
    
    # Convert dictionary to DataFrame and extract features
    table = cast(Any, pd.DataFrame(dummy_data))
    features = table.iloc[:, :num_feature_points].values
    
    return features, duration, event


def get_time_to_event_dataloader(
    num_samples: int = 50,
    num_feature_points: int = 69,
    batch_size: int = 4,
) -> "DataLoader[Any]":
    """
    Create a DataLoader for time-to-event prediction testing.
    
    Args:
        num_samples: Number of samples (default: 50)
        num_feature_points: Number of input features (default: 69)
        batch_size: Batch size for DataLoader (default: 4)
    
    Returns:
        DataLoader with time-to-event data (features, duration, event)
    """
    # torch is imported at call time so that importing this module, and with it
    # the lifelines and scikit-survival upload handlers, works without torch;
    # only the torch handler calls this.
    from torch.utils.data import DataLoader

    from tracebloc.datasets.time_to_event import TimeToEventDataset

    data_features, duration, event = generate_time_to_event_data(
        num_samples=num_samples,
        num_feature_points=num_feature_points,
    )
    # Create Dataset and DataLoader
    dataset = TimeToEventDataset(data_features, duration, event)
    return DataLoader(dataset, batch_size=batch_size, shuffle=True)
