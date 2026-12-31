from typing import Any, cast

import numpy as np
import pandas as pd  # pyright: ignore[reportMissingTypeStubs]


def generate_tabular_data(num_samples: int, num_feature_points: int, num_classes: int):
    # ``num_feature_points`` float features and one integer label per row.
    dummy_data: dict[str, Any] = {
        f"feature_{i}": np.random.uniform(0, 100, num_samples)
        for i in range(num_feature_points)
    }
    # Class labels 0 .. num_classes - 1
    dummy_data["label"] = np.random.randint(0, num_classes, num_samples)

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

    With two or more classes, every batch of two or more rows holds at least two
    of them: many classifiers refuse to fit a single class, so a one-class batch
    fails the check on its own random data, not on the model.
    """
    features, labels = generate_tabular_data(
        num_samples=num_samples,
        num_feature_points=num_feature_points,
        num_classes=num_classes,
    )
    features = features.astype(np.float32)
    labels = labels.astype(np.float32)
    order = np.random.permutation(len(labels))  # pyright: ignore[reportUnknownMemberType] - numpy>=2.5 stubs: ArrayLike's Buffer is Unknown at pythonVersion 3.11
    batches = [order[i : i + batch_size] for i in range(0, len(order), batch_size)]
    if num_classes > 1:
        for rows in batches:
            if len(rows) > 1 and len(set(labels[rows])) == 1:
                labels[rows[-1]] = (labels[rows[-1]] + 1) % num_classes
    return [(features[rows], labels[rows]) for rows in batches]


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
