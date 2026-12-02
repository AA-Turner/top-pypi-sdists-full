from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.link_target import LinkTarget
    from ..models.link_target_site import LinkTargetSite


T = TypeVar("T", bound="LinkTargetDetail")


@_attrs_define
class LinkTargetDetail:
    """
    Attributes:
        target (LinkTarget): A domain the customer's sites link out to — one row of the report.
        sites (list[LinkTargetSite]): Which of the customer's own sites link here, biggest first.
    """

    target: LinkTarget
    sites: list[LinkTargetSite]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        target = self.target.to_dict()

        sites = []
        for sites_item_data in self.sites:
            sites_item = sites_item_data.to_dict()
            sites.append(sites_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "target": target,
                "sites": sites,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.link_target import LinkTarget  # noqa: PLC0415
        from ..models.link_target_site import LinkTargetSite  # noqa: PLC0415

        d = dict(src_dict)
        target = LinkTarget.from_dict(d.pop("target"))

        sites = []
        _sites = d.pop("sites")
        for sites_item_data in _sites:
            sites_item = LinkTargetSite.from_dict(sites_item_data)

            sites.append(sites_item)

        link_target_detail = cls(
            target=target,
            sites=sites,
        )

        link_target_detail.additional_properties = d
        return link_target_detail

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
