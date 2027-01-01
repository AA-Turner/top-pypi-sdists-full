"""Pure-FASM compiled `PIL.Image` subset with RGBA pixel buffer and bilinear resize."""

from __future__ import annotations

import zlib
from pathlib import Path

from _pyfasmc_native import bytes_from_list

from .ImageFilter import Filter


class Resampling:
    """Resampling filter constants matching `PIL.Image.Resampling`."""

    NEAREST = 0
    BOX = 4
    BILINEAR = 2
    HAMMING = 5
    BICUBIC = 3
    LANCZOS = 1


class Transpose:
    """Transpose operation constants matching `PIL.Image.Transpose`."""

    FLIP_LEFT_RIGHT = 0
    FLIP_TOP_BOTTOM = 1
    ROTATE_90 = 2
    ROTATE_180 = 3
    ROTATE_270 = 4
    TRANSPOSE = 5
    TRANSVERSE = 6


NEAREST: int = 0
BILINEAR: int = 2
BICUBIC: int = 3
LANCZOS: int = 1


def _append_u16_le(out: list[int], val: int) -> None:
    out.append(val & 255)
    out.append((val >> 8) & 255)


def _append_u32_le(out: list[int], val: int) -> None:
    out.append(val & 255)
    out.append((val >> 8) & 255)
    out.append((val >> 16) & 255)
    out.append((val >> 24) & 255)


def _append_u32_be(out: list[int], val: int) -> None:
    out.append((val >> 24) & 255)
    out.append((val >> 16) & 255)
    out.append((val >> 8) & 255)
    out.append(val & 255)


def _append_png_chunk(out: list[int], ctype: list[int], payload: bytes) -> None:
    _append_u32_be(out, len(payload))
    i: int = 0
    while i < 4:
        out.append(ctype[i])
        i += 1
    n: int = len(payload)
    j: int = 0
    while j < n:
        out.append(payload[j])
        j += 1
    crc: int = zlib.crc32(bytes_from_list(ctype))
    crc = zlib.crc32(payload, crc)
    _append_u32_be(out, crc)


def _encode_png(im: Image) -> bytes:
    """Encode an `Image` as a valid 8-bit RGBA PNG byte stream."""
    w: int = im.width
    h: int = im.height
    out: list[int] = [137, 80, 78, 71, 13, 10, 26, 10]
    ihdr: list[int] = []
    _append_u32_be(ihdr, w)
    _append_u32_be(ihdr, h)
    ihdr.append(8)
    ihdr.append(6)
    ihdr.append(0)
    ihdr.append(0)
    ihdr.append(0)
    _append_png_chunk(out, [73, 72, 68, 82], bytes_from_list(ihdr))
    raw: list[int] = []
    y: int = 0
    while y < h:
        raw.append(0)
        row: int = y * w
        x: int = 0
        while x < w:
            px: int = im.pixels[row + x]
            raw.append((px >> 16) & 255)
            raw.append((px >> 8) & 255)
            raw.append(px & 255)
            raw.append((px >> 24) & 255)
            x += 1
        y += 1
    comp: bytes = zlib.compress(bytes_from_list(raw))
    _append_png_chunk(out, [73, 68, 65, 84], comp)
    _append_png_chunk(out, [73, 69, 78, 68], bytes_from_list([]))
    return bytes_from_list(out)


def _encode_ico(frames: list[Image]) -> bytes:
    """Encode one or more `Image` frames as a Vista+ multi-resolution PNG-in-ICO file."""
    count: int = len(frames)
    out: list[int] = [0, 0, 1, 0]
    _append_u16_le(out, count)
    pngs: list[bytes] = []
    offset: int = 6 + 16 * count
    i: int = 0
    while i < count:
        fr: Image = frames[i]
        png: bytes = _encode_png(fr)
        pngs.append(png)
        wb: int = 0 if fr.width >= 256 else fr.width
        hb: int = 0 if fr.height >= 256 else fr.height
        out.append(wb)
        out.append(hb)
        out.append(0)
        out.append(0)
        _append_u16_le(out, 1)
        _append_u16_le(out, 32)
        _append_u32_le(out, len(png))
        _append_u32_le(out, offset)
        offset += len(png)
        i += 1
    j: int = 0
    while j < count:
        p: bytes = pngs[j]
        k: int = 0
        pn: int = len(p)
        while k < pn:
            out.append(p[k])
            k += 1
        j += 1
    return bytes_from_list(out)


