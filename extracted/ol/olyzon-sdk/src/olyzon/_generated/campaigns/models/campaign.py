from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, BinaryIO, Generator, TextIO, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="Campaign")


@_attrs_define
class Campaign:
    """A campaign, as metagraph serves it: its ID, org and version, Olyzon's
    values inline (`name`, `budget`, `startDate`, `endDate`), the workspace's
    in `properties`, its `links` (`{ "verb": "in", "target": "prj_…" }`, its
    project).

        Attributes:
            id (str): A campaign's ID, as metagraph makes it: `cmp_` and a UUIDv7.
            org (str): The workspace (Clerk org) it belongs to.
            version (int): 1 at its creation, one more at each change: its `ETag`.
    """

    id: str
    org: str
    version: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = self.id

        org = self.org

        version = self.version

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "org": org,
                "version": version,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = d.pop("id")

        org = d.pop("org")

        version = d.pop("version")

        campaign = cls(
            id=id,
            org=org,
            version=version,
        )

        campaign.additional_properties = d
        return campaign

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
