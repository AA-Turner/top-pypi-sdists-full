"""AugmentationMethods: part of the LinkModelDataset facade (RFC-0348 D.5).

The public methods are reached through ``LinkModelDataset``, which composes
this mixin; they read and write the facade's own attributes."""

from __future__ import annotations

from tracebloc.training.augmentation import AugmentationConfig


class AugmentationMethods:
    """Image-augmentation setters of :class:`LinkModelDataset`; each delegates to
    :class:`tracebloc.training.augmentation.AugmentationConfig`.
    """

    _aug: AugmentationConfig

    def samplewise_center(self, samplewise_center: bool) -> None:
        """
        Unsupported. This Keras ImageDataGenerator augmentation is not applied
        by the engine, so ``start()`` refuses if it is called. Remove the call
        to configure a valid plan.
        """
        self._aug.samplewise_center(samplewise_center)

    def samplewise_std_normalization(self, samplewise_std_normalization: bool) -> None:
        """
        Unsupported. This Keras ImageDataGenerator augmentation is not applied
        by the engine, so ``start()`` refuses if it is called. Remove the call
        to configure a valid plan.
        """
        self._aug.samplewise_std_normalization(samplewise_std_normalization)

    def rotation_range(self, rotation_range: int) -> None:
        """
        Int. Degree range for random rotations. Only applies to pytorch image models.
        example: trainingObject.rotation_range(2)
        default: 0
        """
        self._aug.rotation_range(rotation_range)

    def width_shift_range(self, width_shift_range: float) -> None:
        """
        Float or int. Only applies to pytorch image models.
        float: fraction of total width, if < 1, or pixels if >= 1.
        int: integer number of pixels from interval (-width_shift_range, +width_shift_range)
        With width_shift_range=2 possible values are integers [-1, 0, +1], same as with width_shift_range=[-1, 0, +1],
        while with width_shift_range=1.0 possible values are floats in the interval [-1.0, +1.0).
        example: trainingObject.width_shift_range(0.1)
        default: 0.0
        """
        self._aug.width_shift_range(width_shift_range)

    def height_shift_range(self, height_shift_range: float) -> None:
        """
        Float or int. Only applies to pytorch image models.
        float: fraction of total height, if < 1, or pixels if >= 1.
        int: integer number of pixels from interval (-height_shift_range, +height_shift_range)
        With height_shift_range=2 possible values are integers [-1, 0, +1], same as with height_shift_range=[-1, 0, +1],
        while with height_shift_range=1.0 possible values are floats in the interval [-1.0, +1.0).
        example: trainingObject.height_shift_range(0.1)
        default: 0.0
        """
        self._aug.height_shift_range(height_shift_range)

    def brightness_range(self, brightness_range: float) -> None:
        """
        Float. Brightness shift value. Only applies to pytorch image models.
        example: trainingObject.brightness_range(0.3)
        default: None
        """
        self._aug.brightness_range(brightness_range)

    def shear_range(self, shear_range: float) -> None:
        """
        Float. Shear Intensity (Shear angle in counter-clockwise direction in degrees). Only applies to pytorch image models.
        example: trainingObject.shear_range(0.2)
        default: 0.0
        """
        self._aug.shear_range(shear_range)

    def zoom_range(self, zoom_range: float | list[float]) -> None:
        """
        Float or [lower, upper]. Range for random zoom, [1-zoom_range, 1+zoom_range]. Only applies to pytorch image models.
        example: trainingObject.zoom_range(0.2)
        default: 0.0
        """
        self._aug.zoom_range(zoom_range)

    def channel_shift_range(self, channel_shift_range: float) -> None:
        """
        Float. Range for random channel shifts. Only applies to pytorch image models.
        example: trainingObject.channel_shift_range(0.4)
        default: 0.0
        """
        self._aug.channel_shift_range(channel_shift_range)

    def fill_mode(self, fill_mode: str) -> None:
        """
        Set fill mode
        parameters: string type values .
        default: 'constant'

        supported fill_mode functions: ["constant", "edge", "symmetric", "reflect", "wrap"] for pytorch

        example: trainingObject.fill_mode("nearest")
        """
        self._aug.fill_mode(fill_mode)

    def cval(self, cval: float) -> None:
        """
        Float or Int. Value used for points outside the boundaries when fill_mode = "constant".
        example: trainingObject.cval(0.3)
        default: 0.0
        """
        self._aug.cval(cval)

    def horizontal_flip(self, horizontal_flip: bool) -> None:
        """
        Unsupported. This Keras ImageDataGenerator augmentation is not applied
        by the engine, so ``start()`` refuses if it is called. Remove the call
        to configure a valid plan.
        """
        self._aug.horizontal_flip(horizontal_flip)

    def vertical_flip(self, vertical_flip: bool) -> None:
        """
        Unsupported. This Keras ImageDataGenerator augmentation is not applied
        by the engine, so ``start()`` refuses if it is called. Remove the call
        to configure a valid plan.
        """
        self._aug.vertical_flip(vertical_flip)

    def rescale(self, rescale: float) -> None:
        """
        rescaling factor. Defaults to None. If None, no rescaling is applied,
        otherwise we multiply the data by the value provided (after applying all other transformations).
        example: trainingObject.rescale(0.003921568627)
        default: None
        """
        self._aug.rescale(rescale)

    def shuffle(self, shuffle: bool) -> None:
        """
        whether to shuffle the data (default: True)
        example: trainingObject.shuffle(False)
        default: True
        """
        self._aug.shuffle(shuffle)
