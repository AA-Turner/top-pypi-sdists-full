from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.admin_came_from_utm_tags import AdminCameFromUtmTags


T = TypeVar("T", bound="AdminCameFromUtm")


@_attrs_define
class AdminCameFromUtm:
    """
    Attributes:
        same (bool): Both touches carried the same tags; `first` holds them.
        first (AdminCameFromUtmTags | None):
        last (AdminCameFromUtmTags | None):
    """

    same: bool
    first: AdminCameFromUtmTags | None
    last: AdminCameFromUtmTags | None
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.admin_came_from_utm_tags import AdminCameFromUtmTags  # noqa: PLC0415

        same = self.same

        first: dict[str, Any] | None
        if isinstance(self.first, AdminCameFromUtmTags):
            first = self.first.to_dict()
        else:
            first = self.first

        last: dict[str, Any] | None
        if isinstance(self.last, AdminCameFromUtmTags):
            last = self.last.to_dict()
        else:
            last = self.last

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "same": same,
                "first": first,
                "last": last,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.admin_came_from_utm_tags import AdminCameFromUtmTags  # noqa: PLC0415

        d = dict(src_dict)
        same = d.pop("same")

        def _parse_first(data: object) -> AdminCameFromUtmTags | None:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                first_type_0 = AdminCameFromUtmTags.from_dict(data)

                return first_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(AdminCameFromUtmTags | None, data)

        first = _parse_first(d.pop("first"))

        def _parse_last(data: object) -> AdminCameFromUtmTags | None:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                last_type_0 = AdminCameFromUtmTags.from_dict(data)

                return last_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(AdminCameFromUtmTags | None, data)

        last = _parse_last(d.pop("last"))

        admin_came_from_utm = cls(
            same=same,
            first=first,
            last=last,
        )

        admin_came_from_utm.additional_properties = d
        return admin_came_from_utm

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