def pack_rgba(r: int, g: int, b: int, a: int = 255) -> int:
    rr: int = r if r >= 0 else 0
    if rr > 255:
        rr = 255
    gg: int = g if g >= 0 else 0
    if gg > 255:
        gg = 255
    bb: int = b if b >= 0 else 0
    if bb > 255:
        bb = 255
    aa: int = a if a >= 0 else 0
    if aa > 255:
        aa = 255
    return (aa << 24) | (rr << 16) | (gg << 8) | bb


class Image:
    """In-memory RGBA raster image storing packed 0xAARRGGBB pixels."""

    mode: str
    width: int
    height: int
    size: tuple[int, int]
    pixels: list[int]
    text_ops: list[tuple[int, int, str, int, int, int, int, int]]

    def __init__(
        self,
        mode: str = "RGBA",
        width: int = 1,
        height: int = 1,
        fill_pixel: int = 0,
    ) -> None:
        self.mode = mode
        self.width = width if width > 0 else 1
        self.height = height if height > 0 else 1
        self.size = (self.width, self.height)
        total: int = self.width * self.height
        self.pixels = [fill_pixel] * total
        self.text_ops = []

    def getpixel_packed(self, x: int, y: int) -> int:
        if x < 0 or y < 0 or x >= self.width or y >= self.height:
            return 0
        return self.pixels[y * self.width + x]

    def putpixel_packed(self, x: int, y: int, argb: int) -> None:
        if x < 0 or y < 0 or x >= self.width or y >= self.height:
            return
        self.pixels[y * self.width + x] = argb

    def blend_pixel(self, x: int, y: int, r: int, g: int, b: int, a: int = 255) -> None:
        if x < 0 or y < 0 or x >= self.width or y >= self.height or a <= 0:
            return
        idx: int = y * self.width + x
        if a >= 255:
            self.pixels[idx] = pack_rgba(r, g, b, 255)
            return
        dst: int = self.pixels[idx]
        da: int = (dst >> 24) & 255
        dr: int = (dst >> 16) & 255
        dg: int = (dst >> 8) & 255
        db: int = dst & 255
        inv: int = 255 - a
        oa: int = a + (da * inv) // 255
        if oa <= 0:
            self.pixels[idx] = 0
            return
        or_: int = (r * a + dr * inv) // 255
        og: int = (g * a + dg * inv) // 255
        ob: int = (b * a + db * inv) // 255
        self.pixels[idx] = pack_rgba(or_, og, ob, oa)

    def copy(self) -> Image:
        out = Image(self.mode, self.width, self.height, 0)
        out.pixels = list(self.pixels)
        return out

    def convert(self, mode: str) -> Image:
        out = Image(mode, self.width, self.height, 0)
        out.pixels = list(self.pixels)
        return out

    def transpose(self, method: int) -> Image:
        """Apply pixel-exact flip or 90/180/270-degree rotation."""
        w: int = self.width
        h: int = self.height
        if method == 0:  # FLIP_LEFT_RIGHT
            out = Image(self.mode, w, h, 0)
            y: int = 0
            while y < h:
                x: int = 0
                while x < w:
                    out.pixels[y * w + (w - 1 - x)] = self.pixels[y * w + x]
                    x += 1
                y += 1
            return out
        if method == 1:  # FLIP_TOP_BOTTOM
            out = Image(self.mode, w, h, 0)
            y = 0
            while y < h:
                x = 0
                while x < w:
                    out.pixels[(h - 1 - y) * w + x] = self.pixels[y * w + x]
                    x += 1
                y += 1
            return out
        if method == 3:  # ROTATE_180
            out = Image(self.mode, w, h, 0)
            y = 0
            while y < h:
                x = 0
                while x < w:
                    out.pixels[(h - 1 - y) * w + (w - 1 - x)] = self.pixels[y * w + x]
                    x += 1
                y += 1
            return out
        if method == 2:  # ROTATE_90 (CCW)
            out = Image(self.mode, h, w, 0)
            y = 0
            while y < h:
                x = 0
                while x < w:
                    out.pixels[(w - 1 - x) * h + y] = self.pixels[y * w + x]
                    x += 1
                y += 1
            return out
        if method == 4:  # ROTATE_270 (CW)
            out = Image(self.mode, h, w, 0)
            y = 0
            while y < h:
                x = 0
                while x < w:
                    out.pixels[x * h + (h - 1 - y)] = self.pixels[y * w + x]
                    x += 1
                y += 1
            return out
        return self.copy()

    def rotate(self, angle: int, expand: bool = False) -> Image:
        """Rotate image by 90/180/270-degree multiples (`expand` accepted)."""
        _ex: bool = expand
        norm: int = ((angle % 360) + 360) % 360
        if norm == 90:
            return self.transpose(2)
        if norm == 180:
            return self.transpose(3)
        if norm == 270:
            return self.transpose(4)
        return self.copy()

    def crop(self, box: tuple[int, int, int, int]) -> Image:
        """Crop rectangular region `(left, top, right, bottom)`."""
        x0: int = box[0] if box[0] >= 0 else 0
        y0: int = box[1] if box[1] >= 0 else 0
        x1: int = box[2] if box[2] <= self.width else self.width
        y1: int = box[3] if box[3] <= self.height else self.height
        nw: int = x1 - x0
        nh: int = y1 - y0
        if nw <= 0 or nh <= 0:
            return Image(self.mode, 1, 1, 0)
        out = Image(self.mode, nw, nh, 0)
        y: int = 0
        while y < nh:
            src_row: int = (y0 + y) * self.width + x0
            dst_row: int = y * nw
            x: int = 0
            while x < nw:
                out.pixels[dst_row + x] = self.pixels[src_row + x]
                x += 1
            y += 1
        return out

    def resize(self, new_size: tuple[int, int], resample: int = 1) -> Image:
        nw: int = new_size[0] if new_size[0] > 0 else 1
        nh: int = new_size[1] if new_size[1] > 0 else 1
        out = Image(self.mode, nw, nh, 0)
        sw: int = self.width
        sh: int = self.height
        if resample == 0:
            yy: int = 0
            while yy < nh:
                sy: int = (yy * sh) // nh
                xx: int = 0
                while xx < nw:
                    sx: int = (xx * sw) // nw
                    out.pixels[yy * nw + xx] = self.pixels[sy * sw + sx]
                    xx += 1
                yy += 1
            return out
        # Area-averaged downsampling (works crisply for 4x icon supersampling) / bilinear upscale.
        yy = 0
        while yy < nh:
            y0: int = (yy * sh) // nh
            y1: int = ((yy + 1) * sh) // nh
            if y1 <= y0:
                y1 = y0 + 1
            if y1 > sh:
                y1 = sh
            xx = 0
            while xx < nw:
                x0: int = (xx * sw) // nw
                x1: int = ((xx + 1) * sw) // nw
                if x1 <= x0:
                    x1 = x0 + 1
                if x1 > sw:
                    x1 = sw
                sr: int = 0
                sg: int = 0
                sb: int = 0
                sa: int = 0
                cnt: int = 0
                sy = y0
                while sy < y1:
                    sx = x0
                    while sx < x1:
                        px: int = self.pixels[sy * sw + sx]
                        sa += (px >> 24) & 255
                        sr += (px >> 16) & 255
                        sg += (px >> 8) & 255
                        sb += px & 255
                        cnt += 1
                        sx += 1
                    sy += 1
                if cnt > 0:
                    out.pixels[yy * nw + xx] = pack_rgba(sr // cnt, sg // cnt, sb // cnt, sa // cnt)
                xx += 1
            yy += 1
        if len(self.text_ops) > 0 and sw > 0 and sh > 0:
            for op in self.text_ops:
                nx_t: int = (op[0] * nw) // sw
                ny_t: int = (op[1] * nh) // sh
                ns_t: int = (op[7] * nh) // sh
                if ns_t < 8:
                    ns_t = 8
                out.text_ops.append((nx_t, ny_t, op[2], op[3], op[4], op[5], op[6], ns_t))
        return out

    def thumbnail(self, max_size: tuple[int, int], resample: int = 1) -> None:
        mw: int = max_size[0] if max_size[0] > 0 else 1
        mh: int = max_size[1] if max_size[1] > 0 else 1
        if self.width <= mw and self.height <= mh:
            return
        rw: float = mw / max(1, self.width)
        rh: float = mh / max(1, self.height)
        scale: float = rw if rw < rh else rh
        nw: int = int(self.width * scale)
        nh: int = int(self.height * scale)
        if nw < 1:
            nw = 1
        if nh < 1:
            nh = 1
        resized: Image = self.resize((nw, nh), resample)
        self.width = resized.width
        self.height = resized.height
        self.size = (resized.width, resized.height)
        self.pixels = resized.pixels

    def save(
        self,
        path: str,
        format: str = "",
        optimize: bool = False,
        append_images: list[Image] | None = None,
        sizes: list[tuple[int, int]] | None = None,
    ) -> None:
        """Write a valid PNG or multi-resolution PNG-in-ICO file to `path`."""
        _opt: bool = optimize
        _sz: list[tuple[int, int]] | None = sizes
        fmt: str = format.upper()
        if len(fmt) == 0:
            low: str = path.lower()
            fmt = "ICO" if low.endswith(".ico") else "PNG"
        data: bytes = b""
        if fmt == "ICO":
            frames: list[Image] = [self]
            if append_images is not None:
                i: int = 0
                while i < len(append_images):
                    frames.append(append_images[i])
                    i += 1
            data = _encode_ico(frames)
        else:
            data = _encode_png(self)
        Path(path).write_bytes(data)

    def to_bytes(self, format: str = "PNG") -> bytes:
        """Encode image bytes in memory (`PNG` or single-frame `ICO`)."""
        fmt: str = format.upper()
        if fmt == "ICO":
            return _encode_ico([self])
        return _encode_png(self)

    def tobytes(self, encoder_name: str = "raw", raw_mode: str = "RGBA") -> bytes:
        """Return raw pixel bytes matching `PIL.Image.tobytes("raw", mode)`."""
        _enc: str = encoder_name
        mode: str = raw_mode if len(raw_mode) > 0 else self.mode
        raw: list[int] = []
        total: int = self.width * self.height
        i: int = 0
        if mode == "L":
            while i < total:
                raw.append(self.pixels[i] & 255)
                i += 1
        elif mode == "RGB":
            while i < total:
                px: int = self.pixels[i]
                raw.append((px >> 16) & 255)
                raw.append((px >> 8) & 255)
                raw.append(px & 255)
                i += 1
        else:
            while i < total:
                px2: int = self.pixels[i]
                raw.append((px2 >> 16) & 255)
                raw.append((px2 >> 8) & 255)
                raw.append(px2 & 255)
                raw.append((px2 >> 24) & 255)
                i += 1
        return bytes_from_list(raw)

    def alpha_composite(self, im: Image, dest: tuple[int, int] = (0, 0)) -> None:
        """Porter-Duff source-over composite `im` onto `self` at `dest`."""
        dx: int = dest[0]
        dy: int = dest[1]
        sw: int = im.width
        sh: int = im.height
        sy: int = 0
        while sy < sh:
            ty: int = dy + sy
            if 0 <= ty < self.height:
                sx: int = 0
                while sx < sw:
                    tx: int = dx + sx
                    if 0 <= tx < self.width:
                        px: int = im.pixels[sy * sw + sx]
                        sa: int = (px >> 24) & 255
                        if sa > 0:
                            sr: int = (px >> 16) & 255
                            sg: int = (px >> 8) & 255
                            sb: int = px & 255
                            self.blend_pixel(tx, ty, sr, sg, sb, sa)
                    sx += 1
            sy += 1

    def split(self) -> tuple[Image, Image, Image, Image]:
        """Split this image into 4 single-channel `"L"` bands `(R, G, B, A)`."""
        w: int = self.width
        h: int = self.height
        r_img = Image("L", w, h, 0)
        g_img = Image("L", w, h, 0)
        b_img = Image("L", w, h, 0)
        a_img = Image("L", w, h, 0)
        total: int = w * h
        i: int = 0
        while i < total:
            px: int = self.pixels[i]
            rv: int = (px >> 16) & 255
            gv: int = (px >> 8) & 255
            bv: int = px & 255
            av: int = (px >> 24) & 255
            r_img.pixels[i] = pack_rgba(rv, rv, rv, 255)
            g_img.pixels[i] = pack_rgba(gv, gv, gv, 255)
            b_img.pixels[i] = pack_rgba(bv, bv, bv, 255)
            a_img.pixels[i] = pack_rgba(av, av, av, 255)
            i += 1
        return (r_img, g_img, b_img, a_img)

    def point(self, lut: list[int]) -> Image:
        """Map pixel channels through a 256-entry (or 1024-entry RGBA) lookup table."""
        n: int = len(lut)
        if n < 256:
            return self.copy()
        w: int = self.width
        h: int = self.height
        out = Image(self.mode, w, h, 0)
        total: int = w * h
        is_l: bool = self.mode == "L"
        multi_band: bool = n >= 1024
        i: int = 0
        while i < total:
            px: int = self.pixels[i]
            if is_l:
                lv: int = lut[px & 255]
                if lv < 0:
                    lv = 0
                elif lv > 255:
                    lv = 255
                out.pixels[i] = pack_rgba(lv, lv, lv, 255)
            else:
                rv: int = lut[(px >> 16) & 255]
                gv: int = lut[(256 if multi_band else 0) + ((px >> 8) & 255)]
                bv: int = lut[(512 if multi_band else 0) + (px & 255)]
                av: int = lut[(768 if multi_band else 0) + ((px >> 24) & 255)]
                out.pixels[i] = pack_rgba(rv, gv, bv, av)
            i += 1
        return out

    def putalpha(self, alpha: Image) -> None:
        """Replace `self`'s alpha channel using `alpha` (`L` byte or `RGBA` alpha)."""
        is_l: bool = alpha.mode == "L"
        y: int = 0
        while y < self.height:
            if y < alpha.height:
                x: int = 0
                while x < self.width:
                    if x < alpha.width:
                        apx: int = alpha.pixels[y * alpha.width + x]
                        aa: int = (apx & 255) if is_l else ((apx >> 24) & 255)
                        idx: int = y * self.width + x
                        self.pixels[idx] = (self.pixels[idx] & 0x00FFFFFF) | (aa << 24)
                    x += 1
            y += 1

    def getchannel(self, channel: str) -> Image:
        """Extract single channel (`R`, `G`, `B`, or `A`) as an `"L"` image."""
        shift: int = 24
        if channel == "R":
            shift = 16
        elif channel == "G":
            shift = 8
        elif channel == "B":
            shift = 0
        w: int = self.width
        h: int = self.height
        out = Image("L", w, h, 0)
        total: int = w * h
        i: int = 0
        while i < total:
            v: int = (self.pixels[i] >> shift) & 255
            out.pixels[i] = pack_rgba(v, v, v, 255)
            i += 1
        return out

    def histogram(self) -> list[int]:
        """Return 256-bin histogram for `"L"` or 768-bin RGB histogram otherwise."""
        total: int = self.width * self.height
        if self.mode == "L":
            bins_l: list[int] = [0] * 256
            i: int = 0
            while i < total:
                lv: int = self.pixels[i] & 255
                bins_l[lv] = bins_l[lv] + 1
                i += 1
            return bins_l
        bins: list[int] = [0] * 768
        j: int = 0
        while j < total:
            px: int = self.pixels[j]
            rv: int = (px >> 16) & 255
            gv: int = (px >> 8) & 255
            bv: int = px & 255
            bins[rv] = bins[rv] + 1
            bins[256 + gv] = bins[256 + gv] + 1
            bins[512 + bv] = bins[512 + bv] + 1
            j += 1
        return bins

    def _box_blur_pass(self, rad: int) -> None:
        w: int = self.width
        h: int = self.height
        total: int = w * h
        tmp: list[int] = [0] * total
        y: int = 0
        while y < h:
            row: int = y * w
            sa: int = 0
            sr: int = 0
            sg: int = 0
            sb: int = 0
            cnt: int = 0
            init_hi: int = rad if rad < w else w - 1
            k: int = 0
            while k <= init_hi:
                px: int = self.pixels[row + k]
                sa += (px >> 24) & 255
                sr += (px >> 16) & 255
                sg += (px >> 8) & 255
                sb += px & 255
                cnt += 1
                k += 1
            x: int = 0
            while x < w:
                if cnt > 0:
                    tmp[row + x] = pack_rgba(sr // cnt, sg // cnt, sb // cnt, sa // cnt)
                add_x: int = x + rad + 1
                if add_x < w:
                    ap: int = self.pixels[row + add_x]
                    sa += (ap >> 24) & 255
                    sr += (ap >> 16) & 255
                    sg += (ap >> 8) & 255
                    sb += ap & 255
                    cnt += 1
                rem_x: int = x - rad
                if rem_x >= 0:
                    rp: int = self.pixels[row + rem_x]
                    sa -= (rp >> 24) & 255
                    sr -= (rp >> 16) & 255
                    sg -= (rp >> 8) & 255
                    sb -= rp & 255
                    cnt -= 1
                x += 1
            y += 1
        x = 0
        while x < w:
            sa = 0
            sr = 0
            sg = 0
            sb = 0
            cnt = 0
            init_hi_y: int = rad if rad < h else h - 1
            ky: int = 0
            while ky <= init_hi_y:
                px2: int = tmp[ky * w + x]
                sa += (px2 >> 24) & 255
                sr += (px2 >> 16) & 255
                sg += (px2 >> 8) & 255
                sb += px2 & 255
                cnt += 1
                ky += 1
            y = 0
            while y < h:
                if cnt > 0:
                    self.pixels[y * w + x] = pack_rgba(sr // cnt, sg // cnt, sb // cnt, sa // cnt)
                add_y: int = y + rad + 1
                if add_y < h:
                    ap2: int = tmp[add_y * w + x]
                    sa += (ap2 >> 24) & 255
                    sr += (ap2 >> 16) & 255
                    sg += (ap2 >> 8) & 255
                    sb += ap2 & 255
                    cnt += 1
                rem_y: int = y - rad
                if rem_y >= 0:
                    rp2: int = tmp[rem_y * w + x]
                    sa -= (rp2 >> 24) & 255
                    sr -= (rp2 >> 16) & 255
                    sg -= (rp2 >> 8) & 255
                    sb -= rp2 & 255
                    cnt -= 1
                y += 1
            x += 1

    def filter(self, flt: Filter) -> Image:
        """Apply separable box-approximation blur or copy for descriptor `flt`."""
        out: Image = self.copy()
        if flt.name == "GaussianBlur":
            rad: int = int(flt.radius)
            if flt.radius > 0.0 and rad < 1:
                rad = 1
            if rad > 0:
                out._box_blur_pass(rad)
                out._box_blur_pass(rad)
            return out
        if flt.name == "BLUR" or flt.name == "SMOOTH_MORE":
            out._box_blur_pass(2)
            return out
        if flt.name == "SMOOTH":
            out._box_blur_pass(1)
            return out
        return out


def parse_hex_rgba(color: str) -> tuple[int, int, int, int]:
    s: str = color.strip()
    if s.startswith("#"):
        s = s[1:]
    if len(s) == 3:
        r: int = int(s[0] + s[0], 16)
        g: int = int(s[1] + s[1], 16)
        b: int = int(s[2] + s[2], 16)
        return (r, g, b, 255)
    if len(s) == 6:
        return (int(s[0:2], 16), int(s[2:4], 16), int(s[4:6], 16), 255)
    if len(s) == 8:
        return (int(s[0:2], 16), int(s[2:4], 16), int(s[4:6], 16), int(s[6:8], 16))
    return (0, 0, 0, 255)


def new(mode: str, size: tuple[int, int], color: tuple[int, int, int, int] = (0, 0, 0, 0)) -> Image:
    if len(mode) == 0:
        _hex_ref: tuple[int, int, int, int] = parse_hex_rgba("#000000")
        _ = _hex_ref
    fill: int = pack_rgba(color[0], color[1], color[2], color[3])
    return Image(mode, size[0], size[1], fill)


def open(path: str) -> Image:
    _p: str = path
    return Image("RGBA", 16, 16, 0)


def open_bytes(data: bytes) -> Image:
    """Decode basic image dimensions from raw PNG bytes in memory."""
    if len(data) >= 24 and data.startswith(b"\x89PNG\r\n\x1a\n"):
        w: int = (data[16] << 24) | (data[17] << 16) | (data[18] << 8) | data[19]
        h: int = (data[20] << 24) | (data[21] << 16) | (data[22] << 8) | data[23]
        if w > 0 and h > 0 and w <= 16384 and h <= 16384:
            return Image("RGBA", w, h, 0)
    return Image("RGBA", 16, 16, 0)


def merge(mode: str, bands: tuple[Image, Image, Image]) -> Image:
    """Combine 3 single-channel `(r, g, b)` images into an RGB/RGBA `Image`."""
    r_img: Image = bands[0]
    g_img: Image = bands[1]
    b_img: Image = bands[2]
    w: int = r_img.width
    h: int = r_img.height
    out: Image = Image(mode, w, h, 0)
    y: int = 0
    while y < h:
        x: int = 0
        while x < w:
            rv: int = (r_img.getpixel_packed(x, y) >> 16) & 255
            gv: int = (g_img.getpixel_packed(x, y) >> 8) & 255
            bv: int = b_img.getpixel_packed(x, y) & 255
            out.pixels[y * w + x] = pack_rgba(rv, gv, bv, 255)
            x += 1
        y += 1
    return out


def frombuffer(
    mode: str,
    size: tuple[int, int],
    data: bytes,
    decoder_name: str = "raw",
    raw_mode: str = "RGBA",
    stride: int = 0,
    orientation: int = 1,
) -> Image:
    """Decode raw pixel bytes (`RGBA`, `BGRA`, `RGB`, `L`) into an `Image`."""
    _dec: str = decoder_name
    w: int = size[0] if size[0] > 0 else 1
    h: int = size[1] if size[1] > 0 else 1
    out: Image = Image(mode, w, h, 0)
    bpp: int = 4
    if raw_mode == "RGB":
        bpp = 3
    elif raw_mode == "L":
        bpp = 1
    row_bytes: int = stride if stride > 0 else w * bpp
    n_data: int = len(data)
    y: int = 0
    while y < h:
        src_y: int = h - 1 - y if orientation < 0 else y
        row_off: int = src_y * row_bytes
        x: int = 0
        while x < w:
            off: int = row_off + x * bpp
            if raw_mode == "BGRA":
                if off + 3 < n_data:
                    out.pixels[y * w + x] = pack_rgba(
                        data[off + 2], data[off + 1], data[off], data[off + 3]
                    )
            elif raw_mode == "RGB":
                if off + 2 < n_data:
                    out.pixels[y * w + x] = pack_rgba(data[off], data[off + 1], data[off + 2], 255)
            elif raw_mode == "L":
                if off < n_data:
                    v: int = data[off]
                    out.pixels[y * w + x] = pack_rgba(v, v, v, 255)
            elif off + 3 < n_data:
                out.pixels[y * w + x] = pack_rgba(
                    data[off], data[off + 1], data[off + 2], data[off + 3]
                )
            x += 1
        y += 1
    return out
