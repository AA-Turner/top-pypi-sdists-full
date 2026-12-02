from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.site_cache_health_problem import SiteCacheHealthProblem

T = TypeVar("T", bound="SiteCacheHealthAccepted")


@_attrs_define
class SiteCacheHealthAccepted:
    """
    Attributes:
        accepted (bool):
        problems (list[SiteCacheHealthProblem]):
    """

    accepted: bool
    problems: list[SiteCacheHealthProblem]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        accepted = self.accepted

        problems = []
        for problems_item_data in self.problems:
            problems_item = problems_item_data.value
            problems.append(problems_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "accepted": accepted,
                "problems": problems,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        accepted = d.pop("accepted")

        problems = []
        _problems = d.pop("problems")
        for problems_item_data in _problems:
            problems_item = SiteCacheHealthProblem(problems_item_data)

            problems.append(problems_item)

        site_cache_health_accepted = cls(
            accepted=accepted,
            problems=problems,
        )

        site_cache_health_accepted.additional_properties = d
        return site_cache_health_accepted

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
