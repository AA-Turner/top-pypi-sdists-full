"""The two singleton sources of an Instagram account (Instagram TDD §4.1), one per (company, account):

- `InstagramOrganicSource`: a new Instagram chat that no ad, link or other source explains. The Instagram twin of
  `WhatsAppDefaultSource`.
- `InstagramBusinessEchoSource`: a chat the business started from the Instagram app (it is born from an echo, with
  no incoming message). The Instagram twin of `CoexistenceEchoSource`.
"""
from __future__ import annotations

from pydantic import Field

from .source_base import SourceBase
from ...utils.types.source_types import SourceCheckerType, SourceType


class InstagramOrganicSource(SourceBase):
    name: str = Field(default="Instagram orgánico", frozen=True)
    description: str = Field(
        default="Chat nuevo de Instagram que no se pudo atribuir a otra fuente de origen",
        frozen=True,
    )
    agent_email: str = Field(default="default_settings@letschatty.com", frozen=True)
    category: str = Field(default="Primer contacto (nuevo chat) sin fuente de origen", frozen=True)
    source_checker: SourceCheckerType = Field(default=SourceCheckerType.FIRST_CONTACT, frozen=True)

    @property
    def default_category(self) -> str:
        return "Primer contacto (nuevo chat) sin fuente de origen"

    @property
    def type(self) -> SourceType:
        return SourceType.INSTAGRAM_ORGANIC

    def __eq__(self, other: object) -> bool:
        """One per account: equal if they are of the same type and account."""
        return isinstance(other, InstagramOrganicSource) and other.account_id == self.account_id

    def __hash__(self) -> int:
        return hash((self.type, self.account_id))


class InstagramBusinessEchoSource(SourceBase):
    name: str = Field(default="Instagram, escribió el negocio", frozen=True)
    description: str = Field(
        default="Conversación que el negocio empezó desde la app de Instagram (eco), sin un mensaje entrante.",
        frozen=True,
    )
    category: str = Field(default="Iniciado por el dueño", frozen=True)
    source_checker: SourceCheckerType = Field(default=SourceCheckerType.COEXISTENCE_ECHO, frozen=True)

    @property
    def default_category(self) -> str:
        return "Iniciado por el dueño"

    @property
    def type(self) -> SourceType:
        return SourceType.INSTAGRAM_BUSINESS_ECHO

    def __eq__(self, other: object) -> bool:
        return isinstance(other, InstagramBusinessEchoSource) and other.account_id == self.account_id

    def __hash__(self) -> int:
        return hash((self.type, self.account_id))
