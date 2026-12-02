from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.site_service_panel_suspension import SiteServicePanelSuspension
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.site_service import SiteService


T = TypeVar("T", bound="SiteServicePanel")


@_attrs_define
class SiteServicePanel:
    """Everything the per-site service panel renders.

    Attributes:
        site_id (UUID):
        services (list[SiteService]):
        operable (bool): `false` when this site runs on something we do not operate — an edge project on a CDN has no
            PHP pool to crash, and a site on somebody else's hosting has nothing we could restart if it did.
        reason (str): A machine key the console localises when `operable` is false — `edge_hosted`, `externally_hosted`,
            `vendor_has_no_service_control`, `no_driver`, `unreachable`. Empty otherwise.
        vendor (str): The adapter that answered, for staff. **Admin only** — a customer never chose our supplier and
            must never be shown its name.
        suspension (SiteServicePanelSuspension | Unset): Why this site is suspended, when it is; `null` while it is
            serving.

            ⛔⛔ **The panel shows this because a suspended site's services are often perfectly healthy.** The dunning ladder
            suspends a site at its backend and leaves the machine's web server, database and PHP pool untouched — so *"the
            services are fine"* and *"the customer is cut off"* are **both true at once**, and without this an operator is
            asked to infer one from the other.

            ⛔ Derived by the engine from the **pair** — the site is suspended *and* the non-payment flag is set — never from
            the flag alone, which says which ladder holds the site rather than whether it is down. Derived once here so two
            consoles cannot drift on the rule.

            ⭐ `other` is deliberately not rendered as a bare "Suspended": once an operator learns the label can mean non-
            payment they read an unqualified one the same way, and the abuse case is where guessing wrong costs most.
    """

    site_id: UUID
    services: list[SiteService]
    operable: bool
    reason: str
    vendor: str
    suspension: SiteServicePanelSuspension | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        site_id = str(self.site_id)

        services = []
        for services_item_data in self.services:
            services_item = services_item_data.to_dict()
            services.append(services_item)

        operable = self.operable

        reason = self.reason

        vendor = self.vendor

        suspension: str | Unset = UNSET
        if not isinstance(self.suspension, Unset):
            suspension = self.suspension.value

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "siteId": site_id,
                "services": services,
                "operable": operable,
                "reason": reason,
                "vendor": vendor,
            }
        )
        if suspension is not UNSET:
            field_dict["suspension"] = suspension

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.site_service import SiteService  # noqa: PLC0415

        d = dict(src_dict)
        site_id = UUID(d.pop("siteId"))

        services = []
        _services = d.pop("services")
        for services_item_data in _services:
            services_item = SiteService.from_dict(services_item_data)

            services.append(services_item)

        operable = d.pop("operable")

        reason = d.pop("reason")

        vendor = d.pop("vendor")

        _suspension = d.pop("suspension", UNSET)
        suspension: SiteServicePanelSuspension | Unset
        if isinstance(_suspension, Unset):
            suspension = UNSET
        else:
            suspension = SiteServicePanelSuspension(_suspension)

        site_service_panel = cls(
            site_id=site_id,
            services=services,
            operable=operable,
            reason=reason,
            vendor=vendor,
            suspension=suspension,
        )

        site_service_panel.additional_properties = d
        return site_service_panel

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
