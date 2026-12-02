from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.platform_error import PlatformError
    from ..models.platform_error_health import PlatformErrorHealth
    from ..models.platform_error_list_counts import PlatformErrorListCounts


T = TypeVar("T", bound="PlatformErrorList")


@_attrs_define
class PlatformErrorList:
    """
    Attributes:
        errors (list[PlatformError]): Named for the resource rather than `rows`. `scripts/staff-id-reachability.py`
            resolves a bare `id` only under the collection's own noun, so a generic wrapper makes the detail and PATCH
            operations read as UNREACHABLE — an id no staff read hands out is a screen that cannot exist.
        health (PlatformErrorHealth): Whether the list above can be believed. Three separate facts, because one boolean
            could not say which: a quiet estate and a dead handler both report zero rows, and only the heartbeat's age
            separates them.
        counts (PlatformErrorListCounts): How many issues sit in each workflow state.
    """

    errors: list[PlatformError]
    health: PlatformErrorHealth
    counts: PlatformErrorListCounts
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        errors = []
        for errors_item_data in self.errors:
            errors_item = errors_item_data.to_dict()
            errors.append(errors_item)

        health = self.health.to_dict()

        counts = self.counts.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "errors": errors,
                "health": health,
                "counts": counts,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.platform_error import PlatformError  # noqa: PLC0415
        from ..models.platform_error_health import PlatformErrorHealth  # noqa: PLC0415
        from ..models.platform_error_list_counts import PlatformErrorListCounts  # noqa: PLC0415

        d = dict(src_dict)
        errors = []
        _errors = d.pop("errors")
        for errors_item_data in _errors:
            errors_item = PlatformError.from_dict(errors_item_data)

            errors.append(errors_item)

        health = PlatformErrorHealth.from_dict(d.pop("health"))

        counts = PlatformErrorListCounts.from_dict(d.pop("counts"))

        platform_error_list = cls(
            errors=errors,
            health=health,
            counts=counts,
        )

        platform_error_list.additional_properties = d
        return platform_error_list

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
