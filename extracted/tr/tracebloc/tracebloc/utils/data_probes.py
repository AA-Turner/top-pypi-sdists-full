"""Probes over a user's files and data: model and weights paths, image counts,
input channels, dummy datasets and the detection collate function."""

import os
from collections.abc import Collection, Iterable, Mapping
from pathlib import Path
from typing import TYPE_CHECKING, Any

from tracebloc.utils.constants import (
    KEYPOINT_DETECTION,
    YOLO,
    IMAGE_CLASSIFICATION,
    PYTORCH_FRAMEWORK,
    OBJECT_DETECTION,
    SEMANTIC_SEGMENTATION,
)
from tracebloc.utils.safetensors_io import WEIGHTS_EXTENSION

if TYPE_CHECKING:
    import torch
    from torchvision.datasets import FakeData  # pyright: ignore[reportMissingTypeStubs]

    from tracebloc.datasets.keypoint_detection import FakeKeypointDetectionDataset
    from tracebloc.datasets.semantic_segmentation import FakeSemanticSegmentationDataset

    #: The synthetic dataset of one category, or None for a category without one.
    DummyDataset = (
        FakeData
        | list[list[torch.Tensor]]
        | list[tuple[torch.Tensor, dict[str, torch.Tensor]]]
        | FakeKeypointDetectionDataset
        | FakeSemanticSegmentationDataset
        | None
    )

#: The user's ``torch.nn.Module``: typed only by its model file.
UserModel = Any


def get_images_count(images_count: Mapping[str, int]) -> int:
    count = 0
    for key in images_count.keys():
        count += images_count[key]
    return count


def detect_input_channels(model: UserModel, default: int = 3) -> int:
    """Return the input-channel count a PyTorch image model expects.

    Reads ``in_channels`` of the FIRST ``torch.nn.Conv2d`` reached via
    ``model.modules()`` (this includes ViT/timm patch-embed projections,
    which are Conv2d). Returns 1 for grayscale models, 3 for RGB.

    Falls back to ``default`` when the model has no Conv2d (channel count
    is undetectable) or when torch is unavailable. Callers MUST treat the
    fallback as "unknown" and skip channel-based validation in that case.
    """
    try:
        import torch.nn as nn
    except ImportError:  # pragma: no cover - torch always present for CV
        return default

    try:
        modules: Iterable[Any] = model.modules()
    except Exception:  # noqa: BLE001 - the user's model's own modules(); unknown is the answer
        return default

    for module in modules:
        if isinstance(module, nn.Conv2d):
            return module.in_channels
    return default


def dummy_dataset_pytorch(
    data_shape: Any,
    num_classes: int = 2,
    num_images: int = 50,
    num_channels: int = 3,
    category: str = IMAGE_CLASSIFICATION,
    model_type: str = "",
    tmp_path: str = "",
    num_feature_points: int | None = None,
) -> "DummyDataset":
    import torchvision.transforms as transforms  # pyright: ignore[reportMissingTypeStubs]
    import torchvision.datasets as datasets  # pyright: ignore[reportMissingTypeStubs]
    from tracebloc.datasets.detection import FakeObjectDetectionDataset
    from tracebloc.utils.detection_utils import create_yolo_dataset, create_fasterrcnn_dataset
    from tracebloc.datasets.keypoint_detection import FakeKeypointDetectionDataset
    from tracebloc.datasets.semantic_segmentation import FakeSemanticSegmentationDataset

    transform = transforms.Compose(
        [
            transforms.ToTensor(),
        ]
    )

    if category == IMAGE_CLASSIFICATION:
        data_shape = (num_channels, data_shape, data_shape)
        train_dataset = datasets.FakeData(
            size=num_images,
            image_size=data_shape,
            num_classes=num_classes,
            transform=transform,
        )
        return train_dataset

    elif category == OBJECT_DETECTION:
        data_shape = (448, 448)

        fake_dataset = FakeObjectDetectionDataset(
            num_classes=num_classes, num_samples=10, num_channels=num_channels
        )
        classes = fake_dataset.get_classes()
        if model_type == YOLO:
            train_dataset = create_yolo_dataset(
                dataset=fake_dataset, classes=classes, image_size=data_shape, S=7, B=2
            )
            return train_dataset

        else:
            train_dataset = create_fasterrcnn_dataset(
                dataset=fake_dataset, image_size=data_shape
            )
            return train_dataset
    elif category == KEYPOINT_DETECTION:
        if type(data_shape) is int:
            data_shape = (data_shape, data_shape)
        else:
            data_shape = data_shape

        fake_dataset = FakeKeypointDetectionDataset(
            data_shape=data_shape,
            num_images=10,
            num_classes=num_classes,
            transform=transform,
            num_feature_points=num_feature_points,  # pyright: ignore[reportArgumentType] - the keypoint handler's count
            num_channels=num_channels,
        )
        return fake_dataset
    elif category == SEMANTIC_SEGMENTATION:
        if type(data_shape) is int:
            data_shape = (data_shape, data_shape)
        else:
            data_shape = data_shape

        fake_dataset = FakeSemanticSegmentationDataset(
            data_shape=data_shape,
            num_images=10,
            num_classes=num_classes,
            transform=transform,
            num_channels=num_channels,
        )
        return fake_dataset


def validate_kwargs(
    kwargs: Iterable[str],
    allowed_kwargs: Collection[str],
    error_message: str = "Keyword argument not understood:",
) -> None:
    """Checks that all keyword arguments are in the set of allowed keys."""
    for kwarg in kwargs:
        if kwarg not in allowed_kwargs:
            raise TypeError(error_message, kwarg)


