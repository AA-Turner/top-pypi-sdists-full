from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.site_maker_disposition import SiteMakerDisposition
from ..models.site_maker_occupancy import SiteMakerOccupancy
from ..types import UNSET, Unset

T = TypeVar("T", bound="SiteMakerTarget")


@_attrs_define
class SiteMakerTarget:
    """
    Attributes:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        hostname (str):
        publishable (bool): Whether this transport can accept a generated site at all.
        occupancy (SiteMakerOccupancy): What is on a destination right now. ⛔ `unknown` is **not** `empty`: an empty
            destination is the one where overwriting is safe, so a destination we cannot read must never be reported as one.
        occupancy_detail (str): A sentence for the screen, e.g. "12 files we published here on 2 September".
        allowed_dispositions (list[SiteMakerDisposition]): The choices on offer, the recommended one first.
        default_disposition (str): The choice a screen should preselect: `wordpress` on a WordPress or WooCommerce site,
            otherwise the first of `allowed_dispositions`. Empty when nothing is on offer (an unpublishable destination).
        product_line (str | Unset):
        deploy_target (str | Unset):
        refusal (str | Unset): Empty when `publishable`. Otherwise the provider's own reason, so a customer on a resold
            package is told why rather than handed a generic failure.
        known_files (int | Unset): How many source files we can see. `0` for `empty` and for `unknown` alike, which is
            why a client must read `occupancy` and never this number.
    """

    site_id: UUID
    hostname: str
    publishable: bool
    occupancy: SiteMakerOccupancy
    occupancy_detail: str
    allowed_dispositions: list[SiteMakerDisposition]
    default_disposition: str
    product_line: str | Unset = UNSET
    deploy_target: str | Unset = UNSET
    refusal: str | Unset = UNSET
    known_files: int | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        site_id = str(self.site_id)

        hostname = self.hostname

        publishable = self.publishable

        occupancy = self.occupancy.value

        occupancy_detail = self.occupancy_detail

        allowed_dispositions = []
        for allowed_dispositions_item_data in self.allowed_dispositions:
            allowed_dispositions_item = allowed_dispositions_item_data.value
            allowed_dispositions.append(allowed_dispositions_item)

        default_disposition = self.default_disposition

        product_line = self.product_line

        deploy_target = self.deploy_target

        refusal = self.refusal

        known_files = self.known_files

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "site_id": site_id,
                "hostname": hostname,
                "publishable": publishable,
                "occupancy": occupancy,
                "occupancy_detail": occupancy_detail,
                "allowed_dispositions": allowed_dispositions,
                "default_disposition": default_disposition,
            }
        )
        if product_line is not UNSET:
            field_dict["product_line"] = product_line
        if deploy_target is not UNSET:
            field_dict["deploy_target"] = deploy_target
        if refusal is not UNSET:
            field_dict["refusal"] = refusal
        if known_files is not UNSET:
            field_dict["known_files"] = known_files

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        site_id = UUID(d.pop("site_id"))

        hostname = d.pop("hostname")

        publishable = d.pop("publishable")

        occupancy = SiteMakerOccupancy(d.pop("occupancy"))

        occupancy_detail = d.pop("occupancy_detail")

        allowed_dispositions = []
        _allowed_dispositions = d.pop("allowed_dispositions")
        for allowed_dispositions_item_data in _allowed_dispositions:
            allowed_dispositions_item = SiteMakerDisposition(allowed_dispositions_item_data)

            allowed_dispositions.append(allowed_dispositions_item)

        default_disposition = d.pop("default_disposition")

        product_line = d.pop("product_line", UNSET)

        deploy_target = d.pop("deploy_target", UNSET)

        refusal = d.pop("refusal", UNSET)

        known_files = d.pop("known_files", UNSET)

        site_maker_target = cls(
            site_id=site_id,
            hostname=hostname,
            publishable=publishable,
            occupancy=occupancy,
            occupancy_detail=occupancy_detail,
            allowed_dispositions=allowed_dispositions,
            default_disposition=default_disposition,
            product_line=product_line,
            deploy_target=deploy_target,
            refusal=refusal,
            known_files=known_files,
        )

        site_maker_target.additional_properties = d
        return site_maker_target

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
