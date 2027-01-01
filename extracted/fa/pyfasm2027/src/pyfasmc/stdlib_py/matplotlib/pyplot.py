"""Pure-FASM `matplotlib.pyplot` entry points backed by `matplotlib.figure`."""

from __future__ import annotations

from .figure import Axes, Figure


def subplots(
    figsize: tuple[float, float] = (6.4, 4.8),
    dpi: int = 100,
) -> tuple[Figure, Axes]:
    fig = Figure(figsize=figsize, dpi=dpi)
    ax = fig.add_subplot(111)
    return fig, ax


def close(fig: Figure | None = None) -> None:
    if fig is not None:
        fig.clear()
