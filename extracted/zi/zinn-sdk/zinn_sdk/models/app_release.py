from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="AppRelease")


@_attrs_define
class AppRelease:
    """
    Attributes:
        name (str): The release directory, named after its commit.
        live (bool): Whether production serves this release.
        preview_id (str): The branch preview this release serves, or empty for none.
        preview_branch (str): The branch that preview was deployed from, or empty.
    """

    name: str
    live: bool
    preview_id: str
    preview_branch: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        name = self.name

        live = self.live

        preview_id = self.preview_id

        preview_branch = self.preview_branch

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "name": name,
                "live": live,
                "preview_id": preview_id,
                "preview_branch": preview_branch,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        name = d.pop("name")

        live = d.pop("live")

        preview_id = d.pop("preview_id")

        preview_branch = d.pop("preview_branch")

        app_release = cls(
            name=name,
            live=live,
            preview_id=preview_id,
            preview_branch=preview_branch,
        )

        app_release.additional_properties = d
        return app_release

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
