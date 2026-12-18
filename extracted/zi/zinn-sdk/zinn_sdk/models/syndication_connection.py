from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.syndication_connection_status import SyndicationConnectionStatus

if TYPE_CHECKING:
    from ..models.syndication_connection_public_fields import SyndicationConnectionPublicFields


T = TypeVar("T", bound="SyndicationConnection")


@_attrs_define
class SyndicationConnection:
    """One connected social account, scoped to the ORGANISATION. ⛔ There is no field here a credential could live in.

    Attributes:
        id (UUID):
        channel (str):
        name (str): The customer's own name for it. ⛔ `name` on the wire, `label` on the model: `Field.label` is DRF's
            own attribute and shadowing it is silent at runtime.
        target (str): The ONE identifying non-secret value — a handle, an instance, a board id. ⛔ Always a plain value,
            never JSON: a channel with several public fields lists them all in `public_fields`.
        public_fields (SyndicationConnectionPublicFields): Every non-secret connect field that has a value, keyed by the
            channel's `connect_fields[].name` (e.g. Mastodon `instance` and `visibility`). Secrets never appear here.
        status (SyndicationConnectionStatus): ⛔⛔ `needs_reconnect` is NOT a failure — the credential lapsed and only the
            customer can fix it. `unverified` means we have not looked, which is a third fact and not a quiet green.
        account_ref (str): The account the VENDOR said this credential belongs to — discovered.
        verify_error (str): A machine code the dashboard turns into copy. Never a sentence.
        verified_at (datetime.datetime | None):
        expires_at (datetime.datetime | None): ⛔ `null` means **no stated expiry**, which is a different fact from
            "never expires" and must not render as an unqualified green.
        byo (bool): Whether the customer supplied their own developer app.
        posts_as_draft (bool): `true` while a post on this channel lands in the account's own app inbox as a draft that
            the customer must open and publish there (TikTok until TikTok audits our app for Direct Post). The dashboard
            says "check your TikTok inbox to publish".
        created_at (datetime.datetime):
    """

    id: UUID
    channel: str
    name: str
    target: str
    public_fields: SyndicationConnectionPublicFields
    status: SyndicationConnectionStatus
    account_ref: str
    verify_error: str
    verified_at: datetime.datetime | None
    expires_at: datetime.datetime | None
    byo: bool
    posts_as_draft: bool
    created_at: datetime.datetime
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        channel = self.channel

        name = self.name

        target = self.target

        public_fields = self.public_fields.to_dict()

        status = self.status.value

        account_ref = self.account_ref

        verify_error = self.verify_error

        verified_at: None | str
        if isinstance(self.verified_at, datetime.datetime):
            verified_at = self.verified_at.isoformat()
        else:
            verified_at = self.verified_at

        expires_at: None | str
        if isinstance(self.expires_at, datetime.datetime):
            expires_at = self.expires_at.isoformat()
        else:
            expires_at = self.expires_at

        byo = self.byo

        posts_as_draft = self.posts_as_draft

        created_at = self.created_at.isoformat()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "channel": channel,
                "name": name,
                "target": target,
                "public_fields": public_fields,
                "status": status,
                "account_ref": account_ref,
                "verify_error": verify_error,
                "verified_at": verified_at,
                "expires_at": expires_at,
                "byo": byo,
                "posts_as_draft": posts_as_draft,
                "created_at": created_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.syndication_connection_public_fields import SyndicationConnectionPublicFields  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        channel = d.pop("channel")

        name = d.pop("name")

        target = d.pop("target")

        public_fields = SyndicationConnectionPublicFields.from_dict(d.pop("public_fields"))

        status = SyndicationConnectionStatus(d.pop("status"))

        account_ref = d.pop("account_ref")

        verify_error = d.pop("verify_error")

        def _parse_verified_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                verified_at_type_0 = datetime.datetime.fromisoformat(data)

                return verified_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        verified_at = _parse_verified_at(d.pop("verified_at"))

        def _parse_expires_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                expires_at_type_0 = datetime.datetime.fromisoformat(data)

                return expires_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        expires_at = _parse_expires_at(d.pop("expires_at"))

        byo = d.pop("byo")

        posts_as_draft = d.pop("posts_as_draft")

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        syndication_connection = cls(
            id=id,
            channel=channel,
            name=name,
            target=target,
            public_fields=public_fields,
            status=status,
            account_ref=account_ref,
            verify_error=verify_error,
            verified_at=verified_at,
            expires_at=expires_at,
            byo=byo,
            posts_as_draft=posts_as_draft,
            created_at=created_at,
        )

        syndication_connection.additional_properties = d
        return syndication_connection

    @property
    def additional_keys(self) -> list[str]:
        return list(self.additional_properties.keys())

    def __getitem__(self, key: str) -> Any:
        return self.additional_properties[key]

    def __setitem__(self, key: str, value: Any) -> None:
        self.additional_properties[key] = value

    def __delitem__(self, key: str) -> None:
        del self.additional_properties[key]

    def __contains__(self, key: str) -> bool:
        return key in self.additional_properties
