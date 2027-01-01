"""Pure-FASM `pygame.image` facade (`tostring` / `tobytes`)."""

from __future__ import annotations

from _pyfasmc_native import bytes_from_list

from ._core import Surface


def tostring(surf: Surface, fmt: str = "RGBA") -> bytes:
    """Serialize a `Surface` into raw `RGB`, `RGBA`, or `BGRA` byte order."""
    up: str = fmt.upper()
    out: list[int] = []
    y: int = 0
    while y < surf.height:
        x: int = 0
        while x < surf.width:
            r, g, b, a = surf.get_at_rgba(x, y)
            if up == "RGB":
                out.append(r)
                out.append(g)
                out.append(b)
            elif up == "BGRA":
                out.append(b)
                out.append(g)
                out.append(r)
                out.append(a)
            else:
                out.append(r)
                out.append(g)
                out.append(b)
                out.append(a)
            x += 1
        y += 1
    return bytes_from_list(out)


def tobytes(surf: Surface, fmt: str = "RGBA") -> bytes:
    return tostring(surf, fmt)
