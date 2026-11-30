"""A company's Instagram account (Instagram TDD D2, D16, §5): one professional Instagram account with a stable
Chatty id. Its own aggregate (`instagram_accounts`), not a WhatsApp account: another life cycle (a token that is
renewed with Instagram Login) and another invariant (one LIVE account per `ig_id`, `uniq_live_ig_id`).

Two ways to connect it (D16), saved in `login_method`; nothing but the connectors and the renewal reads it:
- `unified`: Facebook Login for Business (`graph.facebook.com`), system-user token. Never renewed.
- `instagram_login`: Instagram Login (`graph.instagram.com`), a 60-day token renewed before it expires.

`token_version` goes up on every token write (connect, reconnect, renew), so a write can be conditional on the
version it read: a renewal never overwrites a reconnection that happened meanwhile (CB-IG-37).
"""
from datetime import datetime, timedelta
from enum import StrEnum
from typing import Any, Dict, Optional

from bson import ObjectId
from datetime import timezone

from pydantic import BaseModel, ConfigDict, Field, SecretStr, field_validator

from ..channels.capabilities import INSTAGRAM_CAPABILITIES, ChannelCapabilities
from ..channels.channel_of import instagram_channel_id
from ..utils.types.channel_types import Channel
from ..utils.types.identifier import StrObjectId
from ..whatsapp.time import utc_now

#: An Instagram Login token with less than this left is renewed (TDD §3.4).
RENEWAL_WINDOW = timedelta(days=10)


class InstagramLoginMethod(StrEnum):
    UNIFIED = "unified"
    INSTAGRAM_LOGIN = "instagram_login"


class InstagramAccountStatus(StrEnum):
    #: Created by the connect flow before the webhook subscription finished. Never sends.
    PENDING = "pending"
    CONNECTED = "connected"
    #: Kept for reading its chats. Never sends; a webhook for it answers 422.
    DISCONNECTED = "disconnected"


class StatusChange(BaseModel):
    """The fields a status change writes, and the preconditions for it to apply: the account must be live, and/or
    its token must still be at a given version (nobody reconnected it meanwhile)."""
    fields: Dict[str, Any]
    requires_live: bool
    requires_token_version: Optional[int] = None

    model_config = ConfigDict(frozen=True)

    def applies_to(self, account: "InstagramAccount") -> bool:
        if self.requires_live and not account.live:
            return False
        return self.requires_token_version is None or account.token_version == self.requires_token_version

    def conditions(self) -> Dict[str, Any]:
        """The same preconditions as a MongoDB filter, so the write is atomic with them."""
        conditions: Dict[str, Any] = {}
        if self.requires_live:
            conditions["live"] = True
        if self.requires_token_version is not None:
            conditions["token_version"] = self.requires_token_version
        return conditions


