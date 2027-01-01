"""Pure-FASM `pygame.gfxdraw` primitives over `Surface`."""

from __future__ import annotations

from ._core import Surface
from .draw import ellipse_rgba_tuple, polygon, polygon_rgba


def pixel(surf: Surface, x: int, y: int, color: tuple[int, int, int]) -> None:
    surf.set_at(x, y, color[0], color[1], color[2])


def line(
    surf: Surface, x1: int, y1: int, x2: int, y2: int, color: tuple[int, int, int]
) -> None:
    surf.line(x1, y1, x2, y2, color[0], color[1], color[2])


def aaline(
    surf: Surface, x1: int, y1: int, x2: int, y2: int, color: tuple[int, int, int]
) -> None:
    surf.line(x1, y1, x2, y2, color[0], color[1], color[2])


def filled_circle(
    surf: Surface, x: int, y: int, r: int, color: tuple[int, int, int]
) -> None:
    surf.circle(x, y, r, color[0], color[1], color[2])


def filled_circle_rgba(
    surf: Surface, x: int, y: int, r: int, color: tuple[int, int, int, int]
) -> None:
    surf.circle_ex(x, y, r, color[0], color[1], color[2], color[3], 0)


def aacircle(surf: Surface, x: int, y: int, r: int, color: tuple[int, int, int]) -> None:
    surf.circle_ex(x, y, r, color[0], color[1], color[2], 255, 1)


def aacircle_rgba(
    surf: Surface, x: int, y: int, r: int, color: tuple[int, int, int, int]
) -> None:
    surf.circle_ex(x, y, r, color[0], color[1], color[2], color[3], 1)


def filled_ellipse(
    surf: Surface, x: int, y: int, rx: int, ry: int, color: tuple[int, int, int]
) -> None:
    ellipse_rgba_tuple(
        surf, (color[0], color[1], color[2], 255), (x - rx, y - ry, rx * 2, ry * 2), 0
    )


def aaellipse(
    surf: Surface, x: int, y: int, rx: int, ry: int, color: tuple[int, int, int]
) -> None:
    ellipse_rgba_tuple(
        surf, (color[0], color[1], color[2], 255), (x - rx, y - ry, rx * 2, ry * 2), 1
    )


def aapolygon(
    surf: Surface, points: list[tuple[int, int]], color: tuple[int, int, int]
) -> None:
    if len(points) >= 3:
        polygon(surf, color, points, 1)


def aapolygon_rgba(
    surf: Surface, points: list[tuple[int, int]], color: tuple[int, int, int, int]
) -> None:
    if len(points) >= 3:
        polygon_rgba(surf, color, points, 1)


def filled_polygon(
    surf: Surface, points: list[tuple[int, int]], color: tuple[int, int, int]
) -> None:
    if len(points) >= 3:
        polygon(surf, color, points, 0)


def filled_polygon_rgba(
    surf: Surface, points: list[tuple[int, int]], color: tuple[int, int, int, int]
) -> None:
    if len(points) >= 3:
        polygon_rgba(surf, color, points, 0)
