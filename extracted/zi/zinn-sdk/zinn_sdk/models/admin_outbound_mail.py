from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.admin_outbound_mail_provider import AdminOutboundMailProvider
from ..models.admin_outbound_mail_sending_as import AdminOutboundMailSendingAs
from ..models.admin_outbound_mail_status import AdminOutboundMailStatus
from ..types import UNSET, Unset

T = TypeVar("T", bound="AdminOutboundMail")


@_attrs_define
class AdminOutboundMail:
    """A customer's own outbound mail service, as staff see it. Read-only, and it carries no credential and no vault path -
    only what answers "is their sender verified, and is it refusing messages?". The pointer to their API key answers
    neither.

        Attributes:
            provider (AdminOutboundMailProvider):
            from_domain (str):
            status (AdminOutboundMailStatus):
            sending_as (AdminOutboundMailSendingAs): The derived answer, so an agent does not have to know that a `failing`
                account is still sending. `own` means their customers see their domain; `platform` means ours.
            last_error (str): The provider's own words about the last failure, with credentials removed.
            consecutive_failures (int):
            verified_at (datetime.datetime | None | Unset):
            last_failure_at (datetime.datetime | None | Unset):
            last_success_at (datetime.datetime | None | Unset):
    """

    provider: AdminOutboundMailProvider
    from_domain: str
    status: AdminOutboundMailStatus
    sending_as: AdminOutboundMailSendingAs
    last_error: str
    consecutive_failures: int
    verified_at: datetime.datetime | None | Unset = UNSET
    last_failure_at: datetime.datetime | None | Unset = UNSET
    last_success_at: datetime.datetime | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        provider = self.provider.value

        from_domain = self.from_domain

        status = self.status.value

        sending_as = self.sending_as.value

        last_error = self.last_error

        consecutive_failures = self.consecutive_failures

        verified_at: None | str | Unset
        if isinstance(self.verified_at, Unset):
            verified_at = UNSET
        elif isinstance(self.verified_at, datetime.datetime):
            verified_at = self.verified_at.isoformat()
        else:
            verified_at = self.verified_at

        last_failure_at: None | str | Unset
        if isinstance(self.last_failure_at, Unset):
            last_failure_at = UNSET
        elif isinstance(self.last_failure_at, datetime.datetime):
            last_failure_at = self.last_failure_at.isoformat()
        else:
            last_failure_at = self.last_failure_at

        last_success_at: None | str | Unset
        if isinstance(self.last_success_at, Unset):
            last_success_at = UNSET
        elif isinstance(self.last_success_at, datetime.datetime):
            last_success_at = self.last_success_at.isoformat()
        else:
            last_success_at = self.last_success_at

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "provider": provider,
                "from_domain": from_domain,
                "status": status,
                "sending_as": sending_as,
                "last_error": last_error,
                "consecutive_failures": consecutive_failures,
            }
        )
        if verified_at is not UNSET:
            field_dict["verified_at"] = verified_at
        if last_failure_at is not UNSET:
            field_dict["last_failure_at"] = last_failure_at
        if last_success_at is not UNSET:
            field_dict["last_success_at"] = last_success_at

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        provider = AdminOutboundMailProvider(d.pop("provider"))

        from_domain = d.pop("from_domain")

        status = AdminOutboundMailStatus(d.pop("status"))

        sending_as = AdminOutboundMailSendingAs(d.pop("sending_as"))

        last_error = d.pop("last_error")

        consecutive_failures = d.pop("consecutive_failures")

        def _parse_verified_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                verified_at_type_0 = datetime.datetime.fromisoformat(data)

                return verified_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        verified_at = _parse_verified_at(d.pop("verified_at", UNSET))

        def _parse_last_failure_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                last_failure_at_type_0 = datetime.datetime.fromisoformat(data)

                return last_failure_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        last_failure_at = _parse_last_failure_at(d.pop("last_failure_at", UNSET))

        def _parse_last_success_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                last_success_at_type_0 = datetime.datetime.fromisoformat(data)

                return last_success_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        last_success_at = _parse_last_success_at(d.pop("last_success_at", UNSET))

        admin_outbound_mail = cls(
            provider=provider,
            from_domain=from_domain,
            status=status,
            sending_as=sending_as,
            last_error=last_error,
            consecutive_failures=consecutive_failures,
            verified_at=verified_at,
            last_failure_at=last_failure_at,
            last_success_at=last_success_at,
        )

        admin_outbound_mail.additional_properties = d
        return admin_outbound_mail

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
