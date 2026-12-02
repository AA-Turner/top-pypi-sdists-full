from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.site_maker_target import SiteMakerTarget
    from ..models.site_maker_target_list_dispositions_item import SiteMakerTargetListDispositionsItem


T = TypeVar("T", bound="SiteMakerTargetList")


@_attrs_define
class SiteMakerTargetList:
    """
    Attributes:
        targets (list[SiteMakerTarget]):
        truncated (bool): `true` when `targets` is a full page and more destinations exist beyond it. The list is
            ordered by hostname and capped, so a site that sorts past the cap is absent rather than listed — narrow with
            `search` to reach it. A client that treats a full page as the whole estate offers no way to choose that site.
        dispositions (list[SiteMakerTargetListDispositionsItem]): The catalogue, so a client never hardcodes the choices
            and adding one cannot leave a stale copy behind.
    """

    targets: list[SiteMakerTarget]
    truncated: bool
    dispositions: list[SiteMakerTargetListDispositionsItem]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        targets = []
        for targets_item_data in self.targets:
            targets_item = targets_item_data.to_dict()
            targets.append(targets_item)

        truncated = self.truncated

        dispositions = []
        for dispositions_item_data in self.dispositions:
            dispositions_item = dispositions_item_data.to_dict()
            dispositions.append(dispositions_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "targets": targets,
                "truncated": truncated,
                "dispositions": dispositions,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.site_maker_target import SiteMakerTarget  # noqa: PLC0415
        from ..models.site_maker_target_list_dispositions_item import SiteMakerTargetListDispositionsItem  # noqa: PLC0415

        d = dict(src_dict)
        targets = []
        _targets = d.pop("targets")
        for targets_item_data in _targets:
            targets_item = SiteMakerTarget.from_dict(targets_item_data)

            targets.append(targets_item)

        truncated = d.pop("truncated")

        dispositions = []
        _dispositions = d.pop("dispositions")
        for dispositions_item_data in _dispositions:
            dispositions_item = SiteMakerTargetListDispositionsItem.from_dict(dispositions_item_data)

            dispositions.append(dispositions_item)

        site_maker_target_list = cls(
            targets=targets,
            truncated=truncated,
            dispositions=dispositions,
        )

        site_maker_target_list.additional_properties = d
        return site_maker_target_list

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
