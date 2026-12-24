from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.email_marketing_cold_mail_domain_source import EmailMarketingColdMailDomainSource
from ..models.email_marketing_cold_mail_domain_state import EmailMarketingColdMailDomainState
from ..types import UNSET, Unset

T = TypeVar("T", bound="EmailMarketingColdMailDomain")


@_attrs_define
class EmailMarketingColdMailDomain:
    """
    Attributes:
        id (UUID):
        fqdn (str):
        source (EmailMarketingColdMailDomainSource):
        state (EmailMarketingColdMailDomainState):
        nameservers (list[str]):
        hold_reason (str): An i18n key; empty unless held.
        forward_to (str | Unset):
        domain_id (None | Unset | UUID):
        active_at (datetime.datetime | None | Unset):
        created_at (datetime.datetime | None | Unset):
    """

    id: UUID
    fqdn: str
    source: EmailMarketingColdMailDomainSource
    state: EmailMarketingColdMailDomainState
    nameservers: list[str]
    hold_reason: str
    forward_to: str | Unset = UNSET
    domain_id: None | Unset | UUID = UNSET
    active_at: datetime.datetime | None | Unset = UNSET
    created_at: datetime.datetime | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        fqdn = self.fqdn

        source = self.source.value

        state = self.state.value

        nameservers = self.nameservers

        hold_reason = self.hold_reason

        forward_to = self.forward_to

        domain_id: None | str | Unset
        if isinstance(self.domain_id, Unset):
            domain_id = UNSET
        elif isinstance(self.domain_id, UUID):
            domain_id = str(self.domain_id)
        else:
            domain_id = self.domain_id

        active_at: None | str | Unset
        if isinstance(self.active_at, Unset):
            active_at = UNSET
        elif isinstance(self.active_at, datetime.datetime):
            active_at = self.active_at.isoformat()
        else:
            active_at = self.active_at

        created_at: None | str | Unset
        if isinstance(self.created_at, Unset):
            created_at = UNSET
        elif isinstance(self.created_at, datetime.datetime):
            created_at = self.created_at.isoformat()
        else:
            created_at = self.created_at

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "fqdn": fqdn,
                "source": source,
                "state": state,
                "nameservers": nameservers,
                "hold_reason": hold_reason,
            }
        )
        if forward_to is not UNSET:
            field_dict["forward_to"] = forward_to
        if domain_id is not UNSET:
            field_dict["domain_id"] = domain_id
        if active_at is not UNSET:
            field_dict["active_at"] = active_at
        if created_at is not UNSET:
            field_dict["created_at"] = created_at

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        fqdn = d.pop("fqdn")

        source = EmailMarketingColdMailDomainSource(d.pop("source"))

        state = EmailMarketingColdMailDomainState(d.pop("state"))

        nameservers = cast(list[str], d.pop("nameservers"))

        hold_reason = d.pop("hold_reason")

        forward_to = d.pop("forward_to", UNSET)

        def _parse_domain_id(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                domain_id_type_0 = UUID(data)

                return domain_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        domain_id = _parse_domain_id(d.pop("domain_id", UNSET))

        def _parse_active_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                active_at_type_0 = datetime.datetime.fromisoformat(data)

                return active_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        active_at = _parse_active_at(d.pop("active_at", UNSET))

        def _parse_created_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                created_at_type_0 = datetime.datetime.fromisoformat(data)

                return created_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        created_at = _parse_created_at(d.pop("created_at", UNSET))

        email_marketing_cold_mail_domain = cls(
            id=id,
            fqdn=fqdn,
            source=source,
            state=state,
            nameservers=nameservers,
            hold_reason=hold_reason,
            forward_to=forward_to,
            domain_id=domain_id,
            active_at=active_at,
            created_at=created_at,
        )

        email_marketing_cold_mail_domain.additional_properties = d
        return email_marketing_cold_mail_domain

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
