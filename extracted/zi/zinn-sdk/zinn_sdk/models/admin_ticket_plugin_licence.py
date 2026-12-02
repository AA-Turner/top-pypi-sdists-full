from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.admin_ticket_plugin_licence_status import AdminTicketPluginLicenceStatus

if TYPE_CHECKING:
    from ..models.admin_ticket_plugin_licence_claim_type_0 import AdminTicketPluginLicenceClaimType0


T = TypeVar("T", bound="AdminTicketPluginLicence")


@_attrs_define
class AdminTicketPluginLicence:
    """
    Attributes:
        claim (AdminTicketPluginLicenceClaimType0 | None):
        status (AdminTicketPluginLicenceStatus):
        plan (None | str):
        detail (None | str): A machine code — `no_credentials`, `install_not_found`, `licence_expired`,
            `vendor_unreachable`…
        checked_at (datetime.datetime | None):
        priority_from_licence (bool):
    """

    claim: AdminTicketPluginLicenceClaimType0 | None
    status: AdminTicketPluginLicenceStatus
    plan: None | str
    detail: None | str
    checked_at: datetime.datetime | None
    priority_from_licence: bool
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.admin_ticket_plugin_licence_claim_type_0 import AdminTicketPluginLicenceClaimType0  # noqa: PLC0415

        claim: dict[str, Any] | None
        if isinstance(self.claim, AdminTicketPluginLicenceClaimType0):
            claim = self.claim.to_dict()
        else:
            claim = self.claim

        status = self.status.value

        plan: None | str
        plan = self.plan

        detail: None | str
        detail = self.detail

        checked_at: None | str
        if isinstance(self.checked_at, datetime.datetime):
            checked_at = self.checked_at.isoformat()
        else:
            checked_at = self.checked_at

        priority_from_licence = self.priority_from_licence

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "claim": claim,
                "status": status,
                "plan": plan,
                "detail": detail,
                "checked_at": checked_at,
                "priority_from_licence": priority_from_licence,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.admin_ticket_plugin_licence_claim_type_0 import AdminTicketPluginLicenceClaimType0  # noqa: PLC0415

        d = dict(src_dict)

        def _parse_claim(data: object) -> AdminTicketPluginLicenceClaimType0 | None:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                claim_type_0 = AdminTicketPluginLicenceClaimType0.from_dict(data)

                return claim_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(AdminTicketPluginLicenceClaimType0 | None, data)

        claim = _parse_claim(d.pop("claim"))

        status = AdminTicketPluginLicenceStatus(d.pop("status"))

        def _parse_plan(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        plan = _parse_plan(d.pop("plan"))

        def _parse_detail(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        detail = _parse_detail(d.pop("detail"))

        def _parse_checked_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                checked_at_type_0 = datetime.datetime.fromisoformat(data)

                return checked_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        checked_at = _parse_checked_at(d.pop("checked_at"))

        priority_from_licence = d.pop("priority_from_licence")

        admin_ticket_plugin_licence = cls(
            claim=claim,
            status=status,
            plan=plan,
            detail=detail,
            checked_at=checked_at,
            priority_from_licence=priority_from_licence,
        )

        admin_ticket_plugin_licence.additional_properties = d
        return admin_ticket_plugin_licence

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
