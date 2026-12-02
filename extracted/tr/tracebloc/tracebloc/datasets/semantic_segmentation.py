"""Synthetic semantic-segmentation data for the upload check (RFC-0348 A.2)."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any, ClassVar

import numpy as np
import torch
from numpy.typing import NDArray

from tracebloc.datasets.base import SyntheticDataset


class FakeSemanticSegmentationDataset(SyntheticDataset[tuple[Any, torch.Tensor]]):
    """
    A fake dataset for semantic segmentation testing.
    Creates random images and corresponding segmentation masks.
    """

    _size_attr: ClassVar[str] = "num_images"

    def __init__(
        self,
        data_shape: int | tuple[int, int],
        num_images: int = 10,
        num_classes: int = 2,
        transform: Callable[[NDArray[np.float32]], Any] | None = None,
        num_channels: int = 3,
    ) -> None:
        self.data_shape = data_shape
        self.num_images = num_images
        self.num_classes = num_classes
        self.transform = transform
        self.num_channels = num_channels

        # Create fake data
        self.images: list[NDArray[np.float32]] = []
        self.masks: list[NDArray[np.int64]] = []

        for _ in range(num_images):
            # Create random image with the model's native channel count
            # (1 for grayscale models, 3 for RGB). Channels-last HWC here;
            # __getitem__ / ToTensor moves it to CHW.
            if isinstance(data_shape, int):
                img = np.random.rand(data_shape, data_shape, num_channels).astype(
                    np.float32
                )
            else:
                img = np.random.rand(data_shape[0], data_shape[1], num_channels).astype(
                    np.float32
                )

            # Create random segmentation mask
            if isinstance(data_shape, int):
                mask = np.random.randint(
                    0, num_classes, (data_shape, data_shape), dtype=np.int64
                )
            else:
                mask = np.random.randint(
                    0, num_classes, (data_shape[0], data_shape[1]), dtype=np.int64
                )

            self.images.append(img)
            self.masks.append(mask)

    def __getitem__(self, idx: int) -> tuple[Any, torch.Tensor]:
        image: Any = self.images[idx]
        mask = self.masks[idx]

        # torch's stub leaves ``from_numpy``'s parameter untyped, hence the ignores.
        if self.transform:
            image = self.transform(image)
            # For masks, we don't apply the same transforms as they are labels
            mask = torch.from_numpy(mask)  # pyright: ignore[reportUnknownMemberType]
        else:
            # Default transform to tensor, HWC to CHW
            image = torch.from_numpy(image).permute(2, 0, 1)  # pyright: ignore[reportUnknownMemberType]
            mask = torch.from_numpy(mask)  # pyright: ignore[reportUnknownMemberType]

        return image, mask