# RFC 0004 §11 "flexible-in": pretrained-weight file extensions accepted at
# upload, per framework. Everything is still re-emitted as SafeTensors for the
# tensor frameworks (#315) — this only widens what a user may drop in.
#   PyTorch: bare state_dict / training checkpoint / HF ``pytorch_model.bin``.
#   sklearn family: joblib (the recommended sklearn serializer) + pickle.
_PYTORCH_WEIGHT_EXTS = (".pth", ".pt", ".bin", ".ckpt", ".pkl")


_SKLEARN_WEIGHT_EXTS = (".pkl", ".joblib")


# Union searched by ``get_paths`` before the framework is known — SafeTensors is
# always preferred first. Derived from the per-framework tuples (the source of
# truth) with ``.pkl`` seeded first, so it stays ahead of ``.pth`` and preserves
# the pre-#315 resolution (pickle frameworks resolved ``.pkl`` first).
_ALL_WEIGHT_EXTS = tuple(
    dict.fromkeys((".pkl",) + _PYTORCH_WEIGHT_EXTS + _SKLEARN_WEIGHT_EXTS)
)


def get_paths(**kwargs: Any) -> tuple[str, str, str | None, str]:
    """
    Takes path provided by user as modelname and returns model path, weights path and model name.

    Args:
        path (str): Path to the model file

    Returns:
        tuple: (model_name, model_file_path, weights_file_path, extension)
    """
    validate_kwargs(kwargs=kwargs, allowed_kwargs={"path", "weights_available"})

    model_file_path: str | None = kwargs["path"]
    weights_available: bool = kwargs.get("weights_available", False)
    if model_file_path == "" or model_file_path is None:
        raise ValueError("EmptyPathError")
    # ``Path``, no "/" test: a ``./`` prefix broke ``C:\Users\me\model`` (#898).
    path = Path(model_file_path)

    # Determine file extension (.py or .zip)
    if path.suffix in (".py", ".zip"):
        extension = path.suffix
    else:
        for extension in (".zip", ".py"):
            candidate = path.parent / f"{path.name}{extension}"
            if os.path.exists(str(candidate)):
                path = candidate
                break
        else:
            raise FileNotFoundError(f"Model file not found: {model_file_path}")
    model_file_path = str(path)

    if not os.path.exists(model_file_path):
        raise FileNotFoundError(f"Model file not found: {model_file_path}")

    # Get base path without extension
    base_path = str(path.with_suffix(""))

    # Determine weights path. Prefer a user-provided
    # ``*_weights.safetensors`` (SEC-03 Phase 1), then the legacy
    # ``.pkl`` / ``.pth``. The SDK's own re-emitted SafeTensors never lands
    # here — ``_emit_safetensors_for_upload`` writes to a temp dir precisely
    # so a stale copy can't shadow an updated legacy weights file.
    if weights_available:
        st_path = f"{base_path}_weights.{WEIGHTS_EXTENSION}"
        if os.path.exists(st_path):
            weights_file_path = st_path
        else:
            # Flexible-in (#315): accept any industry-standard weight file the
            # user has, not just ``.pkl``/``.pth``. First existing candidate
            # wins; ``scope_weights_path_to_framework`` refines once the model's
            # framework is parsed. Fall back to ``.pth`` so the existing
            # "weights not found" message is unchanged when nothing exists.
            # NB: a distinct loop var — ``extension`` holds the MODEL suffix
            # (.py/.zip) and is the 4th return value; must not be clobbered.
            # ``isfile`` (not ``exists``) so a checkpoint/SavedModel *directory*
            # named e.g. ``*_weights.ckpt`` is skipped — directory inputs are out
            # of scope this pass and would break the later open()/copy.
            weights_file_path = f"{base_path}_weights.pth"
            for weight_ext in _ALL_WEIGHT_EXTS:
                candidate = f"{base_path}_weights{weight_ext}"
                if os.path.isfile(candidate):
                    weights_file_path = candidate
                    break
    else:
        weights_file_path = None

    model_name = path.stem

    return model_name, model_file_path, weights_file_path, extension


def scope_weights_path_to_framework(
    weights_file_path: str | None, framework: str
) -> str | None:
    """Re-scope a ``get_paths`` weights resolution once the framework is known.

    ``get_paths`` runs before the model file is parsed, so it prefers
    ``*_weights.safetensors`` unconditionally. SEC-03 Phase 1 covers only the
    tensor framework (PyTorch) — sklearn / lifelines / scikit-survival keep the
    pickle path until Phase 2, and feeding them a SafeTensors file would crash
    ``pickle.load``. For those frameworks, fall back to the legacy file in
    ``get_paths``' own order (``.pkl``, then ``.pth``); when neither exists,
    point at the ``.pkl`` so the normal "weights file not found" message
    surfaces.
    """
    if (
        weights_file_path is None
        or framework == PYTORCH_FRAMEWORK
        or not weights_file_path.endswith(f".{WEIGHTS_EXTENSION}")
    ):
        return weights_file_path
    base = weights_file_path[: -len(f".{WEIGHTS_EXTENSION}")]
    # sklearn family keeps the pickle path (Phase 2) but also accepts joblib, the
    # recommended sklearn serializer (#315) — its accepted extensions are the
    # source of truth, with ``.pth`` as a last-resort legacy fallback.
    for extension in _SKLEARN_WEIGHT_EXTS + (".pth",):
        candidate = f"{base}{extension}"
        if os.path.exists(candidate):
            return candidate
    return f"{base}.pkl"


def collate_fn(batch: Iterable[Iterable[Any]]) -> tuple[tuple[Any, ...], ...]:
    """
    Custom collate function for handling varying sizes of tensors and different numbers of objects
    in images during data loading.

    Args:
        batch (list): A batch of data.

    Returns:
        Tuple: Collated batch of data.
    """
    return tuple(zip(*batch, strict=True))
