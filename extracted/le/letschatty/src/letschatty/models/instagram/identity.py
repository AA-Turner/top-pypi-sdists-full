"""Who a person is on Instagram (Instagram TDD D3): `Client.instagram`.

The IGSID is scoped to the business account that received the message, so the identity is the pair
(`account_id`, `igsid`), unique per company (`uniq_company_ig_account_igsid`). `username` is display only and
mutable: never a key.
"""
from datetime import datetime
from typing import Any, Dict, Optional

from datetime import timezone

from pydantic import BaseModel, ConfigDict, Field, field_validator

from ..utils.types.identifier import StrObjectId
from .exceptions import InstagramIdentitiesConflict


class InstagramIdentity(BaseModel):
    account_id: StrObjectId = Field(description="The Chatty Instagram account the person wrote to")
    igsid: str = Field(description="Instagram-scoped id of the person for that account")
    username: Optional[str] = Field(default=None, description="@username without the @. Display only")
    profile_fetched_at: Optional[datetime] = Field(default=None, description="Last time the profile was read")

    model_config = ConfigDict(frozen=True)

    @field_validator("profile_fetched_at")
    @classmethod
    def _utc(cls, value: Optional[datetime]) -> Optional[datetime]:
        """Mongo returns dates without a zone: they are UTC."""
        return value.replace(tzinfo=timezone.utc) if value is not None and value.tzinfo is None else value

    @staticmethod
    def merged(keep: Optional["InstagramIdentity"], drop: Optional["InstagramIdentity"]) -> Optional["InstagramIdentity"]:
        """The Instagram identity of two people being merged: the one that exists, or None if neither has one.
        Two DIFFERENT identities refuse the merge (`InstagramIdentitiesConflict`): keeping one would make the other
        person's Instagram chats answer to the wrong IGSID. The same (account, IGSID) on both is the same identity."""
        if keep is None or drop is None:
            return keep or drop
        if (keep.account_id, keep.igsid) != (drop.account_id, drop.igsid):
            raise InstagramIdentitiesConflict(
                details=f"{keep.account_id}/{keep.igsid} vs {drop.account_id}/{drop.igsid}")
        return keep

    def to_document(self) -> Dict[str, Any]:
        """As it goes to Mongo: dates as dates."""
        return self.model_dump()
