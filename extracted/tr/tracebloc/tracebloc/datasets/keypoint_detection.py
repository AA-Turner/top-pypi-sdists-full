"""Synthetic keypoint-detection data for the upload check (RFC-0348 A.2)."""

from __future__ import annotations

import random
from collections.abc import Callable
from typing import Any, ClassVar

import numpy as np
import torch
from PIL import Image

from tracebloc.datasets.base import SyntheticDataset, TensorDict


class FakeKeypointDetectionDataset(SyntheticDataset[tuple[Any, TensorDict]]):
    _size_attr: ClassVar[str] = "num_images"

    def __init__(
        self,
        num_images: int,
        data_shape: tuple[int, int],
        num_feature_points: int = 4,
        num_classes: int = 10,
        transform: Callable[[Image.Image], Any] | None = None,
        num_channels: int = 3,
    ) -> None:
        self.num_images = num_images
        self.data_shape = data_shape  # e.g., (2448, 2648)
        self.num_feature_points = num_feature_points
        self.num_classes = num_classes
        self.transform = transform
        self.num_channels = num_channels

    def __getitem__(self, idx: int) -> tuple[Any, TensorDict]:
        # Create a blank image with the model's native channel count
        # ("L" => 1-channel grayscale, "RGB" => 3-channel). ToTensor in
        # the transform yields the matching CHW tensor.
        mode = "L" if self.num_channels == 1 else "RGB"
        image: Any = Image.new(mode, self.data_shape, color="white")

        # Generate keypoints
        keypoints = self.generate_random_keypoints(
            self.num_feature_points, self.data_shape
        )

        # Calculate bounding box
        bboxes = self.get_bbox(keypoints)

        # Transformation logic
        if self.transform:
            image = self.transform(image)

        # Create target dictionary
        target: TensorDict = {
            "boxes": torch.as_tensor([bboxes], dtype=torch.float32),
            "labels": torch.randint(
                0, self.num_classes, (1,)
            ),  # Random class for the object
            "image_id": torch.tensor([idx]),
            "area": torch.tensor([(bboxes[2] - bboxes[0]) * (bboxes[3] - bboxes[1])]),
            "iscrowd": torch.tensor([0]),
            "keypoints": torch.as_tensor(keypoints, dtype=torch.float32),
            "heatmap": self.generate_heatmap(keypoints),
        }

        return image, target

    def generate_random_keypoints(
        self, num_feature_points: int, size: tuple[int, int]
    ) -> list[list[int]]:
        return [
            [random.randrange(s) for s in size] + [1]
            for _ in range(num_feature_points)
        ]

    def get_bbox(self, keypoints: list[list[int]]) -> list[int]:
        x_coords = [kp[0] for kp in keypoints]
        y_coords = [kp[1] for kp in keypoints]
        return [min(x_coords), min(y_coords), max(x_coords), max(y_coords)]

    def generate_heatmap(
        self, keypoints: list[list[int]], sigma: float = 2
    ) -> torch.Tensor:
        heatmaps = np.zeros(
            (len(keypoints), self.data_shape[0], self.data_shape[1]), dtype=np.float32
        )

        for i, (x, y, _visibility) in enumerate(keypoints):
            if x > 0 and y > 0:  # valid keypoint
                # A row of column indices and a column of row indices; the
                # sum below broadcasts them to the (height, width) grid.
                xx = np.arange(self.data_shape[1])[np.newaxis, :]
                yy = np.arange(self.data_shape[0])[:, np.newaxis]
                heatmaps[i] = np.exp(-((xx - x) ** 2 + (yy - y) ** 2) / (2 * sigma**2))

        return torch.tensor(heatmaps, dtype=torch.float32)
