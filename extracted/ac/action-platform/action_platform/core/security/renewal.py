"""A code host token that expires while a long operation holds it: within `renewing`, a request the host refuses with 401 is sent once more with the token `renew` answers, and every later one carries it."""

from __future__ import annotations

import threading
import urllib.request
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from contextvars import ContextVar

from action_platform.runtime.logging import logger

Renew = Callable[[str], str | None]
HEADER = "Authorization"


class Renewal:
    """The tokens one operation was handed, oldest first; only a request that carries one of them is ever changed."""

    def __init__(self, token: str, renew: Renew) -> None:
        self.tokens = [token]
        self.renew = renew
        self.over = False
        self.lock = threading.Lock()

    def current(self, token: str) -> str:
        return self.tokens[-1] if token in self.tokens else token

    def after(self, refused: str) -> str | None:
        """The token that takes the place of `refused`; None when it is not one of these or none newer exists."""
        with self.lock:
            return self._after(refused)

    def _after(self, refused: str) -> str | None:
        if refused not in self.tokens:
            return None

        if refused != self.tokens[-1]:
            return self.tokens[-1]

        if self.over:
            return None

        try:
            found = self.renew(refused)
        except Exception as e:
            logger.warning(
                "the code host token could not be renewed: %s",
                type(e).__name__,
            )

            return None

        if not found or found in self.tokens:
            self.over = True

            return None

        self.tokens.append(found)
        logger.info("the code host token expired; renewed")

        return found


_renewal: ContextVar[Renewal | None] = ContextVar(
    "action_platform_token_renewal", default=None
)


@contextmanager
def renewing(token: str | None, renew: Renew) -> Iterator[None]:
    if not token:
        yield
        return

    held = _renewal.set(Renewal(token, renew))

    try:
        yield
    finally:
        _renewal.reset(held)


def current(token: str) -> str:
    """The token to use now where `token` was handed out."""
    renewal = _renewal.get()

    return renewal.current(token) if renewal else token


def sign(request: urllib.request.Request) -> None:
    """Put the renewed token in a request that still carries an older one."""
    scheme, _, token = (request.get_header(HEADER) or "").partition(" ")

    if token and (newest := current(token)) != token:
        request.add_header(HEADER, f"{scheme} {newest}")


def renewed(request: urllib.request.Request) -> bool:
    """The host refused `request`: True when it now carries a newer token and is worth sending again."""
    renewal = _renewal.get()

    if renewal is None:
        return False

    scheme, _, token = (request.get_header(HEADER) or "").partition(" ")
    newer = renewal.after(token)

    if newer is None:
        return False

    request.add_header(HEADER, f"{scheme} {newer}")

    return True
