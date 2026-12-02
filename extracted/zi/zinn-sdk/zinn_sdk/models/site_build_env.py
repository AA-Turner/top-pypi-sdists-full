from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="SiteBuildEnv")


@_attrs_define
class SiteBuildEnv:
    """⛔ NAMES ONLY. There is deliberately no schema anywhere in this API that carries a build variable's VALUE: a build
    variable is routinely an API key, and a shape that cannot express a value is what makes exposing one a change
    somebody has to review rather than a field added in a hurry.

        Attributes:
            names (list[str]): The variable names this site holds, sorted.
            applied (bool | Unset): Present only on a save to a Node.js, Python or Ruby site on our own servers: `true`
                means the running application received the variables and was restarted, `false` that it is not on a server yet
                (the first deploy hands them over). Absent for every other site, whose variables are build-time only.
    """

    names: list[str]
    applied: bool | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        names = self.names

        applied = self.applied

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "names": names,
            }
        )
        if applied is not UNSET:
            field_dict["applied"] = applied

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        names = cast(list[str], d.pop("names"))

        applied = d.pop("applied", UNSET)

        site_build_env = cls(
            names=names,
            applied=applied,
        )

        site_build_env.additional_properties = d
        return site_build_env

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
