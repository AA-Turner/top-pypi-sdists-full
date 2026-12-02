from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

from ..models.status_subscribe_request_kind import StatusSubscribeRequestKind
from ..types import UNSET, Unset

T = TypeVar("T", bound="StatusSubscribeRequest")


@_attrs_define
class StatusSubscribeRequest:
    """Ask for status updates by e-mail OR by webhook. ⛔ Exactly one of `email` and `endpoint` is accepted, decided by
    `kind`: sending the wrong one, or both, is a `422` rather than a silently ignored half — somebody subscribing an
    address, seeing a 202 and waiting for mail that was never going to come is the failure that refusal prevents.

        Attributes:
            kind (StatusSubscribeRequestKind | Unset): ⚖️ Owner, 2026-09-03 - *"on the status page can you set up webhook
                for updates for it"*. `webhook` requires `endpoint`; `email` requires `email`. Default:
                StatusSubscribeRequestKind.EMAIL.
            email (str | Unset):
            endpoint (str | Unset): An `https://` endpoint that will receive one signed JSON POST per incident update. ⛔
                `https` only - the signature proves ORIGIN, not confidentiality, so a plain `http` endpoint would carry the
                incident stream in clear text.

                ⛔⛔ **A machine cannot click a link, so consent is proved differently.** We POST a signed verification to this
                endpoint immediately; answering `2xx` to it is what confirms the subscription, and nothing else is sent until it
                does. That single act is also the health check - there is no separate test button and no separate `tested_at` to
                drift out of sync with reality.

                Every POST carries `X-Zinn-Signature` (HMAC-SHA256 over `timestamp.body`), `X-Zinn-Timestamp` and `X-Zinn-
                Delivery`. Bind the timestamp into what you verify and reject anything older than a few minutes, or a captured
                body replays for ever.
            locale (str | Unset): Which language to send in. Falls back to English for an unknown code rather than refusing
                — a wrong language is a worse reason to reject a subscription than no language at all. Default: 'en'.
    """

    kind: StatusSubscribeRequestKind | Unset = StatusSubscribeRequestKind.EMAIL
    email: str | Unset = UNSET
    endpoint: str | Unset = UNSET
    locale: str | Unset = "en"

    def to_dict(self) -> dict[str, Any]:
        kind: str | Unset = UNSET
        if not isinstance(self.kind, Unset):
            kind = self.kind.value

        email = self.email

        endpoint = self.endpoint

        locale = self.locale

        field_dict: dict[str, Any] = {}

        field_dict.update({})
        if kind is not UNSET:
            field_dict["kind"] = kind
        if email is not UNSET:
            field_dict["email"] = email
        if endpoint is not UNSET:
            field_dict["endpoint"] = endpoint
        if locale is not UNSET:
            field_dict["locale"] = locale

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        _kind = d.pop("kind", UNSET)
        kind: StatusSubscribeRequestKind | Unset
        if isinstance(_kind, Unset):
            kind = UNSET
        else:
            kind = StatusSubscribeRequestKind(_kind)

        email = d.pop("email", UNSET)

        endpoint = d.pop("endpoint", UNSET)

        locale = d.pop("locale", UNSET)

        status_subscribe_request = cls(
            kind=kind,
            email=email,
            endpoint=endpoint,
            locale=locale,
        )

        return status_subscribe_request
