from __future__ import annotations

import functools
import traceback
from collections.abc import Callable
from typing import Any

import httpx2

from . import _models as models


class SandcoveryError(Exception):
    __module__ = "sandcovery._client"

    def __init__(
        self, status: int, body: models.ApiError | None, message: str, text: str
    ) -> None:
        super().__init__(message)
        self.status = status
        self.body = body
        self.code = body.error if body is not None else f"http_{status}"
        self.text = text

    def __reduce__(
        self,
    ) -> tuple[
        type[SandcoveryError],
        tuple[int, models.ApiError | None, str, str],
        dict[str, Any],
    ]:
        return type(self), (self.status, self.body, str(self), self.text), self.__dict__


def _swept[**P, R](run: Callable[P, R]) -> Callable[P, R]:
    @functools.wraps(run)
    def swept(*args: P.args, **kwargs: P.kwargs) -> R:
        try:
            return run(*args, **kwargs)
        except Exception as error:
            traceback.clear_frames(error.__traceback__)
            raise
        finally:
            del args, kwargs

    return swept


def _checked[**P, R](build: Callable[P, R]) -> Callable[P, R]:
    @functools.wraps(build)
    def checked(*args: P.args, **kwargs: P.kwargs) -> R:
        try:
            return _swept(build)(*args, **kwargs)
        except ValueError as error:
            body = models.InvalidRequestError(
                error="invalid_request", message=str(error)
            )
            raise SandcoveryError(
                httpx2.codes.BAD_REQUEST.value,
                body,
                body.message,
                body.model_dump_json(),
            ) from error

    return checked
