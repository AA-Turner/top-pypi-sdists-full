"""Shared pure-FASM pygame core types, constants, and framebuffer primitives."""

from __future__ import annotations

from _pyfasmc_native import (
    bytes_from_list,
    pg_blit,
    pg_close_window,
    pg_delay,
    pg_draw_circle,
    pg_draw_circle_ex,
    pg_draw_line,
    pg_draw_rect,
    pg_draw_rect_ex,
    pg_ev_arg,
    pg_ev_next,
    pg_fill,
    pg_flip,
    pg_get_pixel,
    pg_key_down,
    pg_mouse_buttons,
    pg_mouse_x,
    pg_mouse_y,
    pg_open_window,
    pg_play_wav_mem,
    pg_poll_events,
    pg_render_text,
    pg_set_active_window,
    pg_set_caption,
    pg_set_cursor_visible,
    pg_set_pixel,
    pg_surf_free,
    pg_surf_height,
    pg_surf_new,
    pg_surf_width,
    pg_ticks,
    time_monotonic,
)

# Flags and event type constants (matching pygame values).
BLEND_ADD: int = 1
BLEND_RGB_ADD: int = 1
BLEND_RGBA_SUB: int = 2
BLEND_RGBA_MULT: int = 3
BLEND_RGBA_MIN: int = 4
RESIZABLE: int = 16
SRCALPHA: int = 65536
DOUBLEBUF: int = 1073741824
FULLSCREEN: int = 2147483648
SCALED: int = 512
KMOD_SHIFT: int = 3
KMOD_CTRL: int = 192
KMOD_ALT: int = 768
KMOD_META: int = 3072
QUIT: int = 256
KEYDOWN: int = 768
KEYUP: int = 769
MOUSEMOTION: int = 1024
MOUSEBUTTONDOWN: int = 1025
MOUSEBUTTONUP: int = 1026
CHAR_EV: int = 1027
MOUSEWHEEL: int = 1028
VIDEORESIZE: int = 32769

# Common Win32 virtual-key codes.
K_BACKSPACE: int = 8
K_TAB: int = 9
K_RETURN: int = 13
K_KP_ENTER: int = 13
K_SHIFT: int = 16
K_ESCAPE: int = 27
K_SPACE: int = 32
K_PAGEUP: int = 33
K_PAGEDOWN: int = 34
K_END: int = 35
K_HOME: int = 36
K_LEFT: int = 37
K_UP: int = 38
K_RIGHT: int = 39
K_DOWN: int = 40
K_DELETE: int = 46
K_0: int = 48
K_1: int = 49
K_2: int = 50
K_3: int = 51
K_4: int = 52
K_5: int = 53
K_6: int = 54
K_7: int = 55
K_8: int = 56
K_9: int = 57
K_a: int = 65
K_b: int = 66
K_c: int = 67
K_d: int = 68
K_e: int = 69
K_f: int = 70
K_g: int = 71
K_h: int = 72
K_i: int = 73
K_j: int = 74
K_k: int = 75
K_l: int = 76
K_m: int = 77
K_n: int = 78
K_o: int = 79
K_p: int = 80
K_q: int = 81
K_r: int = 82
K_s: int = 83
K_t: int = 84
K_u: int = 85
K_v: int = 86
K_w: int = 87
K_x: int = 88
K_y: int = 89
K_z: int = 90
K_KP0: int = 96
K_KP1: int = 97
K_KP2: int = 98
K_KP3: int = 99
K_KP4: int = 100
K_KP5: int = 101
K_KP6: int = 102
K_KP7: int = 103
K_KP8: int = 104
K_KP9: int = 105
K_KP_PLUS: int = 107
K_KP_MINUS: int = 109
K_F1: int = 112
K_F2: int = 113
K_F3: int = 114
K_F4: int = 115
K_F5: int = 116
K_F6: int = 117
K_F7: int = 118
K_F8: int = 119
K_F9: int = 120
K_F10: int = 121
K_F11: int = 122
K_F12: int = 123
K_LSHIFT: int = 160
K_RSHIFT: int = 161
K_LCTRL: int = 162
K_RCTRL: int = 163
K_LALT: int = 164
K_RALT: int = 165
K_EQUALS: int = 187
K_PLUS: int = 187
K_MINUS: int = 189
K_SLASH: int = 191


class error:
    """Compatibility exception type matching `pygame.error`."""


def _rgb_to_bgra(r: int, g: int, b: int) -> int:
    cr: int = r & 255
    cg: int = g & 255
    cb: int = b & 255
    return cb | (cg << 8) | (cr << 16) | (255 << 24)