class InstagramAccount(BaseModel):
    id: StrObjectId = Field(default_factory=lambda: str(ObjectId()), alias="_id")
    company_id: StrObjectId
    name: str = Field(description="Shown to agents (e.g. «Tienda Norte IG»). Set by the user when connecting.")
    status: InstagramAccountStatus = InstagramAccountStatus.PENDING
    ig_id: str = Field(description="The professional account's Instagram id (`entry[].id` of the webhook)")
    live: bool = Field(default=True, description="Holds its `ig_id` (unique among the live ones). False once disconnected")
    username: Optional[str] = Field(default=None, description="@username of the account, without the @")
    profile_picture_url: Optional[str] = None
    login_method: InstagramLoginMethod
    token: SecretStr = Field(repr=False, description="Never logged, never returned")
    token_version: int = Field(default=0, description="Goes up on every token write; writes are conditional on it")
    token_expires_at: Optional[datetime] = Field(default=None, description="Instagram Login only. None = no known expiry")
    created_at: datetime = Field(default_factory=utc_now)
    updated_at: datetime = Field(default_factory=utc_now)
    connected_at: Optional[datetime] = None
    disconnected_at: Optional[datetime] = None

    model_config = ConfigDict(populate_by_name=True, extra="ignore")

    @field_validator("token_expires_at", "created_at", "updated_at", "connected_at", "disconnected_at")
    @classmethod
    def _utc(cls, value: Optional[datetime]) -> Optional[datetime]:
        """Mongo returns dates without a zone: they are UTC."""
        return value.replace(tzinfo=timezone.utc) if value is not None and value.tzinfo is None else value

    @property
    def channel(self) -> Channel:
        return Channel.INSTAGRAM

    @property
    def channel_id(self) -> str:
        """The `Chat.channel_id` of this account's chats."""
        return instagram_channel_id(self.ig_id)

    @property
    def can_send(self) -> bool:
        return self.live and self.status == InstagramAccountStatus.CONNECTED

    @property
    def capabilities(self) -> ChannelCapabilities:
        return INSTAGRAM_CAPABILITIES

    def needs_renewal(self, now: datetime) -> bool:
        """Is its token due for renewal? Only an Instagram Login token is renewed; a Unified Login token never
        (CB-IG-57). A connected Instagram Login account with no known expiry is renewed: that is how it learns it."""
        if self.login_method != InstagramLoginMethod.INSTAGRAM_LOGIN:
            return False
        if not self.can_send:
            return False
        if self.token_expires_at is None:
            return True
        return self.token_expires_at - now < RENEWAL_WINDOW

    # ── Transitions: the rules live here; the repositories only apply them (the Mongo one atomically) ──

    @staticmethod
    def status_change(status: InstagramAccountStatus, now: datetime) -> "StatusChange":
        """What setting `status` writes, and whether it needs the account to be live.

        - `disconnected` frees the `ig_id` (`live=False`) and stamps `disconnected_at`, from any state.
        - `pending` / `connected` only on a live account: a disconnected account comes back ONLY through
          `reconnection` (its `ig_id` may be someone else's by then). `connected` stamps `connected_at`."""
        if status == InstagramAccountStatus.DISCONNECTED:
            return StatusChange(fields={"status": status, "live": False, "disconnected_at": now}, requires_live=False)
        fields: Dict[str, Any] = {"status": status}
        if status == InstagramAccountStatus.CONNECTED:
            fields["connected_at"] = now
        return StatusChange(fields=fields, requires_live=True)

    @staticmethod
    def disconnection_unless_reconnected(expected_token_version: int, now: datetime) -> "StatusChange":
        """An account disconnects ITSELF (the token was revoked: Meta answered 190 to a renewal or a send) only if
        nobody reconnected it since that token was read. A reconnection bumps `token_version`, so a 190 for the old
        token never disconnects the account that was just connected again (IG-3, CB-IG-37)."""
        change = InstagramAccount.status_change(InstagramAccountStatus.DISCONNECTED, now)
        return StatusChange(fields=change.fields, requires_live=change.requires_live,
                            requires_token_version=expected_token_version)

    @staticmethod
    def reconnection(
        token: str,
        expires_at: Optional[datetime],
        login_method: InstagramLoginMethod,
        username: Optional[str] = None,
        profile_picture_url: Optional[str] = None,
    ) -> Dict[str, Any]:
        """What reconnecting writes (maybe with the other login method, CB-IG-55): the new token and method, live
        again and `pending` until the webhook subscription finishes. The repository also bumps `token_version`
        and refuses it if the `ig_id` is live in another account."""
        fields: Dict[str, Any] = {
            "token": token,
            "token_expires_at": expires_at,
            "login_method": login_method,
            "status": InstagramAccountStatus.PENDING,
            "live": True,
            "disconnected_at": None,
        }
        if username is not None:
            fields["username"] = username
        if profile_picture_url is not None:
            fields["profile_picture_url"] = profile_picture_url
        return fields

    def to_document(self) -> Dict[str, Any]:
        document = self.model_dump(by_alias=True, exclude={"token"})
        document["token"] = self.token.get_secret_value()
        return document

    @classmethod
    def from_document(cls, document: Dict[str, Any]) -> "InstagramAccount":
        return cls(**{**document, "_id": str(document["_id"])})
