"""Win32 Fluent Dark UI example compiled via pyfasmc + FASM Modern SDK ui_fluent.inc."""

from __future__ import annotations

from pyfasmc_sdk import (
    COLOR_DEEP_DARK_BG,
    COLOR_SO_ORANGE,
    DWMWA_USE_IMMERSIVE_DARK_MODE,
    enable_dark_mode,
    message_box,
)


def describe_theme() -> str:
    return (
        f"bg=0x{COLOR_DEEP_DARK_BG} "
        f"accent=0x{COLOR_SO_ORANGE} "
        f"dwm={DWMWA_USE_IMMERSIVE_DARK_MODE}"
    )


def main() -> None:
    enable_dark_mode(0)
    message_box("pyfasmc Fluent UI", f"Pure FASM Win64 SDK\n{describe_theme()}")


if __name__ == "__main__":
    main()
