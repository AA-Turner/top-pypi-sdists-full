"""Pure-FASM compiled `gc` module backed by the conservative mark-and-sweep collector."""

from __future__ import annotations

from _pyfasmc_native import gc_collect, gc_disable, gc_enable, gc_isenabled


def collect() -> int:
    return gc_collect()


def enable() -> None:
    gc_enable()


def disable() -> None:
    gc_disable()


def isenabled() -> bool:
    return gc_isenabled()
