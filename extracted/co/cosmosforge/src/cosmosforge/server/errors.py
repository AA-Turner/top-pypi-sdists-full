"""Translate domain failures at the HTTP boundary without changing their details."""

from contextlib import contextmanager
from fastapi import HTTPException


@contextmanager
def translate(errors=ValueError, status=422, detail=None):
    try:
        yield
    except errors as exc:
        raise HTTPException(status, detail=str(exc) if detail is None else detail) from exc
