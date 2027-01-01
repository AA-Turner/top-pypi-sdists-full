"""Pure-FASM compiled `platform` stdlib module."""

from __future__ import annotations

from _pyfasmc_native import os_name


def system() -> str:
    n: str = os_name()
    if n == "nt":
        return "Windows"
    return "Linux"


def machine() -> str:
    return "AMD64" if os_name() == "nt" else "x86_64"


def release() -> str:
    return "10" if os_name() == "nt" else "6"


def version() -> str:
    return "10.0" if os_name() == "nt" else "6.0"


def python_version() -> str:
    return "3.11.0"


def platform() -> str:
    return system() + "-" + release() + "-" + machine()
