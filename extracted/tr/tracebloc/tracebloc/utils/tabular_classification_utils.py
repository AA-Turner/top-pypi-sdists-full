from typing import Any, cast

import numpy as np
import pandas as pd  # pyright: ignore[reportMissingTypeStubs]


def generate_tabular_data(num_samples: int, num_feature_points: int, num_classes: int):
    # Generate dummy data with simpler column names and only float/int values
    dummy_data: dict[str, Any] = {
        "a": np.random.randint(0, 10000, num_samples),
        "b": np.random.uniform(0, 1000, num_samples),
        "c": np.random.randint(0, 500, num_samples),
        "d": np.random.uniform(5000, 10000, num_samples),
        "e": np.random.randint(0, 3000, num_samples),
        "f": np.random.uniform(100, 1000, num_samples),
        "g": np.random.randint(0, 500, num_samples),
        "h": np.random.uniform(0, 500, num_samples),
        "i": np.random.uniform(0, 100, num_samples),
        "j": np.random.randint(0, 1000, num_samples),
        "k": np.random.uniform(0, 500, num_samples),
        "l": np.random.uniform(0, 200, num_samples),
        "m": np.random.randint(0, 2000, num_samples),
        "n": np.random.uniform(0, 300, num_samples),
        "o": np.random.uniform(0, 10, num_samples),
        "p": np.random.randint(0, 200, num_samples),
        "q": np.random.uniform(0, 500, num_samples),
        "r": np.random.uniform(0, 1000, num_samples),
        "s": np.random.uniform(0, 1000, num_samples),
        "t": np.random.uniform(0, 1000, num_samples),
        "u": np.random.uniform(0, 1000, num_samples),
        "v": np.random.uniform(0, 1000, num_samples),
        "w": np.random.randint(0, 100, num_samples),
        "x": np.random.uniform(0, 10, num_samples),
        "y": np.random.randint(0, 100, num_samples),
        "z": np.random.uniform(0, 500, num_samples),
        "aa": np.random.uniform(0, 500, num_samples),
        "ab": np.random.uniform(0, 1000, num_samples),
        "ac": np.random.uniform(0, 500, num_samples),
        "ad": np.random.uniform(0, 500, num_samples),
        "ae": np.random.randint(0, 100, num_samples),
        "af": np.random.uniform(0, 500, num_samples),
        "ag": np.random.uniform(0, 10, num_samples),
        "ah": np.random.uniform(0, 10, num_samples),
        "ai": np.random.uniform(0, 500, num_samples),
        "aj": np.random.uniform(0, 500, num_samples),
        "ak": np.random.uniform(0, 500, num_samples),
        "al": np.random.uniform(0, 500, num_samples),
        "am": np.random.uniform(0, 500, num_samples),
        "an": np.random.uniform(0, 500, num_samples),
        "ao": np.random.uniform(0, 500, num_samples),
        "ap": np.random.uniform(0, 500, num_samples),
        "aq": np.random.uniform(0, 500, num_samples),
        "ar": np.random.uniform(0, 500, num_samples),
        "as": np.random.uniform(0, 500, num_samples),
        "at": np.random.uniform(0, 500, num_samples),
        "au": np.random.uniform(0, 500, num_samples),
        "av": np.random.uniform(0, 500, num_samples),
        "aw": np.random.uniform(0, 500, num_samples),
        "ax": np.random.uniform(0, 500, num_samples),
        "ay": np.random.uniform(0, 500, num_samples),
        "az": np.random.uniform(0, 500, num_samples),
        "ba": np.random.uniform(0, 500, num_samples),
        "bb": np.random.uniform(0, 500, num_samples),
        "bc": np.random.uniform(0, 500, num_samples),
        "bd": np.random.uniform(0, 500, num_samples),
        "be": np.random.uniform(0, 500, num_samples),
        "bf": np.random.uniform(0, 500, num_samples),
        "bg": np.random.uniform(0, 500, num_samples),
        "bh": np.random.uniform(0, 500, num_samples),
        "bi": np.random.uniform(0, 500, num_samples),
        "bj": np.random.randint(0, 2, num_samples),  # Binary class label
    }

    # Generate dummy data with exactly 69 features and only float/int values
    dummy_data = {
        f"feature_{i}": np.random.uniform(0, 100, num_samples)
        for i in range(num_feature_points)
    }
    dummy_data["label"] = np.random.randint(
        0, num_classes, num_samples
    )  # Binary class label

    table = cast(Any, pd.DataFrame(dummy_data))
    features = table.iloc[:, :num_feature_points].values
    labels = table["label"].values
    return features, labels


def get_numpy_batches(
    num_samples: int = 50, num_feature_points: int = 69, batch_size: int = 4, num_classes: int = 2
) -> list[tuple[Any, Any]]:
    """Shuffled ``(features, labels)`` NumPy batch list of synthetic data.

    Torch-free counterpart of :func:`get_dataloader` for the sklearn upload
    path: estimators fit on NumPy directly, and routing the smoke-check data
    through a torch ``DataLoader`` forced sklearn-only users to install the
    multi-GB torch package just to upload. Mirrors the torch
    loader's semantics — float32, shuffled, final partial batch kept.
    """
    features, labels = generate_tabular_data(
        num_samples=num_samples,
        num_feature_points=num_feature_points,
        num_classes=num_classes,
    )
    features = features.astype(np.float32)
    labels = labels.astype(np.float32)
    order = np.random.permutation(len(labels))  # pyright: ignore[reportUnknownMemberType] - numpy>=2.5 stubs: ArrayLike's Buffer is Unknown at pythonVersion 3.11
    return [
        (features[order[i : i + batch_size]], labels[order[i : i + batch_size]])
        for i in range(0, len(order), batch_size)
    ]


def get_dataloader(
    num_samples: int = 50, num_feature_points: int = 69, batch_size: int = 4, num_classes: int = 2
) -> Any:
    # torch is imported lazily so that importing this module — and with it
    # the sklearn upload path — works without torch installed; only the
    # torch handler calls this.
    from torch.utils.data import DataLoader

    from tracebloc.datasets.tabular import TabularClassificationDataset

    data_features, labels = generate_tabular_data(
        num_samples=num_samples,
        num_feature_points=num_feature_points,
        num_classes=num_classes,
    )
    # Create Dataset and DataLoader
    dataset = TabularClassificationDataset(data_features, labels)
    return DataLoader(dataset, batch_size=batch_size, shuffle=True)