def _rgba_to_bgra(r: int, g: int, b: int, a: int) -> int:
    cr: int = r & 255
    cg: int = g & 255
    cb: int = b & 255
    ca: int = a & 255
    return cb | (cg << 8) | (cr << 16) | (ca << 24)


class Rect:
    """Axis-aligned integer rectangle."""

    x: int
    y: int
    w: int
    h: int

    def __init__(self, x: int, y: int, w: int, h: int) -> None:
        self.x = x
        self.y = y
        self.w = w
        self.h = h

    @property
    def width(self) -> int:
        return self.w

    @property
    def height(self) -> int:
        return self.h

    @property
    def center(self) -> tuple[int, int]:
        return self.x + self.w // 2, self.y + self.h // 2

    @property
    def topleft(self) -> tuple[int, int]:
        return self.x, self.y

    @property
    def topright(self) -> tuple[int, int]:
        return self.x + self.w, self.y

    @property
    def bottomleft(self) -> tuple[int, int]:
        return self.x, self.y + self.h

    @property
    def bottomright(self) -> tuple[int, int]:
        return self.x + self.w, self.y + self.h

    @property
    def size(self) -> tuple[int, int]:
        return self.w, self.h

    @property
    def midtop(self) -> tuple[int, int]:
        return self.x + self.w // 2, self.y

    @property
    def midbottom(self) -> tuple[int, int]:
        return self.x + self.w // 2, self.y + self.h

    @property
    def midleft(self) -> tuple[int, int]:
        return self.x, self.y + self.h // 2

    @property
    def midright(self) -> tuple[int, int]:
        return self.x + self.w, self.y + self.h // 2

    def copy(self) -> Rect:
        return Rect(self.x, self.y, self.w, self.h)

    def left(self) -> int:
        return self.x

    def top(self) -> int:
        return self.y

    def right(self) -> int:
        return self.x + self.w

    def bottom(self) -> int:
        return self.y + self.h

    def centerx(self) -> int:
        return self.x + self.w // 2

    def centery(self) -> int:
        return self.y + self.h // 2

    def collidepoint(self, px: int, py: int) -> bool:
        return self.x <= px < self.x + self.w and self.y <= py < self.y + self.h

    def collidepoint_pos(self, pos: tuple[int, int]) -> bool:
        return self.collidepoint(pos[0], pos[1])

    def colliderect(self, other: Rect) -> bool:
        return (
            self.x < other.x + other.w
            and self.x + self.w > other.x
            and self.y < other.y + other.h
            and self.y + self.h > other.y
        )

    def clipline(
        self, p1: tuple[float, float], p2: tuple[float, float]
    ) -> list[tuple[int, int]]:
        x0: float = p1[0]
        y0: float = p1[1]
        x1: float = p2[0]
        y1: float = p2[1]
        dx: float = x1 - x0
        dy: float = y1 - y0
        t0: float = 0.0
        t1: float = 1.0
        xmin: float = float(self.x)
        xmax: float = float(self.x + self.w)
        ymin: float = float(self.y)
        ymax: float = float(self.y + self.h)
        edges_p: list[float] = [-dx, dx, -dy, dy]
        edges_q: list[float] = [x0 - xmin, xmax - x0, y0 - ymin, ymax - y0]
        for i in range(4):
            p: float = edges_p[i]
            q: float = edges_q[i]
            if p == 0.0:
                if q < 0.0:
                    return []
            else:
                r: float = q / p
                if p < 0.0:
                    if r > t1:
                        return []
                    if r > t0:
                        t0 = r
                else:
                    if r < t0:
                        return []
                    if r < t1:
                        t1 = r
        return [
            (int(x0 + t0 * dx), int(y0 + t0 * dy)),
            (int(x0 + t1 * dx), int(y0 + t1 * dy)),
        ]

    def inflate(self, dx: int, dy: int) -> Rect:
        return Rect(self.x - dx // 2, self.y - dy // 2, self.w + dx, self.h + dy)

    def inflate_ip(self, dx: int, dy: int) -> None:
        self.x -= dx // 2
        self.y -= dy // 2
        self.w += dx
        self.h += dy

    def move(self, dx: int, dy: int) -> Rect:
        return Rect(self.x + dx, self.y + dy, self.w, self.h)

    def move_ip(self, dx: int, dy: int) -> None:
        self.x += dx
        self.y += dy

    def clip(self, other: Rect) -> Rect:
        x0: int = self.x if self.x >= other.x else other.x
        y0: int = self.y if self.y >= other.y else other.y
        sx1: int = self.x + self.w
        ox1: int = other.x + other.w
        x1: int = sx1 if sx1 <= ox1 else ox1
        sy1: int = self.y + self.h
        oy1: int = other.y + other.h
        y1: int = sy1 if sy1 <= oy1 else oy1
        if x1 <= x0 or y1 <= y0:
            return Rect(x0, y0, 0, 0)
        return Rect(x0, y0, x1 - x0, y1 - y0)

    def clip_ip(self, other: Rect) -> None:
        c: Rect = self.clip(other)
        self.x = c.x
        self.y = c.y
        self.w = c.w
        self.h = c.h

    def contains(self, other: Rect) -> bool:
        return (
            other.x >= self.x
            and other.y >= self.y
            and other.x + other.w <= self.x + self.w
            and other.y + other.h <= self.y + self.h
        )

    def union(self, other: Rect) -> Rect:
        x0: int = self.x if self.x <= other.x else other.x
        y0: int = self.y if self.y <= other.y else other.y
        sx1: int = self.x + self.w
        ox1: int = other.x + other.w
        x1: int = sx1 if sx1 >= ox1 else ox1
        sy1: int = self.y + self.h
        oy1: int = other.y + other.h
        y1: int = sy1 if sy1 >= oy1 else oy1
        return Rect(x0, y0, x1 - x0, y1 - y0)

    def union_ip(self, other: Rect) -> None:
        u: Rect = self.union(other)
        self.x = u.x
        self.y = u.y
        self.w = u.w
        self.h = u.h

    def clamp(self, other: Rect) -> Rect:
        nx: int = self.x
        ny: int = self.y
        if self.w >= other.w:
            nx = other.x + (other.w - self.w) // 2
        elif nx < other.x:
            nx = other.x
        elif nx + self.w > other.x + other.w:
            nx = other.x + other.w - self.w
        if self.h >= other.h:
            ny = other.y + (other.h - self.h) // 2
        elif ny < other.y:
            ny = other.y
        elif ny + self.h > other.y + other.h:
            ny = other.y + other.h - self.h
        return Rect(nx, ny, self.w, self.h)

    def clamp_ip(self, other: Rect) -> None:
        c: Rect = self.clamp(other)
        self.x = c.x
        self.y = c.y
        self.w = c.w
        self.h = c.h


def rect_from_rect(other: Rect) -> Rect:
    return Rect(other.x, other.y, other.w, other.h)


def rect_from_tuple(t: tuple[int, int, int, int]) -> Rect:
    return Rect(t[0], t[1], t[2], t[3])


class Event:
    """Decoded Win32 window event."""

    type: int
    key: int
    x: int
    y: int
    button: int
    w: int
    h: int
    mod: int
    unicode: str
    rel: tuple[int, int]

    def __init__(
        self,
        ev_type: int,
        key: int = 0,
        x: int = 0,
        y: int = 0,
        button: int = 0,
        w: int = 0,
        h: int = 0,
        mod: int = 0,
        unicode: str = "",
        rel: tuple[int, int] = (0, 0),
    ) -> None:
        self.type = ev_type
        self.key = key
        self.x = x
        self.y = y
        self.button = button
        self.w = w
        self.h = h
        self.mod = mod
        self.unicode = unicode
        self.rel = rel

    @property
    def pos(self) -> tuple[int, int]:
        return self.x, self.y


def _current_mods() -> int:
    mods: int = 0
    if pg_key_down(K_LSHIFT) or pg_key_down(K_RSHIFT) or pg_key_down(K_SHIFT):
        mods = mods | KMOD_SHIFT
    if pg_key_down(K_LCTRL) or pg_key_down(K_RCTRL):
        mods = mods | KMOD_CTRL
    if pg_key_down(K_LALT) or pg_key_down(K_RALT):
        mods = mods | KMOD_ALT
    return mods


class Surface:
    """32-bit BGRA top-down software framebuffer with alpha blending support."""

    handle: int
    width: int
    height: int
    alpha: int
    _has_clip: bool
    _clip_x: int
    _clip_y: int
    _clip_w: int
    _clip_h: int

    def __init__(self, width: int, height: int) -> None:
        self.handle = pg_surf_new(width, height)
        self.width = width
        self.height = height
        self.alpha = 255
        self._has_clip = False
        self._clip_x = 0
        self._clip_y = 0
        self._clip_w = width
        self._clip_h = height

    def set_clip(self, rect: Rect | None) -> None:
        if rect is None:
            self._has_clip = False
            self._clip_x = 0
            self._clip_y = 0
            self._clip_w = self.width
            self._clip_h = self.height
            return
        self._has_clip = True
        self._clip_x = rect.x
        self._clip_y = rect.y
        self._clip_w = rect.w
        self._clip_h = rect.h

    def get_clip(self) -> Rect:
        if not self._has_clip:
            return Rect(0, 0, self.width, self.height)
        return Rect(self._clip_x, self._clip_y, self._clip_w, self._clip_h)

    def set_alpha(self, a: int) -> None:
        if a < 0:
            self.alpha = 0
        elif a > 255:
            self.alpha = 255
        else:
            self.alpha = a

    def fill(self, r: int, g: int, b: int) -> None:
        pg_fill(self.handle, _rgb_to_bgra(r, g, b))

    def fill_rgba(self, r: int, g: int, b: int, a: int) -> None:
        pg_fill(self.handle, _rgba_to_bgra(r, g, b, a))

    def fill_rgb(self, color: tuple[int, int, int]) -> None:
        pg_fill(self.handle, _rgb_to_bgra(color[0], color[1], color[2]))

    def fill_color_rgba(self, color: tuple[int, int, int, int]) -> None:
        pg_fill(self.handle, _rgba_to_bgra(color[0], color[1], color[2], color[3]))

    def fill_color_rgba_flags(
        self, color: tuple[int, int, int, int], special_flags: int
    ) -> None:
        if special_flags == 0:
            self.fill_color_rgba(color)
            return
        cr: int = color[0]
        cg: int = color[1]
        cb: int = color[2]
        ca: int = color[3]
        y: int = 0
        while y < self.height:
            x: int = 0
            while x < self.width:
                px: int = pg_get_pixel(self.handle, x, y)
                pb: int = px & 255
                pg: int = (px >> 8) & 255
                pr: int = (px >> 16) & 255
                pa: int = (px >> 24) & 255
                nr: int = pr
                ng: int = pg
                nb: int = pb
                na: int = pa
                if special_flags == BLEND_RGB_ADD:
                    nr = pr + cr
                    if nr > 255:
                        nr = 255
                    ng = pg + cg
                    if ng > 255:
                        ng = 255
                    nb = pb + cb
                    if nb > 255:
                        nb = 255
                elif special_flags == BLEND_RGBA_SUB:
                    nr = pr - cr
                    if nr < 0:
                        nr = 0
                    ng = pg - cg
                    if ng < 0:
                        ng = 0
                    nb = pb - cb
                    if nb < 0:
                        nb = 0
                    na = pa - ca
                    if na < 0:
                        na = 0
                elif special_flags == BLEND_RGBA_MULT:
                    nr = (pr * cr) // 255
                    ng = (pg * cg) // 255
                    nb = (pb * cb) // 255
                    na = (pa * ca) // 255
                elif special_flags == BLEND_RGBA_MIN:
                    nr = pr if pr < cr else cr
                    ng = pg if pg < cg else cg
                    nb = pb if pb < cb else cb
                    na = pa if pa < ca else ca
                pg_set_pixel(self.handle, x, y, _rgba_to_bgra(nr, ng, nb, na))
                x += 1
            y += 1

    def convert(self) -> Surface:
        return self

    def get_width(self) -> int:
        return self.width

    def get_height(self) -> int:
        return self.height

    def get_size(self) -> tuple[int, int]:
        return self.width, self.height

    def set_at(self, x: int, y: int, r: int, g: int, b: int) -> None:
        if self._has_clip and (
            x < self._clip_x
            or y < self._clip_y
            or x >= self._clip_x + self._clip_w
            or y >= self._clip_y + self._clip_h
        ):
            return
        pg_set_pixel(self.handle, x, y, _rgb_to_bgra(r, g, b))

    def set_at_rgba(self, x: int, y: int, r: int, g: int, b: int, a: int) -> None:
        if self._has_clip and (
            x < self._clip_x
            or y < self._clip_y
            or x >= self._clip_x + self._clip_w
            or y >= self._clip_y + self._clip_h
        ):
            return
        pg_set_pixel(self.handle, x, y, _rgba_to_bgra(r, g, b, a))

    def get_at(self, x: int, y: int) -> tuple[int, int, int]:
        px: int = pg_get_pixel(self.handle, x, y)
        return (px >> 16) & 255, (px >> 8) & 255, px & 255

    def get_at_rgba(self, x: int, y: int) -> tuple[int, int, int, int]:
        px: int = pg_get_pixel(self.handle, x, y)
        return (px >> 16) & 255, (px >> 8) & 255, px & 255, (px >> 24) & 255

    def blit(self, src: Surface, dx: int, dy: int) -> None:
        if not self._has_clip:
            pg_blit(self.handle, src.handle, dx, dy, src.alpha)
            return
        ix0: int = dx if dx > self._clip_x else self._clip_x
        iy0: int = dy if dy > self._clip_y else self._clip_y
        sx_end: int = dx + src.width
        sy_end: int = dy + src.height
        cx_end: int = self._clip_x + self._clip_w
        cy_end: int = self._clip_y + self._clip_h
        ix1: int = sx_end if sx_end < cx_end else cx_end
        iy1: int = sy_end if sy_end < cy_end else cy_end
        if ix1 <= ix0 or iy1 <= iy0:
            return
        if ix0 == dx and iy0 == dy and ix1 == sx_end and iy1 == sy_end:
            pg_blit(self.handle, src.handle, dx, dy, src.alpha)
            return
        cw: int = ix1 - ix0
        ch: int = iy1 - iy0
        off_x: int = ix0 - dx
        off_y: int = iy0 - dy
        tmp_h: int = pg_surf_new(cw, ch)
        yy: int = 0
        while yy < ch:
            xx: int = 0
            while xx < cw:
                pg_set_pixel(tmp_h, xx, yy, pg_get_pixel(src.handle, off_x + xx, off_y + yy))
                xx += 1
            yy += 1
        pg_blit(self.handle, tmp_h, ix0, iy0, src.alpha)
        pg_surf_free(tmp_h)

    def blit_pos(self, src: Surface, pos: tuple[int, int]) -> None:
        self.blit(src, pos[0], pos[1])

    def blit_rect(self, src: Surface, r: Rect) -> None:
        self.blit(src, r.x, r.y)

    def subsurface(self, rect: Rect) -> Surface:
        rx: int = rect.x
        ry: int = rect.y
        rw: int = rect.w
        rh: int = rect.h
        if rx < 0:
            rw += rx
            rx = 0
        if ry < 0:
            rh += ry
            ry = 0
        if rx + rw > self.width:
            rw = self.width - rx
        if ry + rh > self.height:
            rh = self.height - ry
        if rw < 1:
            rw = 1
        if rh < 1:
            rh = 1
        out: Surface = Surface(rw, rh)
        y: int = 0
        while y < rh:
            sy: int = ry + y
            if 0 <= sy < self.height:
                x: int = 0
                while x < rw:
                    sx: int = rx + x
                    if 0 <= sx < self.width:
                        pg_set_pixel(out.handle, x, y, pg_get_pixel(self.handle, sx, sy))
                    x += 1
            y += 1
        return out

    def blit_sub(self, src: Surface, dx: int, dy: int) -> None:
        w: int = src.width if src.width < self.width - dx else self.width - dx
        h: int = src.height if src.height < self.height - dy else self.height - dy
        y: int = 0
        while y < h:
            dy_i: int = dy + y
            if dy_i >= 0:
                x: int = 0
                while x < w:
                    dx_i: int = dx + x
                    if dx_i >= 0:
                        dr, dg, db, da = self.get_at_rgba(dx_i, dy_i)
                        sr, sg, sb, sa = src.get_at_rgba(x, y)
                        nr: int = dr - sr if dr > sr else 0
                        ng: int = dg - sg if dg > sg else 0
                        nb: int = db - sb if db > sb else 0
                        na: int = da - sa if da > sa else 0
                        self.set_at_rgba(dx_i, dy_i, nr, ng, nb, na)
                    x += 1
            y += 1

    def rect(self, x: int, y: int, w: int, h: int, r: int, g: int, b: int) -> None:
        if w <= 0 or h <= 0:
            return
        if self._has_clip:
            cx0: int = self._clip_x
            cy0: int = self._clip_y
            cx1: int = cx0 + self._clip_w
            cy1: int = cy0 + self._clip_h
            x0: int = x if x > cx0 else cx0
            y0: int = y if y > cy0 else cy0
            x1: int = x + w if x + w < cx1 else cx1
            y1: int = y + h if y + h < cy1 else cy1
            if x1 <= x0 or y1 <= y0:
                return
            pg_draw_rect(self.handle, x0, y0, x1 - x0, y1 - y0, _rgb_to_bgra(r, g, b))
            return
        pg_draw_rect(self.handle, x, y, w, h, _rgb_to_bgra(r, g, b))

    def rect_ex(
        self,
        x: int,
        y: int,
        w: int,
        h: int,
        r: int,
        g: int,
        b: int,
        a: int = 255,
        width: int = 0,
        border_radius: int = 0,
    ) -> None:
        if w <= 0 or h <= 0:
            return
        col: int = _rgba_to_bgra(r, g, b, a)
        if not self._has_clip:
            pg_draw_rect_ex(self.handle, x, y, w, h, col, width, border_radius)
            return
        cx0: int = self._clip_x
        cy0: int = self._clip_y
        cx1: int = cx0 + self._clip_w
        cy1: int = cy0 + self._clip_h
        if x >= cx1 or y >= cy1 or x + w <= cx0 or y + h <= cy0:
            return
        if x >= cx0 and y >= cy0 and x + w <= cx1 and y + h <= cy1:
            pg_draw_rect_ex(self.handle, x, y, w, h, col, width, border_radius)
            return
        if width == 0 and border_radius <= 0:
            rx0: int = x if x > cx0 else cx0
            ry0: int = y if y > cy0 else cy0
            rx1: int = x + w if x + w < cx1 else cx1
            ry1: int = y + h if y + h < cy1 else cy1
            if rx1 > rx0 and ry1 > ry0:
                pg_draw_rect_ex(self.handle, rx0, ry0, rx1 - rx0, ry1 - ry0, col, 0, 0)
            return
        if w <= 2048 and h <= 2048:
            tmp: Surface = Surface(w, h)
            pg_draw_rect_ex(tmp.handle, 0, 0, w, h, col, width, border_radius)
            self.blit(tmp, x, y)
            pg_surf_free(tmp.handle)

    def circle(self, cx: int, cy: int, rad: int, r: int, g: int, b: int) -> None:
        if self._has_clip and (
            cx + rad < self._clip_x
            or cy + rad < self._clip_y
            or cx - rad >= self._clip_x + self._clip_w
            or cy - rad >= self._clip_y + self._clip_h
        ):
            return
        pg_draw_circle(self.handle, cx, cy, rad, _rgb_to_bgra(r, g, b))

    def circle_ex(
        self,
        cx: int,
        cy: int,
        rad: int,
        r: int,
        g: int,
        b: int,
        a: int = 255,
        width: int = 0,
    ) -> None:
        if self._has_clip and (
            cx + rad < self._clip_x
            or cy + rad < self._clip_y
            or cx - rad >= self._clip_x + self._clip_w
            or cy - rad >= self._clip_y + self._clip_h
        ):
            return
        pg_draw_circle_ex(self.handle, cx, cy, rad, _rgba_to_bgra(r, g, b, a), width)

    def line(self, x0: int, y0: int, x1: int, y1: int, r: int, g: int, b: int) -> None:
        if self._has_clip:
            mnx: int = x0 if x0 < x1 else x1
            mxx: int = x0 if x0 > x1 else x1
            mny: int = y0 if y0 < y1 else y1
            mxy: int = y0 if y0 > y1 else y1
            if (
                mxx < self._clip_x
                or mxy < self._clip_y
                or mnx >= self._clip_x + self._clip_w
                or mny >= self._clip_y + self._clip_h
            ):
                return
        pg_draw_line(self.handle, x0, y0, x1, y1, _rgb_to_bgra(r, g, b))

    def lines(self, pts: list[tuple[int, int]], r: int, g: int, b: int) -> None:
        n: int = len(pts)
        i: int = 0
        while i + 1 < n:
            x0, y0 = pts[i]
            x1, y1 = pts[i + 1]
            self.line(x0, y0, x1, y1, r, g, b)
            i += 1

    def get_rect(self, x: int = 0, y: int = 0) -> Rect:
        return Rect(x, y, self.width, self.height)

    def get_rect_center(self, center: tuple[int, int]) -> Rect:
        cx, cy = center
        return Rect(cx - self.width // 2, cy - self.height // 2, self.width, self.height)

    def get_rect_midbottom(self, midbottom: tuple[int, int]) -> Rect:
        mx, by = midbottom
        return Rect(mx - self.width // 2, by - self.height, self.width, self.height)

    def get_rect_right_centery(self, right: int, centery: int) -> Rect:
        return Rect(right - self.width, centery - self.height // 2, self.width, self.height)

    def copy(self) -> Surface:
        out: Surface = Surface(self.width, self.height)
        out.blit(self, 0, 0)
        return out


def create_surface_size(size: tuple[int, int], flags: int = 0) -> Surface:
    _unused: int = flags
    return Surface(size[0], size[1])


def _wrap_surface(handle: int, w: int, h: int) -> Surface:
    s: Surface = Surface(1, 1)
    pg_surf_free(s.handle)
    s.handle = handle
    s.width = w
    s.height = h
    s.alpha = 255
    return s


class Font:
    """Anti-aliased Unicode font renderer over Win32 GDI32 (supports Cyrillic & Latin)."""

    name: str
    size: int
    bold: bool
    italic: bool

    def __init__(self, name: str, size: int, bold: bool = False) -> None:
        self.name = name
        self.size = size
        self.bold = bold
        self.italic = False

    def set_bold(self, value: bool) -> None:
        self.bold = value

    def set_italic(self, value: bool) -> None:
        self.italic = value

    def get_height(self) -> int:
        return self.size + 4

    def get_linesize(self) -> int:
        return self.size + 6

    def render(self, text: str, r: int, g: int, b: int) -> Surface:
        col: int = _rgba_to_bgra(r, g, b, 255)
        h: int = pg_render_text(text, self.name, self.size, self.bold, col)
        return _wrap_surface(h, pg_surf_width(h), pg_surf_height(h))

    def render_rgb(self, text: str, antialias: bool, color: tuple[int, int, int]) -> Surface:
        _aa: bool = antialias
        return self.render(text, color[0], color[1], color[2])

    def size_of(self, text: str) -> tuple[int, int]:
        col: int = _rgba_to_bgra(255, 255, 255, 255)
        h: int = pg_render_text(text, self.name, self.size, self.bold, col)
        w: int = pg_surf_width(h)
        ht: int = pg_surf_height(h)
        pg_surf_free(h)
        return w, ht

    def metrics(self, text: str) -> list[tuple[int, int, int, int, int]]:
        out: list[tuple[int, int, int, int, int]] = []
        for ch in text:
            w, h = self.size_of(ch)
            out.append((0, w, 0, h, w))
        return out


class Clock:
    """High-resolution frame pacer using monotonic clock + Sleep."""

    last_ts: float

    def __init__(self) -> None:
        self.last_ts = time_monotonic()

    def tick(self, fps: int) -> float:
        now: float = time_monotonic()
        elapsed: float = now - self.last_ts
        if fps > 0:
            target: float = 1.0 / fps
            rem: float = target - elapsed
            if rem > 0.001:
                pg_delay(int(rem * 1000.0))
                now = time_monotonic()
                elapsed = now - self.last_ts
        self.last_ts = now
        return elapsed * 1000.0


class Window:
    """Native Win32/GDI32 display window paired with a software Surface."""

    hwnd: int
    surface: Surface

    def __init__(self, width: int, height: int, title: str = "pyfasmc pygame") -> None:
        self.surface = Surface(width, height)
        self.hwnd = pg_open_window(title, width, height)
        pg_set_active_window(self.hwnd, self.surface.handle)

    def get_width(self) -> int:
        return self.surface.width

    def get_height(self) -> int:
        return self.surface.height

    def get_size(self) -> tuple[int, int]:
        return self.surface.width, self.surface.height

    def set_caption(self, title: str) -> None:
        pg_set_caption(self.hwnd, title)

    def set_clip(self, rect: Rect | None) -> None:
        self.surface.set_clip(rect)

    def get_clip(self) -> Rect:
        return self.surface.get_clip()

    def flip(self) -> None:
        pg_flip(self.hwnd, self.surface.handle)

    def poll_events(self) -> bool:
        return pg_poll_events(self.hwnd)

    def get_events(self) -> list[Event]:
        pg_poll_events(self.hwnd)
        out: list[Event] = []
        while True:
            et: int = pg_ev_next()
            if et == 0:
                break
            if et in (KEYDOWN, KEYUP):
                out.append(Event(et, pg_ev_arg(1), 0, 0, 0, 0, 0, _current_mods(), ""))
            elif et == CHAR_EV:
                cp: int = pg_ev_arg(1)
                out.append(Event(et, cp, 0, 0, 0, 0, 0, _current_mods(), chr_utf8(cp)))
            elif et in (MOUSEBUTTONDOWN, MOUSEBUTTONUP):
                out.append(Event(et, 0, pg_ev_arg(1), pg_ev_arg(2), pg_ev_arg(3)))
            elif et == MOUSEMOTION:
                out.append(Event(et, 0, pg_ev_arg(1), pg_ev_arg(2), 0))
            elif et == MOUSEWHEEL:
                out.append(Event(et, 0, pg_ev_arg(2), pg_ev_arg(3), pg_ev_arg(1)))
            elif et == VIDEORESIZE:
                out.append(Event(et, 0, 0, 0, 0, pg_ev_arg(1), pg_ev_arg(2)))
            else:
                out.append(Event(et, 0, 0, 0, 0))
        return out

    def get_mouse_pos(self) -> tuple[int, int]:
        return pg_mouse_x(self.hwnd), pg_mouse_y(self.hwnd)

    def get_mouse_pressed(self) -> tuple[bool, bool, bool]:
        mask: int = pg_mouse_buttons()
        return (mask & 1) != 0, (mask & 2) != 0, (mask & 4) != 0

    def close(self) -> None:
        pg_close_window(self.hwnd)


def init() -> tuple[int, int]:
    return 0, 0


def quit() -> None:
    return


def create_surface(width: int, height: int) -> Surface:
    return Surface(width, height)


def set_mode(width: int, height: int, title: str = "pyfasmc pygame") -> Window:
    return Window(width, height, title)


def draw_rect(surf: Surface, x: int, y: int, w: int, h: int, r: int, g: int, b: int) -> None:
    surf.rect(x, y, w, h, r, g, b)


def draw_circle(surf: Surface, cx: int, cy: int, rad: int, r: int, g: int, b: int) -> None:
    surf.circle(cx, cy, rad, r, g, b)


def draw_line(surf: Surface, x0: int, y0: int, x1: int, y1: int, r: int, g: int, b: int) -> None:
    surf.line(x0, y0, x1, y1, r, g, b)


def key_down(vk: int) -> bool:
    return pg_key_down(vk)


def set_cursor_visible(visible: bool) -> None:
    pg_set_cursor_visible(visible)


def delay(ms: int) -> None:
    pg_delay(ms)


def get_ticks() -> int:
    return pg_ticks()


def _push_u16_le(out: list[int], val: int) -> None:
    out.append(val & 255)
    out.append((val >> 8) & 255)


def _push_u32_le(out: list[int], val: int) -> None:
    out.append(val & 255)
    out.append((val >> 8) & 255)
    out.append((val >> 16) & 255)
    out.append((val >> 24) & 255)


def build_wav_pcm16(pcm_bytes: bytes, sample_rate: int = 44100, channels: int = 1) -> bytes:
    """Wrap signed 16-bit LE PCM bytes in a 44-byte RIFF/WAVE header for WINMM PlaySoundA."""
    data_size: int = len(pcm_bytes)
    hdr: list[int] = [82, 73, 70, 70]  # "RIFF"
    _push_u32_le(hdr, 36 + data_size)
    hdr.append(87)
    hdr.append(65)
    hdr.append(86)
    hdr.append(69)  # "WAVE"
    hdr.append(102)
    hdr.append(109)
    hdr.append(116)
    hdr.append(32)  # "fmt "
    _push_u32_le(hdr, 16)
    _push_u16_le(hdr, 1)  # PCM
    _push_u16_le(hdr, channels)
    _push_u32_le(hdr, sample_rate)
    block_align: int = channels * 2
    _push_u32_le(hdr, sample_rate * block_align)
    _push_u16_le(hdr, block_align)
    _push_u16_le(hdr, 16)
    hdr.append(100)
    hdr.append(97)
    hdr.append(116)
    hdr.append(97)  # "data"
    _push_u32_le(hdr, data_size)
    return bytes_from_list(hdr) + pcm_bytes


def play_wav_mem(wav_bytes: bytes) -> None:
    pg_play_wav_mem(wav_bytes)


def chr_utf8(codepoint: int) -> str:
    """Encode a printable Unicode codepoint (ASCII, Cyrillic, math, BMP) into a UTF-8 str."""
    if codepoint < 32 or (127 <= codepoint <= 159) or codepoint > 65535:
        return ""
    if 55296 <= codepoint <= 57343:
        return ""
    if codepoint < 128:
        return bytes_from_list([codepoint]).decode("utf-8")
    if codepoint < 2048:
        b0: int = 192 | (codepoint >> 6)
        b1: int = 128 | (codepoint & 63)
        return bytes_from_list([b0, b1]).decode("utf-8")
    c0: int = 224 | (codepoint >> 12)
    c1: int = 128 | ((codepoint >> 6) & 63)
    c2: int = 128 | (codepoint & 63)
    return bytes_from_list([c0, c1, c2]).decode("utf-8")
