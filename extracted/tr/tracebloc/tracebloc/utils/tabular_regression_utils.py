from typing import TYPE_CHECKING, Any, cast

import numpy as np
import pandas as pd  # pyright: ignore[reportMissingTypeStubs]

if TYPE_CHECKING:
    from torch.utils.data import DataLoader


def __getattr__(name: str) -> Any:
    # Keeps the old import path for TabularRegressionDataset without importing
    # torch when this module loads, so the sklearn upload path needs no torch.
    if name == "TabularRegressionDataset":
        from tracebloc.datasets.tabular import TabularRegressionDataset

        return TabularRegressionDataset
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")


def generate_tabular_regression_data(
    num_samples: int, num_feature_points: int, output_dim: Any = 1
) -> tuple[Any, Any]:
    """
    Generate dummy tabular data for regression testing.
    
    Args:
        num_samples: Number of data samples to generate
        num_feature_points: Number of input features/columns
        output_dim: Number of output dimensions (1 for single output, >1 for multi-output regression).
                    If None or empty string, defaults to 1 for single-output regression.
    
    Returns:
        features: numpy array of shape (num_samples, num_feature_points)
        targets: numpy array of shape (num_samples, output_dim) with continuous values
    """
    # Default to single-output regression if output_dim is None or empty string
    if output_dim is None or output_dim == "":
        output_dim = 1
    
    # Generate dummy features (same as classification)
    dummy_data = {
        f"feature_{i}": np.random.uniform(0, 100, num_samples)
        for i in range(num_feature_points)
    }
    
    # Generate continuous target values instead of class labels
    # For single-output regression: shape (num_samples,)
    # For multi-output regression: shape (num_samples, output_dim)
    if output_dim == 1:
        # Single output: generate values in a reasonable range (e.g., 0-1000)
        targets = np.random.uniform(0, 1000, num_samples)
    else:
        # Multi-output: generate values for each output dimension
        targets = np.random.uniform(0, 1000, (num_samples, output_dim))
    
    # Convert dictionary to DataFrame and extract features and targets
    table = cast(Any, pd.DataFrame(dummy_data))
    features = table.iloc[:, :num_feature_points].values
    return features, targets


def get_regression_numpy_batches(
    num_samples: int = 50,
    num_feature_points: int = 69,
    batch_size: int = 4,
    output_dim: Any = 1,
) -> list[tuple[Any, Any]]:
    """Shuffled ``(features, targets)`` NumPy batch list of synthetic regression
    data: the torch-free counterpart of :func:`get_regression_dataloader` for
    the sklearn upload path. Float32, shuffled, final partial batch kept."""
    features, targets = generate_tabular_regression_data(
        num_samples=num_samples,
        num_feature_points=num_feature_points,
        output_dim=output_dim,
    )
    features = features.astype(np.float32)
    targets = targets.astype(np.float32)
    order = np.random.permutation(len(targets))  # pyright: ignore[reportUnknownMemberType] - numpy>=2.5 stubs: ArrayLike's Buffer is Unknown at pythonVersion 3.11
    return [
        (features[order[i : i + batch_size]], targets[order[i : i + batch_size]])
        for i in range(0, len(order), batch_size)
    ]


def get_regression_dataloader(
    num_samples: int = 50,
    num_feature_points: int = 69,
    batch_size: int = 4,
    output_dim: Any = 1,
) -> "DataLoader[Any]":
    """
    Create a DataLoader for regression testing.
    
    Args:
        num_samples: Number of samples (default: 50)
        num_feature_points: Number of input features (default: 69)
        batch_size: Batch size for DataLoader (default: 4)
        output_dim: Number of output dimensions (default: 1). If None or empty string, defaults to 1.
    
    Returns:
        DataLoader with regression data
    """
    data_features, targets = generate_tabular_regression_data(
        num_samples=num_samples,
        num_feature_points=num_feature_points,
        output_dim=output_dim,
    )
    # torch is imported here, not at module load: only the torch handler calls this.
    from torch.utils.data import DataLoader

    from tracebloc.datasets.tabular import TabularRegressionDataset

    dataset = TabularRegressionDataset(data_features, targets)
    return DataLoader(dataset, batch_size=batch_size, shuffle=True)

