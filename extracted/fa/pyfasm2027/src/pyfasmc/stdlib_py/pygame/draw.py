"""Pure-FASM `pygame.draw` facade over software BGRA surfaces."""

from __future__ import annotations

import math

from ._core import Rect, Surface


def rect(
    surf: Surface,
    color: tuple[int, int, int],
    r: Rect,
    width: int = 0,
    border_radius: int = 0,
) -> None:
    surf.rect_ex(r.x, r.y, r.w, r.h, color[0], color[1], color[2], 255, width, border_radius)


def rect_rgba(
    surf: Surface,
    color: tuple[int, int, int, int],
    r: Rect,
    width: int = 0,
    border_radius: int = 0,
) -> None:
    surf.rect_ex(r.x, r.y, r.w, r.h, color[0], color[1], color[2], color[3], width, border_radius)


def rect_tuple(
    surf: Surface,
    color: tuple[int, int, int],
    r: tuple[int, int, int, int],
    width: int = 0,
    border_radius: int = 0,
) -> None:
    surf.rect_ex(r[0], r[1], r[2], r[3], color[0], color[1], color[2], 255, width, border_radius)


def rect_rgba_tuple(
    surf: Surface,
    color: tuple[int, int, int, int],
    r: tuple[int, int, int, int],
    width: int = 0,
    border_radius: int = 0,
) -> None:
    surf.rect_ex(
        r[0], r[1], r[2], r[3], color[0], color[1], color[2], color[3], width, border_radius
    )


def circle(
    surf: Surface,
    color: tuple[int, int, int],
    center: tuple[int, int],
    radius: int,
    width: int = 0,
) -> None:
    surf.circle_ex(center[0], center[1], radius, color[0], color[1], color[2], 255, width)


def circle_rgba(
    surf: Surface,
    color: tuple[int, int, int, int],
    center: tuple[int, int],
    radius: int,
    width: int = 0,
) -> None:
    surf.circle_ex(center[0], center[1], radius, color[0], color[1], color[2], color[3], width)


def line(
    surf: Surface,
    color: tuple[int, int, int],
    start_pos: tuple[int, int],
    end_pos: tuple[int, int],
    width: int = 1,
) -> None:
    x0, y0 = start_pos
    x1, y1 = end_pos
    dx: int = x1 - x0
    dy: int = y1 - y0
    adx: int = dx if dx >= 0 else -dx
    ady: int = dy if dy >= 0 else -dy
    surf.line(x0, y0, x1, y1, color[0], color[1], color[2])
    i: int = 1
    while i < width:
        off: int = (i + 1) // 2 if i % 2 == 1 else -(i // 2)
        if adx >= ady:
            surf.line(x0, y0 + off, x1, y1 + off, color[0], color[1], color[2])
        else:
            surf.line(x0 + off, y0, x1 + off, y1, color[0], color[1], color[2])
        i += 1


def _line_rgba_bresenham(
    surf: Surface,
    x0: int,
    y0: int,
    x1: int,
    y1: int,
    r: int,
    g: int,
    b: int,
    a: int,
    width: int,
) -> None:
    dx: int = x1 - x0
    dy: int = y1 - y0
    adx: int = dx if dx >= 0 else -dx
    ady: int = dy if dy >= 0 else -dy
    sx: int = 1 if x0 < x1 else -1
    sy: int = 1 if y0 < y1 else -1
    err: int = adx - ady
    sz: int = width if width >= 1 else 1
    half: int = sz // 2
    cx: int = x0
    cy: int = y0
    while True:
        surf.rect_ex(cx - half, cy - half, sz, sz, r, g, b, a, 0, 0)
        if cx == x1 and cy == y1:
            break
        e2: int = err * 2
        if e2 > -ady:
            err -= ady
            cx += sx
        if e2 < adx:
            err += adx
            cy += sy


