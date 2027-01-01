"""Pure-FASM Win32/GDI32 pygame demo (compiled via pyfasmc + sdk/include/pygame_win64.inc)."""

from __future__ import annotations

import pygame


def main() -> None:
    win: pygame.Window = pygame.set_mode(640, 480, "pyfasmc pure FASM pygame demo")
    bx: int = 120
    by: int = 100
    vx: int = 4
    vy: int = 3
    rad: int = 24
    while win.poll_events():
        if pygame.key_down(pygame.K_ESCAPE):
            break
        win.surface.fill(18, 22, 32)
        win.surface.rect(40, 40, 560, 400, 32, 42, 60)
        win.surface.line(40, 40, 600, 440, 80, 120, 180)
        win.surface.circle(bx, by, rad, 244, 128, 36)
        win.flip()
        bx += vx
        by += vy
        if bx - rad < 40 or bx + rad > 600:
            vx = -vx
        if by - rad < 40 or by + rad > 440:
            vy = -vy
        pygame.delay(16)
    win.close()


if __name__ == "__main__":
    main()
