from __future__ import annotations

import json
from dataclasses import dataclass, field
from typing import Any, Generic, Literal, TypeVar

from pydantic import BaseModel, ConfigDict
from pydantic.alias_generators import to_camel

T = TypeVar("T")

Effect = Literal["read", "write", "delete"]
Retry = Literal["safe", "idempotent", "none"]


@dataclass(frozen=True)
class OpMeta:
    """One catalog operation: where it goes and which of its parameters ride in the path, query or body."""

    id: str
    method: str
    path: str
    path_params: tuple[str, ...] = ()
    query_params: tuple[str, ...] = ()
    body_params: tuple[str, ...] = ()
    effect: Effect = "read"
    retry: Retry = "none"
    held: bool = False
    long: bool = False
    paginated: bool = False
    header_params: tuple[tuple[str, str], ...] = ()
    raw_body_media: str | None = None
    raw_output: bool = False


@dataclass(frozen=True)
class Done(Generic[T]):
    """The write was applied; `value` is what it answered."""

    value: T
    status: Literal["done"] = field(default="done", init=False)


@dataclass(frozen=True)
class Held:
    """The write waits for a person. Stop and tell the user; call again once they have approved."""

    held: str
    url: str
    message: str
    kind: str | None = None
    summary: str | None = None
    status: Literal["held"] = field(default="held", init=False)


Result = Done[T] | Held


@dataclass(frozen=True)
class RequestOptions:
    """Per-call overrides."""

    timeout: float | None = None
    max_retries: int | None = None
    idempotency_key: str | None = None
    headers: dict[str, str] | None = None


class Model(BaseModel):
    """Base of every response model: camelCase on the wire, snake_case in Python, unknown fields kept."""

    model_config = ConfigDict(extra="allow", alias_generator=to_camel, populate_by_name=True)


@dataclass(frozen=True)
class Page(Generic[T]):
    items: list[T]
    cursor: str | None
    more: bool


@dataclass(frozen=True)
class SSEEvent:
    data: str
    event: str = "message"
    id: str | None = None

    def json(self) -> Any:
        return json.loads(self.data)


class WaitAnswer(Model):
    """The answer of `POST /api/waits`: `state` is `met`, `failed`, `pending` or `none`."""

    state: str
    detail: str
    condition: str
    value: Any = None
    baseline: list[Any] | None = None

    @property
    def met(self) -> bool:
        return self.state == "met"

    @property
    def failed(self) -> bool:
        return self.state == "failed"

    @property
    def pending(self) -> bool:
        return self.state == "pending"

    @property
    def none(self) -> bool:
        return self.state == "none"