def line_rgba(
    surf: Surface,
    color: tuple[int, int, int, int],
    start_pos: tuple[int, int],
    end_pos: tuple[int, int],
    width: int = 1,
) -> None:
    x0, y0 = start_pos
    x1, y1 = end_pos
    r, g, b, a = color
    if a == 255:
        line(surf, (r, g, b), start_pos, end_pos, width)
    elif a <= 0:
        return
    elif x0 == x1:
        top: int = y0 if y0 <= y1 else y1
        ln: int = (y1 - y0 if y1 >= y0 else y0 - y1) + 1
        sz_w: int = width if width >= 1 else 1
        surf.rect_ex(x0 - sz_w // 2, top, sz_w, ln, r, g, b, a, 0, 0)
    elif y0 == y1:
        left: int = x0 if x0 <= x1 else x1
        ln2: int = (x1 - x0 if x1 >= x0 else x0 - x1) + 1
        sz_h: int = width if width >= 1 else 1
        surf.rect_ex(left, y0 - sz_h // 2, ln2, sz_h, r, g, b, a, 0, 0)
    else:
        _line_rgba_bresenham(surf, x0, y0, x1, y1, r, g, b, a, width)


def lines(
    surf: Surface,
    color: tuple[int, int, int],
    closed: bool,
    points: list[tuple[int, int]],
    width: int = 1,
) -> None:
    n: int = len(points)
    if n < 2:
        return
    if width <= 1:
        surf.lines(points, color[0], color[1], color[2])
        if closed:
            p0: tuple[int, int] = points[0]
            pl: tuple[int, int] = points[n - 1]
            surf.line(pl[0], pl[1], p0[0], p0[1], color[0], color[1], color[2])
        return
    i: int = 0
    while i + 1 < n:
        line(surf, color, points[i], points[i + 1], width)
        i += 1
    if closed:
        line(surf, color, points[n - 1], points[0], width)


def _sort_ints(vals: list[int]) -> None:
    n: int = len(vals)
    i: int = 1
    while i < n:
        key: int = vals[i]
        j: int = i - 1
        while j >= 0 and vals[j] > key:
            vals[j + 1] = vals[j]
            j -= 1
        vals[j + 1] = key
        i += 1


def polygon_rgba(
    surf: Surface,
    color: tuple[int, int, int, int],
    points: list[tuple[int, int]],
    width: int = 0,
) -> None:
    n: int = len(points)
    if n < 3:
        return
    r, g, b, a = color
    if width > 0:
        ei: int = 0
        while ei < n:
            ej: int = (ei + 1) % n
            line_rgba(surf, color, points[ei], points[ej], width)
            ei += 1
        return
    min_y: int = points[0][1]
    max_y: int = points[0][1]
    i: int = 1
    while i < n:
        py: int = points[i][1]
        if py < min_y:
            min_y = py
        if py > max_y:
            max_y = py
        i += 1
    if min_y < 0:
        min_y = 0
    if max_y >= surf.height:
        max_y = surf.height - 1
    y: int = min_y
    while y <= max_y:
        xs: list[int] = []
        i = 0
        while i < n:
            j: int = (i + 1) % n
            x0, y0 = points[i]
            x1, y1 = points[j]
            if (y0 <= y and y1 > y) or (y1 <= y and y0 > y):
                ix: int = x0 + ((y - y0) * (x1 - x0)) // (y1 - y0)
                xs.append(ix)
            i += 1
        _sort_ints(xs)
        k: int = 0
        nx: int = len(xs)
        while k + 1 < nx:
            xa: int = xs[k]
            xb: int = xs[k + 1]
            if xb >= xa:
                surf.rect_ex(xa, y, xb - xa + 1, 1, r, g, b, a, 0, 0)
            k += 2
        y += 1


def polygon(
    surf: Surface,
    color: tuple[int, int, int],
    points: list[tuple[int, int]],
    width: int = 0,
) -> None:
    polygon_rgba(surf, (color[0], color[1], color[2], 255), points, width)


def ellipse_rgba_tuple(
    surf: Surface,
    color: tuple[int, int, int, int],
    rect_t: tuple[int, int, int, int],
    width: int = 0,
) -> None:
    rx0, ry0, rw, rh = rect_t
    if rw <= 0 or rh <= 0:
        return
    r, g, b, a = color
    cx: float = rx0 + rw * 0.5
    cy: float = ry0 + rh * 0.5
    ax: float = rw * 0.5
    ay: float = rh * 0.5
    y0: int = ry0 if ry0 >= 0 else 0
    y1: int = ry0 + rh - 1
    if y1 >= surf.height:
        y1 = surf.height - 1
    y: int = y0
    while y <= y1:
        dy: float = (y + 0.5 - cy) / ay
        d2: float = 1.0 - dy * dy
        if d2 >= 0.0:
            span: float = ax * math.sqrt(d2)
            xa: int = int(cx - span)
            xb: int = int(cx + span)
            if width <= 0:
                if xb >= xa:
                    surf.rect_ex(xa, y, xb - xa + 1, 1, r, g, b, a, 0, 0)
            else:
                ia: float = ax - width
                ib: float = ay - width
                if ia > 0.0 and ib > 0.0:
                    idy: float = (y + 0.5 - cy) / ib
                    id2: float = 1.0 - idy * idy
                    if id2 > 0.0:
                        ispan: float = ia * math.sqrt(id2)
                        ixa: int = int(cx - ispan)
                        ixb: int = int(cx + ispan)
                        if ixa >= xa:
                            surf.rect_ex(xa, y, ixa - xa + 1, 1, r, g, b, a, 0, 0)
                        if xb >= ixb:
                            surf.rect_ex(ixb, y, xb - ixb + 1, 1, r, g, b, a, 0, 0)
                    elif xb >= xa:
                        surf.rect_ex(xa, y, xb - xa + 1, 1, r, g, b, a, 0, 0)
                elif xb >= xa:
                    surf.rect_ex(xa, y, xb - xa + 1, 1, r, g, b, a, 0, 0)
        y += 1


def ellipse_tuple(
    surf: Surface,
    color: tuple[int, int, int],
    rect_t: tuple[int, int, int, int],
    width: int = 0,
) -> None:
    ellipse_rgba_tuple(surf, (color[0], color[1], color[2], 255), rect_t, width)


def ellipse(
    surf: Surface,
    color: tuple[int, int, int],
    rect_r: Rect,
    width: int = 0,
) -> None:
    ellipse_rgba_tuple(
        surf, (color[0], color[1], color[2], 255), (rect_r.x, rect_r.y, rect_r.w, rect_r.h), width
    )


def ellipse_rgba(
    surf: Surface,
    color: tuple[int, int, int, int],
    rect_r: Rect,
    width: int = 0,
) -> None:
    ellipse_rgba_tuple(surf, color, (rect_r.x, rect_r.y, rect_r.w, rect_r.h), width)


def arc_rgba_tuple(
    surf: Surface,
    color: tuple[int, int, int, int],
    rect_t: tuple[int, int, int, int],
    start_angle: float,
    stop_angle: float,
    width: int = 1,
) -> None:
    rx0, ry0, rw, rh = rect_t
    if rw <= 0 or rh <= 0:
        return
    cx: float = rx0 + rw * 0.5
    cy: float = ry0 + rh * 0.5
    ax: float = rw * 0.5
    ay: float = rh * 0.5
    a0: float = start_angle
    a1: float = stop_angle
    if a1 < a0:
        a1 = a1 + math.tau
    span_a: float = a1 - a0
    max_r: float = ax if ax >= ay else ay
    steps: int = int(max_r * span_a * 0.5) + 8
    if steps < 16:
        steps = 16
    elif steps > 128:
        steps = 128
    prev_x: int = int(cx + ax * math.cos(a0))
    prev_y: int = int(cy - ay * math.sin(a0))
    i: int = 1
    while i <= steps:
        ang: float = a0 + span_a * i / steps
        nx: int = int(cx + ax * math.cos(ang))
        ny: int = int(cy - ay * math.sin(ang))
        line_rgba(surf, color, (prev_x, prev_y), (nx, ny), width)
        prev_x = nx
        prev_y = ny
        i += 1


def arc_tuple(
    surf: Surface,
    color: tuple[int, int, int],
    rect_t: tuple[int, int, int, int],
    start_angle: float,
    stop_angle: float,
    width: int = 1,
) -> None:
    arc_rgba_tuple(
        surf, (color[0], color[1], color[2], 255), rect_t, start_angle, stop_angle, width
    )


def arc_rgba(
    surf: Surface,
    color: tuple[int, int, int, int],
    rect_r: Rect,
    start_angle: float,
    stop_angle: float,
    width: int = 1,
) -> None:
    arc_rgba_tuple(
        surf, color, (rect_r.x, rect_r.y, rect_r.w, rect_r.h), start_angle, stop_angle, width
    )


def arc(
    surf: Surface,
    color: tuple[int, int, int],
    rect_r: Rect,
    start_angle: float,
    stop_angle: float,
    width: int = 1,
) -> None:
    arc_tuple(surf, color, (rect_r.x, rect_r.y, rect_r.w, rect_r.h), start_angle, stop_angle, width)
