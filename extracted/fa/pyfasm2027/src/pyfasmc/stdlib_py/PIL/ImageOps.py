"""Pure-FASM compiled `PIL.ImageOps` pixel operations."""

from __future__ import annotations

from .Image import Image, pack_rgba


def grayscale(image: Image) -> Image:
    out = Image(image.mode, image.width, image.height, 0)
    n: int = len(image.pixels)
    i: int = 0
    while i < n:
        px: int = image.pixels[i]
        a: int = (px >> 24) & 255
        r: int = (px >> 16) & 255
        g: int = (px >> 8) & 255
        b: int = px & 255
        lum: int = (299 * r + 587 * g + 114 * b) // 1000
        out.pixels[i] = pack_rgba(lum, lum, lum, a)
        i += 1
    return out


def invert(image: Image) -> Image:
    out = Image(image.mode, image.width, image.height, 0)
    n: int = len(image.pixels)
    i: int = 0
    while i < n:
        px: int = image.pixels[i]
        a: int = (px >> 24) & 255
        r: int = 255 - ((px >> 16) & 255)
        g: int = 255 - ((px >> 8) & 255)
        b: int = 255 - (px & 255)
        out.pixels[i] = pack_rgba(r, g, b, a)
        i += 1
    return out


def flip(image: Image) -> Image:
    w: int = image.width
    h: int = image.height
    out = Image(image.mode, w, h, 0)
    y: int = 0
    while y < h:
        sy: int = h - 1 - y
        x: int = 0
        while x < w:
            out.pixels[y * w + x] = image.pixels[sy * w + x]
            x += 1
        y += 1
    return out


def mirror(image: Image) -> Image:
    w: int = image.width
    h: int = image.height
    out = Image(image.mode, w, h, 0)
    y: int = 0
    while y < h:
        x: int = 0
        while x < w:
            out.pixels[y * w + x] = image.pixels[y * w + (w - 1 - x)]
            x += 1
        y += 1
    return out


def _hex_channel(color: str, start: int) -> int:
    digits: str = "0123456789abcdef"
    hi: int = digits.find(color[start].lower())
    lo: int = digits.find(color[start + 1].lower())
    if hi < 0 or lo < 0:
        return 0
    return hi * 16 + lo


def _parse_hex_rgb(color: str) -> tuple[int, int, int]:
    s: str = color[1:] if len(color) > 0 and color[0] == "#" else color
    if len(s) == 3:
        s = s[0] + s[0] + s[1] + s[1] + s[2] + s[2]
    if len(s) < 6:
        return 0, 0, 0
    return _hex_channel(s, 0), _hex_channel(s, 2), _hex_channel(s, 4)


def colorize(image: Image, black: str, white: str) -> Image:
    """Linearly map grayscale luminance between `#RRGGBB` `black` and `white` colors."""
    br, bg, bb = _parse_hex_rgb(black)
    wr, wg, wb = _parse_hex_rgb(white)
    out = Image("RGB", image.width, image.height, 0)
    n: int = len(image.pixels)
    i: int = 0
    while i < n:
        px: int = image.pixels[i]
        a: int = (px >> 24) & 255
        r: int = (px >> 16) & 255
        g: int = (px >> 8) & 255
        b: int = px & 255
        lum: int = (299 * r + 587 * g + 114 * b) // 1000
        or_: int = br + ((wr - br) * lum) // 255
        og: int = bg + ((wg - bg) * lum) // 255
        ob: int = bb + ((wb - bb) * lum) // 255
        out.pixels[i] = pack_rgba(or_, og, ob, a)
        i += 1
    return out


def autocontrast(image: Image, cutoff: int = 0) -> Image:
    """Stretch per-channel RGB ranges to `[0, 255]`, preserving alpha."""
    _c: int = cutoff
    n: int = len(image.pixels)
    out = Image(image.mode, image.width, image.height, 0)
    if n == 0:
        return out
    min_r: int = 255
    max_r: int = 0
    min_g: int = 255
    max_g: int = 0
    min_b: int = 255
    max_b: int = 0
    i: int = 0
    while i < n:
        px: int = image.pixels[i]
        r: int = (px >> 16) & 255
        g: int = (px >> 8) & 255
        b: int = px & 255
        if r < min_r:
            min_r = r
        if r > max_r:
            max_r = r
        if g < min_g:
            min_g = g
        if g > max_g:
            max_g = g
        if b < min_b:
            min_b = b
        if b > max_b:
            max_b = b
        i += 1
    span_r: int = max_r - min_r
    span_g: int = max_g - min_g
    span_b: int = max_b - min_b
    i = 0
    while i < n:
        px = image.pixels[i]
        a: int = (px >> 24) & 255
        r = (px >> 16) & 255
        g = (px >> 8) & 255
        b = px & 255
        nr: int = ((r - min_r) * 255) // span_r if span_r > 0 else r
        ng: int = ((g - min_g) * 255) // span_g if span_g > 0 else g
        nb: int = ((b - min_b) * 255) // span_b if span_b > 0 else b
        out.pixels[i] = pack_rgba(nr, ng, nb, a)
        i += 1
    return out
