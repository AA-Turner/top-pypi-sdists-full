from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.outbound_mail_account_provider import OutboundMailAccountProvider
from ..models.outbound_mail_account_status import OutboundMailAccountStatus
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.outbound_mail_account_config import OutboundMailAccountConfig


T = TypeVar("T", bound="OutboundMailAccount")


@_attrs_define
class OutboundMailAccount:
    """One organisation's own mail service. Never carries the credential.

    Attributes:
        id (UUID):
        provider (OutboundMailAccountProvider):
        from_domain (str): The domain the From header uses once verified.
        status (OutboundMailAccountStatus): `failing` is a VERIFIED account whose recent sends were refused - a fault to
            fix, not a setup step not reached. It keeps sending (and keeps failing visibly): mail is never quietly moved
            back onto the platform's account, because a silent fallback is a bill nobody sees.
        config (OutboundMailAccountConfig | Unset): The non-secret settings. Never contains a credential.
        is_smtp (bool | Unset): Whether this provider is reached over SMTP rather than an HTTP API. True for `smtp` and
            for `ses`, which uses Amazon's SMTP endpoint.
        verification_sent_to (str | Unset): Where the last test message went, so "check that inbox" names an inbox.
        verification_expires_at (datetime.datetime | None | Unset):
        verified_at (datetime.datetime | None | Unset):
        last_error (str | Unset): The provider's own words about the last failure, with credentials removed.
        last_failure_at (datetime.datetime | None | Unset):
        last_success_at (datetime.datetime | None | Unset):
        consecutive_failures (int | Unset):
    """

    id: UUID
    provider: OutboundMailAccountProvider
    from_domain: str
    status: OutboundMailAccountStatus
    config: OutboundMailAccountConfig | Unset = UNSET
    is_smtp: bool | Unset = UNSET
    verification_sent_to: str | Unset = UNSET
    verification_expires_at: datetime.datetime | None | Unset = UNSET
    verified_at: datetime.datetime | None | Unset = UNSET
    last_error: str | Unset = UNSET
    last_failure_at: datetime.datetime | None | Unset = UNSET
    last_success_at: datetime.datetime | None | Unset = UNSET
    consecutive_failures: int | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        provider = self.provider.value

        from_domain = self.from_domain

        status = self.status.value

        config: dict[str, Any] | Unset = UNSET
        if not isinstance(self.config, Unset):
            config = self.config.to_dict()

        is_smtp = self.is_smtp

        verification_sent_to = self.verification_sent_to

        verification_expires_at: None | str | Unset
        if isinstance(self.verification_expires_at, Unset):
            verification_expires_at = UNSET
        elif isinstance(self.verification_expires_at, datetime.datetime):
            verification_expires_at = self.verification_expires_at.isoformat()
        else:
            verification_expires_at = self.verification_expires_at

        verified_at: None | str | Unset
        if isinstance(self.verified_at, Unset):
            verified_at = UNSET
        elif isinstance(self.verified_at, datetime.datetime):
            verified_at = self.verified_at.isoformat()
        else:
            verified_at = self.verified_at

        last_error = self.last_error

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

        consecutive_failures = self.consecutive_failures

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "provider": provider,
                "from_domain": from_domain,
                "status": status,
            }
        )
        if config is not UNSET:
            field_dict["config"] = config
        if is_smtp is not UNSET:
            field_dict["is_smtp"] = is_smtp
        if verification_sent_to is not UNSET:
            field_dict["verification_sent_to"] = verification_sent_to
        if verification_expires_at is not UNSET:
            field_dict["verification_expires_at"] = verification_expires_at
        if verified_at is not UNSET:
            field_dict["verified_at"] = verified_at
        if last_error is not UNSET:
            field_dict["last_error"] = last_error
        if last_failure_at is not UNSET:
            field_dict["last_failure_at"] = last_failure_at
        if last_success_at is not UNSET:
            field_dict["last_success_at"] = last_success_at
        if consecutive_failures is not UNSET:
            field_dict["consecutive_failures"] = consecutive_failures

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.outbound_mail_account_config import OutboundMailAccountConfig  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        provider = OutboundMailAccountProvider(d.pop("provider"))

        from_domain = d.pop("from_domain")

        status = OutboundMailAccountStatus(d.pop("status"))

        _config = d.pop("config", UNSET)
        config: OutboundMailAccountConfig | Unset
        if isinstance(_config, Unset):
            config = UNSET
        else:
            config = OutboundMailAccountConfig.from_dict(_config)

        is_smtp = d.pop("is_smtp", UNSET)

        verification_sent_to = d.pop("verification_sent_to", UNSET)

        def _parse_verification_expires_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                verification_expires_at_type_0 = datetime.datetime.fromisoformat(data)

                return verification_expires_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        verification_expires_at = _parse_verification_expires_at(d.pop("verification_expires_at", UNSET))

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

        last_error = d.pop("last_error", UNSET)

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

        consecutive_failures = d.pop("consecutive_failures", UNSET)

        outbound_mail_account = cls(
            id=id,
            provider=provider,
            from_domain=from_domain,
            status=status,
            config=config,
            is_smtp=is_smtp,
            verification_sent_to=verification_sent_to,
            verification_expires_at=verification_expires_at,
            verified_at=verified_at,
            last_error=last_error,
            last_failure_at=last_failure_at,
            last_success_at=last_success_at,
            consecutive_failures=consecutive_failures,
        )

        outbound_mail_account.additional_properties = d
        return outbound_mail_account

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
