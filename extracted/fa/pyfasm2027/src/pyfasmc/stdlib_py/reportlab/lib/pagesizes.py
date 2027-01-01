"""Pure-FASM `reportlab.lib.pagesizes` subset (dimensions in PDF points)."""

from __future__ import annotations

A4: tuple[float, float] = (595.27559, 841.88976)
letter: tuple[float, float] = (612.0, 792.0)


def landscape(pagesize: tuple[float, float]) -> tuple[float, float]:
    return (pagesize[1], pagesize[0]) if pagesize[1] > pagesize[0] else pagesize


def portrait(pagesize: tuple[float, float]) -> tuple[float, float]:
    return (pagesize[1], pagesize[0]) if pagesize[0] > pagesize[1] else pagesize
