from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.partner_hosting_slot_kind import PartnerHostingSlotKind

if TYPE_CHECKING:
    from ..models.partner_hosting_slot_replaceable_sites_item import PartnerHostingSlotReplaceableSitesItem


T = TypeVar("T", bound="PartnerHostingSlot")


@_attrs_define
class PartnerHostingSlot:
    """
    Attributes:
        kind (PartnerHostingSlotKind): What holds the slot. A trial's id is still passed as `subscription_id`.
        subscription_id (UUID): The subscription's id, or the trial's id when `kind` is `trial`.
        trial_ends_at (datetime.datetime | None):
        available_sites (int): `free_sites` plus the replaceable sites; -1 means unlimited.
        plan_code (str):
        product_line (str):
        max_sites (int): -1 means unlimited.
        used_sites (int):
        free_sites (int): -1 means unlimited.
        importable (bool): Whether this plan's sites can take an imported archive.
        accepts_apps (list[str]):
        replaceable_sites (list[PartnerHostingSlotReplaceableSitesItem]):
    """

    kind: PartnerHostingSlotKind
    subscription_id: UUID
    trial_ends_at: datetime.datetime | None
    available_sites: int
    plan_code: str
    product_line: str
    max_sites: int
    used_sites: int
    free_sites: int
    importable: bool
    accepts_apps: list[str]
    replaceable_sites: list[PartnerHostingSlotReplaceableSitesItem]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        kind = self.kind.value

        subscription_id = str(self.subscription_id)

        trial_ends_at: None | str
        if isinstance(self.trial_ends_at, datetime.datetime):
            trial_ends_at = self.trial_ends_at.isoformat()
        else:
            trial_ends_at = self.trial_ends_at

        available_sites = self.available_sites

        plan_code = self.plan_code

        product_line = self.product_line

        max_sites = self.max_sites

        used_sites = self.used_sites

        free_sites = self.free_sites

        importable = self.importable

        accepts_apps = self.accepts_apps

        replaceable_sites = []
        for replaceable_sites_item_data in self.replaceable_sites:
            replaceable_sites_item = replaceable_sites_item_data.to_dict()
            replaceable_sites.append(replaceable_sites_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "kind": kind,
                "subscription_id": subscription_id,
                "trial_ends_at": trial_ends_at,
                "available_sites": available_sites,
                "plan_code": plan_code,
                "product_line": product_line,
                "max_sites": max_sites,
                "used_sites": used_sites,
                "free_sites": free_sites,
                "importable": importable,
                "accepts_apps": accepts_apps,
                "replaceable_sites": replaceable_sites,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.partner_hosting_slot_replaceable_sites_item import PartnerHostingSlotReplaceableSitesItem  # noqa: PLC0415

        d = dict(src_dict)
        kind = PartnerHostingSlotKind(d.pop("kind"))

        subscription_id = UUID(d.pop("subscription_id"))

        def _parse_trial_ends_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                trial_ends_at_type_0 = datetime.datetime.fromisoformat(data)

                return trial_ends_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        trial_ends_at = _parse_trial_ends_at(d.pop("trial_ends_at"))

        available_sites = d.pop("available_sites")

        plan_code = d.pop("plan_code")

        product_line = d.pop("product_line")

        max_sites = d.pop("max_sites")

        used_sites = d.pop("used_sites")

        free_sites = d.pop("free_sites")

        importable = d.pop("importable")

        accepts_apps = cast(list[str], d.pop("accepts_apps"))

        replaceable_sites = []
        _replaceable_sites = d.pop("replaceable_sites")
        for replaceable_sites_item_data in _replaceable_sites:
            replaceable_sites_item = PartnerHostingSlotReplaceableSitesItem.from_dict(replaceable_sites_item_data)

            replaceable_sites.append(replaceable_sites_item)

        partner_hosting_slot = cls(
            kind=kind,
            subscription_id=subscription_id,
            trial_ends_at=trial_ends_at,
            available_sites=available_sites,
            plan_code=plan_code,
            product_line=product_line,
            max_sites=max_sites,
            used_sites=used_sites,
            free_sites=free_sites,
            importable=importable,
            accepts_apps=accepts_apps,
            replaceable_sites=replaceable_sites,
        )

        partner_hosting_slot.additional_properties = d
        return partner_hosting_slot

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
