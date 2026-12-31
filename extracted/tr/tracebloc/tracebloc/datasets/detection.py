"""Synthetic object-detection data for the upload check (RFC-0348 A.2)."""

from __future__ import annotations

import random
from collections.abc import Iterator
from typing import TypedDict

import torch

from tracebloc.datasets.base import SyntheticDataset
from tracebloc.datasets import declared_classes as shared_methods


class DetectionTarget(TypedDict):
    """One image's objects: a box and a class index each."""

    boxes: list[tuple[float, float, float, float]]
    labels: list[int]


#: One image and its objects.
DetectionItem = tuple[torch.Tensor, DetectionTarget]


class FakeObjectDetectionDataset(SyntheticDataset[DetectionItem]):
    def __init__(
        self,
        num_samples: int,
        num_classes: int | None = None,
        data_shape: tuple[int, int] = (256, 256),
        num_channels: int = 3,
    ) -> None:
        self.num_samples = num_samples
        self.num_classes = num_classes if num_classes else random.randint(1, 10)
        self.classes = [self._generate_class_name() for _ in range(self.num_classes)]
        self.data_shape = data_shape
        self.num_channels = num_channels
        self.data = self._generate_fake_data()

    def _generate_class_name(self) -> str:
        # Generate a random class name
        return "".join(random.choice("ABCDEFGHIJKLMNOPQRSTUVWXYZ") for _ in range(5))

    def _generate_fake_data(self) -> list[DetectionItem]:
        data: list[DetectionItem] = []
        for _ in range(self.num_samples):
            # Match the model's native input-channel count (1 for grayscale,
            # 3 for RGB) so grayscale detectors aren't false-rejected by
            # hardcoded 3-channel dummy data.
            image = torch.rand((self.num_channels, *self.data_shape))  # Fake image
            num_objects = random.randint(1, 5)
            labels = [
                random.randint(0, self.num_classes - 1) for _ in range(num_objects)
            ]
            boxes = [
                (random.random(), random.random(), random.random(), random.random())
                for _ in range(num_objects)
            ]
            target: DetectionTarget = {"boxes": boxes, "labels": labels}
            data.append((image, target))
        return data

    def __getitem__(self, idx: int) -> DetectionItem:
        return self.data[idx]

    def __iter__(self) -> Iterator[DetectionItem]:
        return iter(self.data)

    def get_classes(self) -> list[str]:
        """The class names, through the method body the upload handlers share."""
        return shared_methods.declared_classes(self)
