"""The sources of what people do on an Instagram account's content: comments on its publications and replies or
mentions in its stories."""
from __future__ import annotations

from typing import Annotated, List, Optional

from pydantic import AfterValidator, Field, model_validator

from .source_base import SourceBase
from ...utils.types.identifier import StrObjectId
from ...utils.types.source_types import SourceCheckerType, SourceType

MAX_WORDS = 10
MAX_PUBLIC_REPLIES = 5
#: Instagram's limit for the text of a private message, in UTF-8 bytes (not characters).
MAX_MESSAGE_BYTES = 1000


def _not_blank(value: str) -> str:
    if not value.strip():
        raise ValueError("El texto no puede estar vacío.")
    return value


def _fits_in_a_message(value: str) -> str:
    size = len(value.encode("utf-8"))
    if size > MAX_MESSAGE_BYTES:
        raise ValueError(f"El mensaje puede ocupar hasta {MAX_MESSAGE_BYTES} bytes (ocupa {size}).")
    return value


NotBlank = Annotated[str, AfterValidator(_not_blank)]
MessageText = Annotated[str, AfterValidator(_fits_in_a_message)]


class InstagramInteractionSource(SourceBase):
    account_id: StrObjectId = Field(description="The Instagram account the source belongs to")
    words: List[NotBlank] = Field(default_factory=list, max_length=MAX_WORDS,
                                  description="Empty = anything matches (`domain/sources/instagram_words.py`)")
    active: bool = Field(default=True)
    reply_message: Optional[MessageText] = Field(
        default=None, description="Fixed answer to the person. Excludes `chatty_ai_agent_config`.")

    @model_validator(mode="after")
    def one_who_answers(self):
        if self.reply_message and self.chatty_ai_agent_config:
            raise ValueError("Elegí un mensaje de respuesta o un agente de IA, no los dos.")
        return self


class InstagramCommentSource(InstagramInteractionSource):
    publication_id: Optional[str] = Field(default=None, description="None = all the account's publications")
    public_replies: List[NotBlank] = Field(default_factory=list, max_length=MAX_PUBLIC_REPLIES)
    private_message: Annotated[MessageText, AfterValidator(_not_blank)]
    source_checker: SourceCheckerType = Field(default=SourceCheckerType.INSTAGRAM_COMMENT)

    @property
    def default_category(self) -> str:
        return "Comentarios de Instagram"

    @property
    def type(self) -> SourceType:
        return SourceType.INSTAGRAM_COMMENT_SOURCE


class InstagramStorySource(InstagramInteractionSource):
    replies: bool = Field(default=True)
    mentions: bool = Field(default=True)
    source_checker: SourceCheckerType = Field(default=SourceCheckerType.INSTAGRAM_STORY)

    @property
    def default_category(self) -> str:
        return "Historias de Instagram"

    @property
    def type(self) -> SourceType:
        return SourceType.INSTAGRAM_STORY_SOURCE
