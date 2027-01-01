"""Shared validation for sender setup and encoding."""

RGB_ORDERS = ("RGB", "RBG", "GRB", "GBR", "BRG", "BGR")
WHITE_MODES = ("None", "Zero", "Brighter", "Accurate")


def _color(rgb_order: str, white_mode: str) -> None:
    if rgb_order not in RGB_ORDERS:
        raise ValueError("invalid RGB order")
    if white_mode not in WHITE_MODES:
        raise ValueError("invalid white mode")


def _placement(pixels_per_device: int, pre_amble: bytes, post_amble: bytes) -> None:
    if type(pixels_per_device) is not int or pixels_per_device < 0:
        raise ValueError("pixels_per_device must be a nonnegative integer")
    if not isinstance(pre_amble, bytes) or not isinstance(post_amble, bytes):
        raise TypeError("ambles must be bytes")


def _placed_channels(
    pixel_count: int,
    pixels_per_device: int,
    pre_amble: bytes,
    post_amble: bytes,
    white_mode: str,
) -> int:
    """All channels of a light. An incomplete last group of LEDs is left out."""
    group = pixels_per_device if 0 < pixels_per_device <= pixel_count else pixel_count
    leds = group * (3 if white_mode == "None" else 4)
    return (pixel_count // group) * (len(pre_amble) + leds + len(post_amble))


def _integer(value: int, name: str, low: int, high: int) -> None:
    if type(value) is not int:
        raise TypeError(f"{name} must be an integer")
    if not low <= value <= high:
        raise ValueError(f"{name} must be between {low} and {high}")
