from dataclasses import dataclass
from typing import Generic, Literal, Sequence, TypeVar

Role = Literal["system", "user", "assistant"]


@dataclass(frozen=True, slots=True)
class TextPart:
    text: str


@dataclass(frozen=True, slots=True)
class ImageURLPart:
    url: str


ContentPart = TextPart | ImageURLPart
Content = str | Sequence[ContentPart]


@dataclass(frozen=True, slots=True)
class ChatMessage:
    role: Role
    content: Content


T = TypeVar("T")


@dataclass(frozen=True, slots=True)
class ChatParseResult(Generic[T]):
    parsed: T
    total_tokens: int
