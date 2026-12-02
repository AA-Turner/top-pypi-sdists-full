from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.plugin_rollout_create_selector import PluginRolloutCreateSelector
from ..types import UNSET, Unset

T = TypeVar("T", bound="PluginRolloutCreate")


@_attrs_define
class PluginRolloutCreate:
    """
    Attributes:
        package_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        selector (PluginRolloutCreateSelector):
        selector_value (str | Unset): A product-line code or an organisation id; empty for `all`.
        site_ids (list[UUID] | Unset): Required for the `sites` selector, ignored otherwise.
        activate (bool | Unset): Activate after installing. `false` stages a risky plugin — files on every site,
            switched on later. Default: True.
        confirm (str | Unset): ⛔⛔ Required for the `all` selector, and must be exactly `ROLL OUT TO ALL SITES`. The
            difference between "every site on the platform" and "I forgot a filter" must not be one absent parameter.
        note (str | Unset):
    """

    package_id: UUID
    selector: PluginRolloutCreateSelector
    selector_value: str | Unset = UNSET
    site_ids: list[UUID] | Unset = UNSET
    activate: bool | Unset = True
    confirm: str | Unset = UNSET
    note: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        package_id = str(self.package_id)

        selector = self.selector.value

        selector_value = self.selector_value

        site_ids: list[str] | Unset = UNSET
        if not isinstance(self.site_ids, Unset):
            site_ids = []
            for site_ids_item_data in self.site_ids:
                site_ids_item = str(site_ids_item_data)
                site_ids.append(site_ids_item)

        activate = self.activate

        confirm = self.confirm

        note = self.note

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "package_id": package_id,
                "selector": selector,
            }
        )
        if selector_value is not UNSET:
            field_dict["selector_value"] = selector_value
        if site_ids is not UNSET:
            field_dict["site_ids"] = site_ids
        if activate is not UNSET:
            field_dict["activate"] = activate
        if confirm is not UNSET:
            field_dict["confirm"] = confirm
        if note is not UNSET:
            field_dict["note"] = note

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        package_id = UUID(d.pop("package_id"))

        selector = PluginRolloutCreateSelector(d.pop("selector"))

        selector_value = d.pop("selector_value", UNSET)

        _site_ids = d.pop("site_ids", UNSET)
        site_ids: list[UUID] | Unset = UNSET
        if _site_ids is not UNSET:
            site_ids = []
            for site_ids_item_data in _site_ids:
                site_ids_item = UUID(site_ids_item_data)

                site_ids.append(site_ids_item)

        activate = d.pop("activate", UNSET)

        confirm = d.pop("confirm", UNSET)

        note = d.pop("note", UNSET)

        plugin_rollout_create = cls(
            package_id=package_id,
            selector=selector,
            selector_value=selector_value,
            site_ids=site_ids,
            activate=activate,
            confirm=confirm,
            note=note,
        )

        plugin_rollout_create.additional_properties = d
        return plugin_rollout_create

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
