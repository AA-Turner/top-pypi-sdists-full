"""AugmentationConfig — data-augmentation state extracted from LinkModelDataset.

Part of SDK.3 (god-class decomposition). Holds the 18 image-aug /
dataset-shuffle fields (``featurewise_*``, ``samplewise_*``,
``zca_whitening``, ``rotation_range``, ``width_shift_range``,
``height_shift_range``, ``brightness_range``, ``shear_range``,
``zoom_range``, ``channel_shift_range``, ``fill_mode``, ``cval``,
``horizontal_flip``, ``vertical_flip``, ``rescale``, ``shuffle``) and
their validators.

:class:`LinkModelDataset` composes one of these as ``self.__aug`` and
delegates the matching public methods. Each setter reports through the
``on_valid`` / ``on_invalid`` callbacks with its public name as the error
key (RFC-0348 D.1).

``channel_shift_range`` reads ``data_type`` at call time, which is
mutable on the facade (``data_type()`` setter), so it's injected as
a ``get_data_type`` callable rather than a snapshot.
"""

from __future__ import annotations

from typing import Any, Callable

from tracebloc.utils.constants import (
    MULTICHANNEL,
    LIFELINES_FRAMEWORK,
    PYTORCH_FRAMEWORK,
    SCIKIT_SURVIVAL_FRAMEWORK,
    SKLEARN_FRAMEWORK,
)

# The non-image frameworks. pytorch is the only framework that trains on images,
# so image augmentations refuse on every framework listed here. Spelled as an
# explicit allow-list (rather than ``!= PYTORCH_FRAMEWORK``) so it reads as a
# concrete set — including to the e2e knob-inventory extractor, which derives
# each setter's ``refused_on_frameworks`` from exactly this kind of membership test.
_NON_IMAGE_FRAMEWORKS = (
    SKLEARN_FRAMEWORK,
    LIFELINES_FRAMEWORK,
    SCIKIT_SURVIVAL_FRAMEWORK,
)


def _image_aug_unsupported(setter: str, framework: str) -> str:
    """Refusal message for an image-only augmentation on a non-image framework.
    pytorch is the only image framework post-TensorFlow, so every other framework
    (sklearn, lifelines, scikit-survival) refuses. Callers pass
    their own name and framework and invoke ``self._on_invalid(<setter>, ...)``
    themselves, so the accumulator keys the error to the public setter, not this
    helper."""
    return (
        f"{setter}:not supported on {framework}; image augmentation applies only "
        "to pytorch image models\n"
    )


