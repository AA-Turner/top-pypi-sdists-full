"""Pure-FASM `pygame.transform` facade over software BGRA surfaces."""

from __future__ import annotations

import math

from _pyfasmc_native import pg_surf_free

from ._core import Surface


def rotate(src: Surface, angle: float) -> Surface:
    sw: int = src.width
    sh: int = src.height
    if sw <= 0 or sh <= 0:
        return Surface(1, 1)
    norm: float = angle % 360.0
    if norm == 0.0:
        out0: Surface = Surface(sw, sh)
        out0.blit(src, 0, 0)
        return out0
    if norm == 180.0:
        out180: Surface = Surface(sw, sh)
        y: int = 0
        while y < sh:
            dy: int = sh - 1 - y
            x: int = 0
            while x < sw:
                r, g, b, a = src.get_at_rgba(x, y)
                out180.set_at_rgba(sw - 1 - x, dy, r, g, b, a)
                x += 1
            y += 1
        return out180
    if norm == 90.0:
        out90: Surface = Surface(sh, sw)
        y = 0
        while y < sh:
            x = 0
            while x < sw:
                r, g, b, a = src.get_at_rgba(x, y)
                out90.set_at_rgba(y, sw - 1 - x, r, g, b, a)
                x += 1
            y += 1
        return out90
    if norm == 270.0:
        out270: Surface = Surface(sh, sw)
        y = 0
        while y < sh:
            x = 0
            while x < sw:
                r, g, b, a = src.get_at_rgba(x, y)
                out270.set_at_rgba(sh - 1 - y, x, r, g, b, a)
                x += 1
            y += 1
        return out270
    rad: float = norm * (math.pi / 180.0)
    ca: float = math.cos(rad)
    sa: float = math.sin(rad)
    aca: float = ca if ca >= 0.0 else -ca
    asa: float = sa if sa >= 0.0 else -sa
    dw: int = int(sw * aca + sh * asa + 0.5)
    dh: int = int(sw * asa + sh * aca + 0.5)
    if dw < 1:
        dw = 1
    if dh < 1:
        dh = 1
    out: Surface = Surface(dw, dh)
    cx: float = sw * 0.5
    cy: float = sh * 0.5
    dcx: float = dw * 0.5
    dcy: float = dh * 0.5
    y = 0
    while y < dh:
        oy: float = y - dcy
        x = 0
        while x < dw:
            ox: float = x - dcx
            sx: int = int(ox * ca - oy * sa + cx)
            sy: int = int(ox * sa + oy * ca + cy)
            if 0 <= sx < sw and 0 <= sy < sh:
                r, g, b, a = src.get_at_rgba(sx, sy)
                out.set_at_rgba(x, y, r, g, b, a)
            x += 1
        y += 1
    return out


def scale(src: Surface, size: tuple[int, int]) -> Surface:
    dw, dh = size
    out: Surface = Surface(dw if dw > 0 else 1, dh if dh > 0 else 1)
    sw: int = src.width
    sh: int = src.height
    if sw <= 0 or sh <= 0 or dw <= 0 or dh <= 0:
        return out
    y: int = 0
    while y < dh:
        sy: int = (y * sh) // dh
        x: int = 0
        while x < dw:
            sx: int = (x * sw) // dw
            r, g, b, a = src.get_at_rgba(sx, sy)
            out.set_at_rgba(x, y, r, g, b, a)
            x += 1
        y += 1
    return out


def smoothscale(src: Surface, size: tuple[int, int]) -> Surface:
    dw, dh = size
    out: Surface = Surface(dw if dw > 0 else 1, dh if dh > 0 else 1)
    sw: int = src.width
    sh: int = src.height
    if sw <= 0 or sh <= 0 or dw <= 0 or dh <= 0:
        return out
    if dw == sw and dh == sh:
        out.blit(src, 0, 0)
        return out
    y: int = 0
    while y < dh:
        fy: float = (y + 0.5) * sh / dh - 0.5
        if fy < 0.0:
            fy = 0.0
        y0: int = int(fy)
        if y0 >= sh - 1:
            y0 = sh - 1
        y1: int = y0 + 1 if y0 + 1 < sh else y0
        wy: float = fy - y0
        if wy < 0.0:
            wy = 0.0
        elif wy > 1.0:
            wy = 1.0
        iwy: float = 1.0 - wy
        x: int = 0
        while x < dw:
            fx: float = (x + 0.5) * sw / dw - 0.5
            if fx < 0.0:
                fx = 0.0
            x0: int = int(fx)
            if x0 >= sw - 1:
                x0 = sw - 1
            x1: int = x0 + 1 if x0 + 1 < sw else x0
            wx: float = fx - x0
            if wx < 0.0:
                wx = 0.0
            elif wx > 1.0:
                wx = 1.0
            iwx: float = 1.0 - wx
            r00, g00, b00, a00 = src.get_at_rgba(x0, y0)
            r10, g10, b10, a10 = src.get_at_rgba(x1, y0)
            r01, g01, b01, a01 = src.get_at_rgba(x0, y1)
            r11, g11, b11, a11 = src.get_at_rgba(x1, y1)
            w00: float = iwx * iwy
            w10: float = wx * iwy
            w01: float = iwx * wy
            w11: float = wx * wy
            r: int = int(r00 * w00 + r10 * w10 + r01 * w01 + r11 * w11)
            g: int = int(g00 * w00 + g10 * w10 + g01 * w01 + g11 * w11)
            b: int = int(b00 * w00 + b10 * w10 + b01 * w01 + b11 * w11)
            a: int = int(a00 * w00 + a10 * w10 + a01 * w01 + a11 * w11)
            out.set_at_rgba(x, y, r, g, b, a)
            x += 1
        y += 1
    return out


def rotozoom(src: Surface, angle: float, scale_factor: float) -> Surface:
    rot: Surface = rotate(src, angle)
    if scale_factor == 1.0:
        return rot
    if scale_factor <= 0.0:
        pg_surf_free(rot.handle)
        return Surface(1, 1)
    nw: int = int(rot.width * scale_factor + 0.5)
    nh: int = int(rot.height * scale_factor + 0.5)
    out: Surface = scale(rot, (nw if nw > 0 else 1, nh if nh > 0 else 1))
    pg_surf_free(rot.handle)
    return out


def flip(src: Surface, flip_x: bool, flip_y: bool) -> Surface:
    sw: int = src.width
    sh: int = src.height
    out: Surface = Surface(sw if sw > 0 else 1, sh if sh > 0 else 1)
    if sw <= 0 or sh <= 0:
        return out
    y: int = 0
    while y < sh:
        dy: int = (sh - 1 - y) if flip_y else y
        x: int = 0
        while x < sw:
            dx: int = (sw - 1 - x) if flip_x else x
            r, g, b, a = src.get_at_rgba(x, y)
            out.set_at_rgba(dx, dy, r, g, b, a)
            x += 1
        y += 1
    return out
