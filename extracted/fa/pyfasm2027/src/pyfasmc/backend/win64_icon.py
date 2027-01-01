"""Pure-Python Win32 .ico parser, procedural multi-size icon generator, and FASM .rsrc emitter."""

from __future__ import annotations

import math
import struct
from pathlib import Path

from pyfasmc.backend.emitter import AsmEmitter

_ICON_SIZES: tuple[int, ...] = (16, 32, 48, 64)

# Crisp 5x7 uppercase bitmap font (A-Z, 0-9) for fallback monogram icons.
_FONT_5X7: dict[str, tuple[str, ...]] = {
    "A": (".###.", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"),
    "B": ("####.", "#...#", "#...#", "####.", "#...#", "#...#", "####."),
    "C": (".####", "#....", "#....", "#....", "#....", "#....", ".####"),
    "D": ("####.", "#...#", "#...#", "#...#", "#...#", "#...#", "####."),
    "E": ("#####", "#....", "#....", "####.", "#....", "#....", "#####"),
    "F": ("#####", "#....", "#....", "####.", "#....", "#....", "#...."),
    "G": (".####", "#....", "#....", "#..##", "#...#", "#...#", ".###."),
    "H": ("#...#", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"),
    "I": (".###.", "..#..", "..#..", "..#..", "..#..", "..#..", ".###."),
    "J": ("..###", "...#.", "...#.", "...#.", "#..#.", "#..#.", ".##.."),
    "K": ("#...#", "#..#.", "#.#..", "##...", "#.#..", "#..#.", "#...#"),
    "L": ("#....", "#....", "#....", "#....", "#....", "#....", "#####"),
    "M": ("#...#", "##.##", "#.#.#", "#...#", "#...#", "#...#", "#...#"),
    "N": ("#...#", "##..#", "#.#.#", "#..##", "#...#", "#...#", "#...#"),
    "O": (".###.", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."),
    "P": ("####.", "#...#", "#...#", "####.", "#....", "#....", "#...."),
    "Q": (".###.", "#...#", "#...#", "#...#", "#.#.#", "#..#.", ".##.#"),
    "R": ("####.", "#...#", "#...#", "####.", "#.#..", "#..#.", "#...#"),
    "S": (".####", "#....", "#....", ".###.", "....#", "....#", "####."),
    "T": ("#####", "..#..", "..#..", "..#..", "..#..", "..#..", "..#.."),
    "U": ("#...#", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."),
    "V": ("#...#", "#...#", "#...#", "#...#", ".#.#.", ".#.#.", "..#.."),
    "W": ("#...#", "#...#", "#...#", "#...#", "#.#.#", "##.##", "#...#"),
    "X": ("#...#", "#...#", ".#.#.", "..#..", ".#.#.", "#...#", "#...#"),
    "Y": ("#...#", "#...#", ".#.#.", "..#..", "..#..", "..#..", "..#.."),
    "Z": ("#####", "....#", "...#.", "..#..", ".#...", "#....", "#####"),
    "0": (".###.", "#..##", "#.#.#", "#.#.#", "##..#", "#...#", ".###."),
    "1": ("..#..", ".##..", "..#..", "..#..", "..#..", "..#..", ".###."),
    "2": (".###.", "#...#", "....#", "..##.", ".#...", "#....", "#####"),
    "3": ("####.", "....#", "....#", ".###.", "....#", "....#", "####."),
    "4": ("#..#.", "#..#.", "#..#.", "#####", "...#.", "...#.", "...#."),
    "5": ("#####", "#....", "####.", "....#", "....#", "#...#", ".###."),
    "6": (".###.", "#....", "####.", "#...#", "#...#", "#...#", ".###."),
    "7": ("#####", "....#", "...#.", "..#..", ".#...", ".#...", ".#..."),
    "8": (".###.", "#...#", "#...#", ".###.", "#...#", "#...#", ".###."),
    "9": (".###.", "#...#", "#...#", ".####", "....#", "....#", ".###."),
}


def _signed_round_rect_dist(x: float, y: float, size: float, margin: float, rad: float) -> float:
    half = size * 0.5
    hx = half - margin - rad
    hy = half - margin - rad
    qx = abs(x - half) - hx
    qy = abs(y - half) - hy
    ox = max(qx, 0.0)
    oy = max(qy, 0.0)
    return math.hypot(ox, oy) + min(max(qx, qy), 0.0) - rad


def _blend_pixel(
    buf: bytearray, w: int, h: int, px: int, py: int, r: int, g: int, b: int, a: int
) -> None:
    if px < 0 or px >= w or py < 0 or py >= h or a <= 0:
        return
    off = (py * w + px) * 4
    sa = a / 255.0
    da = buf[off + 3] / 255.0
    out_a = sa + da * (1.0 - sa)
    if out_a <= 1e-6:
        return
    buf[off] = min(255, int((b * sa + buf[off] * da * (1.0 - sa)) / out_a + 0.5))
    buf[off + 1] = min(255, int((g * sa + buf[off + 1] * da * (1.0 - sa)) / out_a + 0.5))
    buf[off + 2] = min(255, int((r * sa + buf[off + 2] * da * (1.0 - sa)) / out_a + 0.5))
    buf[off + 3] = min(255, int(out_a * 255.0 + 0.5))


def _render_icon_rgba(size: int, ch: str, *, is_plot_app: bool) -> bytes:
    """Render a crisp top-down BGRA bitmap for one icon size."""
    buf = bytearray(size * size * 4)
    margin = max(1.0, size * (2.0 / 64.0))
    radius = size * (14.0 / 64.0)
    border = max(1.0, size * (2.2 / 64.0))

    # Top-to-bottom rounded badge gradient (#1D4ED8 -> #1E3A8A, border #93C5FD).
    for py in range(size):
        t = py / max(1, size - 1)
        br_top = (37, 99, 235) if not is_plot_app else (30, 64, 175)
        br_bot = (29, 78, 216) if not is_plot_app else (15, 23, 42)
        fg_r = int(br_top[0] * (1.0 - t) + br_bot[0] * t)
        fg_g = int(br_top[1] * (1.0 - t) + br_bot[1] * t)
        fg_b = int(br_top[2] * (1.0 - t) + br_bot[2] * t)
        for px in range(size):
            d = _signed_round_rect_dist(px + 0.5, py + 0.5, float(size), margin, radius)
            if d > 0.75:
                continue
            cov = max(0.0, min(1.0, 0.75 - d))
            alpha = int(cov * 255.0 + 0.5)
            if d > -border:
                bt = max(0.0, min(1.0, (d + border) / max(0.6, border * 0.55)))
                rr = int(fg_r * (1.0 - bt) + 147 * bt)
                gg = int(fg_g * (1.0 - bt) + 197 * bt)
                bb = int(fg_b * (1.0 - bt) + 253 * bt)
            else:
                rr, gg, bb = fg_r, fg_g, fg_b
            off = (py * size + px) * 4
            buf[off] = bb
            buf[off + 1] = gg
            buf[off + 2] = rr
            buf[off + 3] = alpha

    if is_plot_app:
        # Axes cross + glowing blue/white quadratic parabola + emerald roots + amber vertex.
        ax_y = int(size * 0.64)
        ax_x = int(size * 0.50)
        pad = int(size * 0.16)
        for px in range(pad, size - pad):
            _blend_pixel(buf, size, size, px, ax_y, 148, 163, 184, 150)
        for py in range(pad, size - pad):
            _blend_pixel(buf, size, size, ax_x, py, 148, 163, 184, 120)
        thick = max(1.0, size * 0.055)
        for py in range(size):
            for px in range(size):
                xn = (px + 0.5 - size * 0.5) / (size * 0.30)
                if abs(xn) > 1.08:
                    continue
                yn = 0.78 - 0.56 * (xn * xn)
                target_y = yn * size
                dist = abs((py + 0.5) - target_y)
                if dist <= thick + 0.8:
                    cov = max(0.0, min(1.0, thick + 0.6 - dist))
                    _blend_pixel(buf, size, size, px, py, 248, 250, 252, int(cov * 255))
        # Emerald root dots & amber vertex diamond
        dot_r = max(1.4, size * 0.065)
        root_off = size * 0.25
        for cx, cy, col in (
            (size * 0.5 - root_off, ax_y + 0.5, (52, 211, 153)),
            (size * 0.5 + root_off, ax_y + 0.5, (52, 211, 153)),
            (size * 0.5, size * 0.78, (251, 191, 36)),
        ):
            for py in range(size):
                for px in range(size):
                    dd = math.hypot(px + 0.5 - cx, py + 0.5 - cy)
                    if dd <= dot_r + 0.6:
                        cov = max(0.0, min(1.0, dot_r + 0.5 - dd))
                        _blend_pixel(
                            buf, size, size, px, py, col[0], col[1], col[2], int(cov * 255)
                        )
    else:
        glyph = _FONT_5X7.get(ch.upper(), _FONT_5X7["G"])
        gw = 5
        gh = 7
        cell = size * (0.52 / gh)
        ox = (size - gw * cell) * 0.5
        oy = (size - gh * cell) * 0.5
        for py in range(size):
            gy = int((py + 0.5 - oy) / cell)
            if gy < 0 or gy >= gh:
                continue
            row_pat = glyph[gy]
            for px in range(size):
                gx = int((px + 0.5 - ox) / cell)
                if 0 <= gx < gw and row_pat[gx] == "#":
                    _blend_pixel(buf, size, size, px, py, 255, 255, 255, 255)
    return bytes(buf)


def _bgra_to_icon_dib(size: int, bgra: bytes) -> bytes:
    """Convert top-down BGRA pixels to bottom-up BITMAPINFOHEADER + XOR + 1-bpp AND mask."""
    header = struct.pack(
        "<IIIHHIIIIII",
        40,  # biSize
        size,  # biWidth
        size * 2,  # biHeight (XOR + AND)
        1,  # biPlanes
        32,  # biBitCount
        0,  # BI_RGB
        0,  # biSizeImage
        0,
        0,
        0,
        0,
    )
    xor_rows = bytearray()
    and_stride = ((size + 31) // 32) * 4
    and_rows = bytearray(and_stride * size)
    for y in range(size - 1, -1, -1):
        row_start = y * size * 4
        xor_rows.extend(bgra[row_start : row_start + size * 4])
        dst_y = size - 1 - y
        for x in range(size):
            if bgra[row_start + x * 4 + 3] < 16:
                and_rows[dst_y * and_stride + (x >> 3)] |= 0x80 >> (x & 7)
    return header + bytes(xor_rows) + bytes(and_rows)


def generate_app_icon_ico(source_file: str, *, is_plot_app: bool = False) -> bytes:
    """Build a standalone multi-resolution (16/32/48/64) Win32 .ico file in memory."""
    stem = Path(source_file).stem or "G"
    ch = next((c for c in stem if c.isalnum()), "G")
    images: list[tuple[int, bytes]] = []
    for sz in _ICON_SIZES:
        bgra = _render_icon_rgba(sz, ch, is_plot_app=is_plot_app)
        images.append((sz, _bgra_to_icon_dib(sz, bgra)))
    header = struct.pack("<HHH", 0, 1, len(images))
    entries = bytearray()
    offset = 6 + 16 * len(images)
    for sz, dib in images:
        entries.extend(
            struct.pack(
                "<BBBBHHII",
                sz if sz < 256 else 0,
                sz if sz < 256 else 0,
                0,
                0,
                1,
                32,
                len(dib),
                offset,
            )
        )
        offset += len(dib)
    return header + bytes(entries) + b"".join(dib for _sz, dib in images)


def resolve_icon_bytes(
    source_file: str,
    explicit_icon: Path | None = None,
    *,
    is_plot_app: bool = False,
) -> bytes:
    """Load explicit `--icon`, discover `<dir>/assets/icons/<stem>.ico`, or generate one."""
    if explicit_icon is not None and explicit_icon.is_file():
        return explicit_icon.read_bytes()
    src_path = Path(source_file)
    if src_path.name and src_path.name != "<input>":
        stem = src_path.stem
        base = src_path.resolve().parent
        for cand in (base / "assets" / "icons" / f"{stem}.ico", base / f"{stem}.ico"):
            if cand.is_file():
                return cand.read_bytes()
    return generate_app_icon_ico(source_file, is_plot_app=is_plot_app)


def parse_ico_entries(ico_bytes: bytes) -> list[tuple[int, int, int, int, int, int, bytes]]:
    """Parse `.ico` into `(width, height, colors, reserved, planes, bpp, payload)` tuples."""
    if len(ico_bytes) < 6:
        raise ValueError("Invalid .ico file: header too short")
    _res, kind, count = struct.unpack_from("<HHH", ico_bytes, 0)
    if kind != 1 or count == 0:
        raise ValueError("Invalid .ico file: expected icon resource header")
    out: list[tuple[int, int, int, int, int, int, bytes]] = []
    for i in range(count):
        base = 6 + i * 16
        if base + 16 > len(ico_bytes):
            raise ValueError("Invalid .ico file: truncated directory entry")
        w, h, colors, reserved, planes, bpp, size, offset = struct.unpack_from(
            "<BBBBHHII", ico_bytes, base
        )
        if offset + size > len(ico_bytes):
            raise ValueError("Invalid .ico file: truncated image payload")
        out.append(
            (w, h, colors, reserved, planes or 1, bpp or 32, ico_bytes[offset : offset + size])
        )
    return out


def emit_rsrc_icon_section(em: AsmEmitter, ico_bytes: bytes) -> None:
    """Emit a self-contained PE64 `.rsrc` section with RT_ICON (3) and RT_GROUP_ICON (14, ID=1)."""
    entries = parse_ico_entries(ico_bytes)
    n = len(entries)
    with em.in_section("rsrc"):
        em.blank()
        em.directive("section '.rsrc' resource data readable")
        em.raw_line("_rsrc_root:")
        with em.indented():
            # Root dir: 2 ID entries sorted ascending (RT_ICON=3, RT_GROUP_ICON=14)
            em.emit("dd", "0, 0, 0")
            em.emit("dw", "0, 2")
            em.emit("dd", "3, 80000000h + (_rsrc_type_icon - _rsrc_root)")
            em.emit("dd", "14, 80000000h + (_rsrc_type_grp - _rsrc_root)")

        em.raw_line("_rsrc_type_icon:")
        with em.indented():
            em.emit("dd", "0, 0, 0")
            em.emit("dw", f"0, {n}")
            for i in range(1, n + 1):
                em.emit("dd", f"{i}, 80000000h + (_rsrc_lang_icon_{i} - _rsrc_root)")

        em.raw_line("_rsrc_type_grp:")
        with em.indented():
            em.emit("dd", "0, 0, 0")
            em.emit("dw", "0, 1")
            em.emit("dd", "1, 80000000h + (_rsrc_lang_grp - _rsrc_root)")

        for i in range(1, n + 1):
            em.raw_line(f"_rsrc_lang_icon_{i}:")
            with em.indented():
                em.emit("dd", "0, 0, 0")
                em.emit("dw", "0, 1")
                em.emit("dd", f"0, _rsrc_de_icon_{i} - _rsrc_root")

        em.raw_line("_rsrc_lang_grp:")
        with em.indented():
            em.emit("dd", "0, 0, 0")
            em.emit("dw", "0, 1")
            em.emit("dd", "0, _rsrc_de_grp - _rsrc_root")

        for i, ent in enumerate(entries, start=1):
            em.raw_line(f"_rsrc_de_icon_{i}:")
            with em.indented():
                em.emit("dd", f"RVA _rsrc_data_icon_{i}, {len(ent[6])}, 0, 0")

        grp_bytes = bytearray(struct.pack("<HHH", 0, 1, n))
        for i, (w, h, colors, reserved, planes, bpp, payload) in enumerate(entries, start=1):
            grp_bytes.extend(
                struct.pack("<BBBBHHIH", w, h, colors, reserved, planes, bpp, len(payload), i)
            )
        em.raw_line("_rsrc_de_grp:")
        with em.indented():
            em.emit("dd", f"RVA _rsrc_data_grp, {len(grp_bytes)}, 0, 0")

        em.raw_line("align 4")
        em.data_bytes("_rsrc_data_grp", bytes(grp_bytes), null_terminated=False)
        for i, ent in enumerate(entries, start=1):
            em.raw_line("align 4")
            em.data_bytes(f"_rsrc_data_icon_{i}", ent[6], null_terminated=False)