class AugmentationConfig:
    """Augmentation-parameter state + validators for :class:`LinkModelDataset`."""

    def __init__(
        self,
        framework: str,
        *,
        get_data_type: Callable[[], str],
        on_valid: Callable[[str], None],
        on_invalid: Callable[[str, str], None],
    ) -> None:
        self._framework = framework
        self._get_data_type = get_data_type
        self._on_valid = on_valid
        self._on_invalid = on_invalid

        self._featurewise_center: bool = False
        self._samplewise_center: bool = False
        self._featurewise_std_normalization: bool = False
        self._samplewise_std_normalization: bool = False
        self._zca_whitening: bool = False
        self._rotation_range: int = 0
        self._width_shift_range: Any = 0.0
        self._height_shift_range: Any = 0.0
        self._brightness_range: Any = "None"
        self._shear_range: float = 0.0
        self._zoom_range: float = 0.0
        self._channel_shift_range: float = 0.0
        self._fill_mode: str = "constant"
        self._cval: float = 0.0
        self._horizontal_flip: bool = False
        self._vertical_flip: bool = False
        self._rescale: Any = "None"
        self._shuffle: bool = True

    def reset(self) -> None:
        """Reset every aug field to its post-``__init__`` default."""
        self._featurewise_center = False
        self._samplewise_center = False
        self._featurewise_std_normalization = False
        self._samplewise_std_normalization = False
        self._zca_whitening = False
        self._rotation_range = 0
        self._width_shift_range = 0.0
        self._height_shift_range = 0.0
        self._brightness_range = "None"
        self._shear_range = 0.0
        self._zoom_range = 0.0
        self._channel_shift_range = 0.0
        self._fill_mode = "constant"
        self._cval = 0.0
        self._horizontal_flip = False
        self._vertical_flip = False
        self._rescale = "None"
        self._shuffle = True

    # --- Validators / setters (names mirror the facade's public methods) ----

    def samplewise_center(self, samplewise_center: bool) -> None:
        # Keras ImageDataGenerator augmentation the pytorch engine does not
        # honour (TensorFlow removed). Refuse through the accumulator: the old
        # path printed "not supported" and then called on_valid, so start() ran
        # and the payload still shipped the default while the plan reported the
        # knob as set.
        self._on_invalid("samplewise_center", 
            f"samplewise_center:not supported on {self._framework}; the engine "
            "does not apply this augmentation; remove the call before start()\n"
        )

    def samplewise_std_normalization(self, samplewise_std_normalization: bool) -> None:
        # See samplewise_center: unsupported Keras augmentation, refused.
        self._on_invalid("samplewise_std_normalization", 
            f"samplewise_std_normalization:not supported on {self._framework}; "
            "the engine does not apply this augmentation; remove the call "
            "before start()\n"
        )

    def rotation_range(self, rotation_range: int) -> None:
        # Image augmentation does not apply to a non-image framework: refuse
        # rather than warn-and-proceed. Same for the geometric / photometric
        # siblings below.
        if self._framework in _NON_IMAGE_FRAMEWORKS:
            self._on_invalid("rotation_range", _image_aug_unsupported("rotation_range", self._framework))
        elif type(rotation_range) == int:
            self._rotation_range = rotation_range
            self._on_valid("rotation_range")
        else:
            self._on_invalid("rotation_range", 
                "rotation_range:Invalid input type given for rotation_range\n"
            )

    def width_shift_range(self, width_shift_range: object) -> None:
        if self._framework in _NON_IMAGE_FRAMEWORKS:
            self._on_invalid("width_shift_range", _image_aug_unsupported("width_shift_range", self._framework))
        elif type(width_shift_range) == float or type(width_shift_range) == int:
            self._width_shift_range = width_shift_range
            self._on_valid("width_shift_range")
        else:
            self._on_invalid("width_shift_range", 
                "width_shift_range:Invalid input type given for width_shift_range\n"
            )

    def height_shift_range(self, height_shift_range: object) -> None:
        if self._framework in _NON_IMAGE_FRAMEWORKS:
            self._on_invalid("height_shift_range", _image_aug_unsupported("height_shift_range", self._framework))
        elif type(height_shift_range) == float or type(height_shift_range) == int:
            self._height_shift_range = height_shift_range
            self._on_valid("height_shift_range")
        else:
            self._on_invalid("height_shift_range", 
                "height_shift_range:Invalid input type given for height_shift_range\n"
            )

    def brightness_range(self, brightness_range: object) -> None:
        if self._framework in _NON_IMAGE_FRAMEWORKS:
            self._on_invalid("brightness_range", _image_aug_unsupported("brightness_range", self._framework))
        elif self._get_data_type() == MULTICHANNEL:
            # The engine's ColorJitter reads 1 or 3 colour channels only.
            self._on_invalid("brightness_range", 
                "brightness_range:You can not set brightness_range if image type "
                "is multichannel\n"
            )
        elif type(brightness_range) == float:
            self._brightness_range = str(brightness_range)
            self._on_valid("brightness_range")
        else:
            self._on_invalid("brightness_range", 
                "brightness_range:provide float value for brightness_range\n"
            )

    def shear_range(self, shear_range: float) -> None:
        if self._framework in _NON_IMAGE_FRAMEWORKS:
            self._on_invalid("shear_range", _image_aug_unsupported("shear_range", self._framework))
        elif type(shear_range) == float:
            self._shear_range = shear_range
            self._on_valid("shear_range")
        else:
            self._on_invalid("shear_range", "shear_range:Invalid input type given for shear_range\n")

    def zoom_range(self, zoom_range: object) -> None:
        if self._framework in _NON_IMAGE_FRAMEWORKS:
            self._on_invalid("zoom_range", _image_aug_unsupported("zoom_range", self._framework))
        elif type(zoom_range) == float:
            self._zoom_range = zoom_range
            self._on_valid("zoom_range")
        else:
            # A [lower, upper] list too: the platform stores one float, and the
            # request would carry a list as repeated form values.
            self._on_invalid("zoom_range",
                "zoom_range:Invalid input type given for zoom_range; "
                "give one float from 0 to 1, such as 0.2\n"
            )

    def drop_colour_settings(self, data_type: str) -> list[str]:
        """Clear the colour augmentations ``data_type`` cannot take, set before
        a switch to it, and return their names: brightness reads 1 or 3
        channels (not multichannel), a channel shift rgb's three."""
        dropped: list[str] = []
        if data_type == MULTICHANNEL and self._brightness_range != "None":
            self._brightness_range = "None"
            dropped.append("brightness_range")
        if data_type != "rgb" and self._channel_shift_range:
            self._channel_shift_range = 0.0
            dropped.append("channel_shift_range")
        return dropped

    def channel_shift_range(self, channel_shift_range: float) -> None:
        if self._framework in _NON_IMAGE_FRAMEWORKS:
            # A channel shift is a pure image augmentation with no meaning for a
            # non-image (tabular / survival) framework. Refuse for every input
            # rather than accepting a float / warning otherwise.
            self._on_invalid("channel_shift_range", _image_aug_unsupported("channel_shift_range", self._framework))
        elif self._get_data_type() != "rgb":  # pytorch past the guard above
            self._on_invalid("channel_shift_range", 
                "channel_shift_range:You can not set channel_shift_range if image type is not rgb\n"
            )
        elif type(channel_shift_range) == float:
            self._channel_shift_range = channel_shift_range
            self._on_valid("channel_shift_range")
        else:
            self._on_invalid("channel_shift_range", 
                "channel_shift_range:Invalid input type given for channel_shift_range\n"
            )

    def fill_mode(self, fill_mode: str) -> None:
        if self._framework == PYTORCH_FRAMEWORK:
            f = ["constant", "edge", "symmetric", "reflect", "wrap"]
        else:
            f = ["mean", "median", "mode"]
        try:
            f.index(fill_mode.lower())
            self._fill_mode = fill_mode.lower()
            if self._fill_mode != f[0]:
                # Reset cval to its default when switching off the first mode.
                # Set the field directly rather than calling self.cval(0.0):
                # cval() resets _fill_mode to "constant" on pytorch, which would
                # silently discard the mode just chosen here. That reset belongs
                # only to a direct user cval() call.
                self._cval = 0.0
            self._on_valid("fill_mode")
        except (AttributeError, ValueError):  # not a str, or not a supported mode
            self._on_invalid("fill_mode", f"fill_mode:Please provide supported fill modes: {f}\n")

    def cval(self, cval: float) -> None:
        # A float cval is a valid value on every framework, so the only thing to
        # reject is a non-float. The old sklearn branch printed "not supported"
        # and called on_valid for a non-float, reporting success without applying
        # anything; a non-float is just a type error, the same as
        # on pytorch. On pytorch a direct cval() also resets fill_mode to
        # "constant" (fill_mode() sets _cval directly to avoid that reset).
        if type(cval) == float:
            self._cval = cval
            self._on_valid("cval")
            if self._framework == PYTORCH_FRAMEWORK:
                self._fill_mode = "constant"
        else:
            self._on_invalid("cval", "cval:Invalid input type given for cval\n")

    def horizontal_flip(self, horizontal_flip: bool) -> None:
        # See samplewise_center: unsupported Keras augmentation, refused.
        self._on_invalid("horizontal_flip", 
            f"horizontal_flip:not supported on {self._framework}; the engine "
            "does not apply this augmentation; remove the call before start()\n"
        )

    def vertical_flip(self, vertical_flip: bool) -> None:
        # See samplewise_center: unsupported Keras augmentation, refused.
        self._on_invalid("vertical_flip", 
            f"vertical_flip:not supported on {self._framework}; the engine does "
            "not apply this augmentation; remove the call before start()\n"
        )

    def rescale(self, rescale: float) -> None:
        if isinstance(rescale, float):
            self._rescale = rescale
            self._on_valid("rescale")
        else:
            self._on_invalid("rescale", "rescale:Invalid input type given for rescale\n")

    def shuffle(self, shuffle: bool) -> None:
        if type(shuffle) == bool:
            self._shuffle = shuffle
            self._on_valid("shuffle")
        else:
            self._on_invalid("shuffle", "shuffle:Invalid input type given for shuffle\n")
