"""Pure-FASM `pygame.event` facade reading the active window's ring buffer."""

from __future__ import annotations

from _pyfasmc_native import pg_active_hwnd, pg_ev_arg, pg_ev_next, pg_poll_events

from ._core import (
    CHAR_EV,
    KEYDOWN,
    KEYUP,
    MOUSEBUTTONDOWN,
    MOUSEBUTTONUP,
    MOUSEMOTION,
    MOUSEWHEEL,
    VIDEORESIZE,
    Event,
    _current_mods,
    chr_utf8,
)

_posted_events: list[Event] = []
_has_last_mouse: bool = False
_last_mouse_x: int = 0
_last_mouse_y: int = 0


def post(ev: Event) -> None:
    _posted_events.append(ev)


def get() -> list[Event]:
    global _has_last_mouse, _last_mouse_x, _last_mouse_y
    hwnd: int = pg_active_hwnd()
    if hwnd != 0:
        pg_poll_events(hwnd)
    out: list[Event] = []
    if len(_posted_events) > 0:
        for pev in _posted_events:
            out.append(pev)
        _posted_events.clear()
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
            mx: int = pg_ev_arg(1)
            my: int = pg_ev_arg(2)
            dx: int = 0
            dy: int = 0
            if _has_last_mouse:
                dx = mx - _last_mouse_x
                dy = my - _last_mouse_y
            _has_last_mouse = True
            _last_mouse_x = mx
            _last_mouse_y = my
            out.append(Event(et, 0, mx, my, 0, 0, 0, 0, "", (dx, dy)))
        elif et == MOUSEWHEEL:
            out.append(Event(et, 0, pg_ev_arg(2), pg_ev_arg(3), pg_ev_arg(1)))
        elif et == VIDEORESIZE:
            out.append(Event(et, 0, 0, 0, 0, pg_ev_arg(1), pg_ev_arg(2)))
        else:
            out.append(Event(et, 0, 0, 0, 0))
    return out
