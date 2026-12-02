from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.backlink_link import BacklinkLink


T = TypeVar("T", bound="BacklinkLinkPage")


@_attrs_define
class BacklinkLinkPage:
    """One page of links and the count they were drawn from. `total` is never `len(links)`: a page of 100 out of 40,000 and
    a complete answer of 100 are indistinguishable from the list alone, and `null` means the provider did not say rather
    than zero.

        Attributes:
            domain (str):
            links (list[BacklinkLink]):
            showing (int): How many rows this page holds — always stated beside `total`.
            measured_at (datetime.datetime):
            total (int | None | Unset): How many links exist in total. `null` when the provider did not say.
    """

    domain: str
    links: list[BacklinkLink]
    showing: int
    measured_at: datetime.datetime
    total: int | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        domain = self.domain

        links = []
        for links_item_data in self.links:
            links_item = links_item_data.to_dict()
            links.append(links_item)

        showing = self.showing

        measured_at = self.measured_at.isoformat()

        total: int | None | Unset
        if isinstance(self.total, Unset):
            total = UNSET
        else:
            total = self.total

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "domain": domain,
                "links": links,
                "showing": showing,
                "measured_at": measured_at,
            }
        )
        if total is not UNSET:
            field_dict["total"] = total

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.backlink_link import BacklinkLink  # noqa: PLC0415

        d = dict(src_dict)
        domain = d.pop("domain")

        links = []
        _links = d.pop("links")
        for links_item_data in _links:
            links_item = BacklinkLink.from_dict(links_item_data)

            links.append(links_item)

        showing = d.pop("showing")

        measured_at = datetime.datetime.fromisoformat(d.pop("measured_at"))

        def _parse_total(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        total = _parse_total(d.pop("total", UNSET))

        backlink_link_page = cls(
            domain=domain,
            links=links,
            showing=showing,
            measured_at=measured_at,
            total=total,
        )

        backlink_link_page.additional_properties = d
        return backlink_link_page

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
