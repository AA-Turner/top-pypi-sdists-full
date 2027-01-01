"""Pure-FASM compiled `PIL.ImageDraw` subset with RGBA vector rasterization."""

from __future__ import annotations

import math

from .Image import Image
from .ImageFont import ImageFont


def _draw_dot(
    img: Image, cx: int, cy: int, radius: int, r: int, g: int, b: int, a: int
) -> None:
    if radius <= 0:
        img.blend_pixel(cx, cy, r, g, b, a)
        return
    r2: int = radius * radius
    dy: int = -radius
    while dy <= radius:
        dx: int = -radius
        while dx <= radius:
            if dx * dx + dy * dy <= r2:
                img.blend_pixel(cx + dx, cy + dy, r, g, b, a)
            dx += 1
        dy += 1


class ImageDraw:
    """Pure-Python/FASM vector drawing context targeting a `PIL.Image.Image`."""

    image: Image

    def __init__(self, image: Image) -> None:
        self.image = image

    def rectangle(
        self,
        xy: list[float],
        fill: tuple[int, int, int, int] | None = None,
        outline: tuple[int, int, int, int] | None = None,
        width: int = 1,
    ) -> None:
        if len(xy) < 4:
            return
        x0: int = int(xy[0])
        y0: int = int(xy[1])
        x1: int = int(xy[2])
        y1: int = int(xy[3])
        if x1 < x0:
            t: int = x0
            x0 = x1
            x1 = t
        if y1 < y0:
            t = y0
            y0 = y1
            y1 = t
        if fill is not None:
            yy: int = y0
            while yy <= y1:
                xx: int = x0
                while xx <= x1:
                    self.image.blend_pixel(xx, yy, fill[0], fill[1], fill[2], fill[3])
                    xx += 1
                yy += 1
        if outline is not None and width > 0:
            self.line([float(x0), float(y0), float(x1), float(y0)], fill=outline, width=width)
            self.line([float(x1), float(y0), float(x1), float(y1)], fill=outline, width=width)
            self.line([float(x1), float(y1), float(x0), float(y1)], fill=outline, width=width)
            self.line([float(x0), float(y1), float(x0), float(y0)], fill=outline, width=width)

    def rounded_rectangle(
        self,
        xy: list[float],
        radius: float = 0.0,
        fill: tuple[int, int, int, int] | None = None,
        outline: tuple[int, int, int, int] | None = None,
        width: int = 1,
    ) -> None:
        _rad: float = radius
        self.rectangle(xy, fill=fill, outline=outline, width=width)

    def line(
        self,
        xy: list[float],
        fill: tuple[int, int, int, int] | None = None,
        width: int = 1,
    ) -> None:
        if fill is None or len(xy) < 4:
            return
        x0: float = xy[0]
        y0: float = xy[1]
        x1: float = xy[2]
        y1: float = xy[3]
        dx: float = x1 - x0
        dy: float = y1 - y0
        dist: float = math.sqrt(dx * dx + dy * dy)
        steps: int = int(dist) + 1
        rad: int = width // 2 if width > 1 else 0
        i: int = 0
        while i <= steps:
            t: float = float(i) / float(steps) if steps > 0 else 0.0
            px: int = int(x0 + dx * t)
            py: int = int(y0 + dy * t)
            _draw_dot(self.image, px, py, rad, fill[0], fill[1], fill[2], fill[3])
            i += 1

    def ellipse(
        self,
        xy: list[float],
        fill: tuple[int, int, int, int] | None = None,
        outline: tuple[int, int, int, int] | None = None,
        width: int = 1,
    ) -> None:
        if len(xy) < 4:
            return
        cx: float = 0.5 * (xy[0] + xy[2])
        cy: float = 0.5 * (xy[1] + xy[3])
        rx: float = math.fabs(0.5 * (xy[2] - xy[0]))
        ry: float = math.fabs(0.5 * (xy[3] - xy[1]))
        if rx <= 0.0 or ry <= 0.0:
            return
        if fill is not None:
            yy: int = int(cy - ry)
            y_end: int = int(cy + ry)
            while yy <= y_end:
                xx: int = int(cx - rx)
                x_end: int = int(cx + rx)
                while xx <= x_end:
                    nx: float = (float(xx) - cx) / rx
                    ny: float = (float(yy) - cy) / ry
                    if nx * nx + ny * ny <= 1.0:
                        self.image.blend_pixel(xx, yy, fill[0], fill[1], fill[2], fill[3])
                    xx += 1
                yy += 1
        if outline is not None and width > 0:
            self.arc(xy, 0.0, 360.0, fill=outline, width=width)

    def arc(
        self,
        xy: list[float],
        start: float,
        end: float,
        fill: tuple[int, int, int, int] | None = None,
        width: int = 1,
    ) -> None:
        if fill is None or len(xy) < 4:
            return
        cx: float = 0.5 * (xy[0] + xy[2])
        cy: float = 0.5 * (xy[1] + xy[3])
        rx: float = math.fabs(0.5 * (xy[2] - xy[0]))
        ry: float = math.fabs(0.5 * (xy[3] - xy[1]))
        span: float = end - start
        if span <= 0.0:
            span += 360.0
        steps: int = int(span) + 1
        rad: int = width // 2 if width > 1 else 0
        i: int = 0
        while i <= steps:
            deg: float = start + (span * float(i)) / float(steps)
            ang: float = math.radians(deg)
            px: int = int(cx + rx * math.cos(ang))
            py: int = int(cy + ry * math.sin(ang))
            _draw_dot(self.image, px, py, rad, fill[0], fill[1], fill[2], fill[3])
            i += 1

    def pieslice(
        self,
        xy: list[float],
        start: float,
        end: float,
        fill: tuple[int, int, int, int] | None = None,
        outline: tuple[int, int, int, int] | None = None,
        width: int = 1,
    ) -> None:
        if len(xy) < 4:
            return
        cx: float = 0.5 * (xy[0] + xy[2])
        cy: float = 0.5 * (xy[1] + xy[3])
        rx: float = math.fabs(0.5 * (xy[2] - xy[0]))
        ry: float = math.fabs(0.5 * (xy[3] - xy[1]))
        if fill is not None:
            span: float = end - start
            if span <= 0.0:
                span += 360.0
            steps: int = int(span) + 1
            i: int = 0
            while i <= steps:
                deg: float = start + (span * float(i)) / float(steps)
                ang: float = math.radians(deg)
                px: float = cx + rx * math.cos(ang)
                py: float = cy + ry * math.sin(ang)
                self.line([cx, cy, px, py], fill=fill, width=2)
                i += 1
        if outline is not None:
            self.arc(xy, start, end, fill=outline, width=width)

    def polygon(
        self,
        xy: list[tuple[float, float]],
        fill: tuple[int, int, int, int] | None = None,
        outline: tuple[int, int, int, int] | None = None,
        width: int = 1,
    ) -> None:
        n: int = len(xy)
        if n < 3:
            return
        if fill is not None:
            min_y: int = int(xy[0][1])
            max_y: int = min_y
            i: int = 1
            while i < n:
                vy: int = int(xy[i][1])
                if vy < min_y:
                    min_y = vy
                if vy > max_y:
                    max_y = vy
                i += 1
            yy: int = min_y
            while yy <= max_y:
                xs: list[float] = []
                i = 0
                while i < n:
                    j: int = (i + 1) % n
                    y1: float = xy[i][1]
                    y2: float = xy[j][1]
                    fy: float = float(yy) + 0.5
                    if (y1 <= fy < y2) or (y2 <= fy < y1):
                        t: float = (fy - y1) / (y2 - y1)
                        xs.append(xy[i][0] + t * (xy[j][0] - xy[i][0]))
                    i += 1
                xs.sort()
                k: int = 0
                while k + 1 < len(xs):
                    x_start: int = int(xs[k])
                    x_end: int = int(xs[k + 1])
                    xx: int = x_start
                    while xx <= x_end:
                        self.image.blend_pixel(xx, yy, fill[0], fill[1], fill[2], fill[3])
                        xx += 1
                    k += 2
                yy += 1
        if outline is not None and width > 0:
            i = 0
            while i < n:
                j = (i + 1) % n
                self.line([xy[i][0], xy[i][1], xy[j][0], xy[j][1]], fill=outline, width=width)
                i += 1

    def textbbox(
        self,
        xy: tuple[int, int],
        text: str,
        font: ImageFont | None = None,
    ) -> tuple[int, int, int, int]:
        x0: int = xy[0]
        y0: int = xy[1]
        if font is not None:
            fb: tuple[int, int, int, int] = font.getbbox(text)
            return (x0 + fb[0], y0 + fb[1], x0 + fb[2], y0 + fb[3])
        return (x0, y0, x0 + len(text) * 7, y0 + 12)

    def text(
        self,
        xy: tuple[int, int],
        text: str,
        fill: tuple[int, int, int, int] | None = None,
        font: ImageFont | None = None,
    ) -> None:
        if len(text) == 0:
            return
        cr: int = 0
        cg: int = 0
        cb: int = 0
        ca: int = 255
        if fill is not None:
            cr = fill[0]
            cg = fill[1]
            cb = fill[2]
            ca = fill[3]
        sz: int = font.size if font is not None else 12
        if sz < 8:
            sz = 8
        self.image.text_ops.append((xy[0], xy[1], text, cr, cg, cb, ca, sz))


def Draw(image: Image) -> ImageDraw:
    return ImageDraw(image)
