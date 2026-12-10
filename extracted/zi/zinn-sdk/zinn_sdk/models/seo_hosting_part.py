from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="SeoHostingPart")


@_attrs_define
class SeoHostingPart:
    """
    Attributes:
        hosted (bool | None): `true` hosted with us, `false` not, `null` could not tell.
        record_id (None | str): Our record for it (the site or mail service id) when the org holds one.
        observed (list[str]): What public DNS answered (NS hosts for `dns`, MX hosts for `mail`).
    """

    hosted: bool | None
    record_id: None | str
    observed: list[str]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        hosted: bool | None
        hosted = self.hosted

        record_id: None | str
        record_id = self.record_id

        observed = self.observed

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "hosted": hosted,
                "record_id": record_id,
                "observed": observed,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)

        def _parse_hosted(data: object) -> bool | None:
            if data is None:
                return data
            return cast(bool | None, data)

        hosted = _parse_hosted(d.pop("hosted"))

        def _parse_record_id(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        record_id = _parse_record_id(d.pop("record_id"))

        observed = cast(list[str], d.pop("observed"))

        seo_hosting_part = cls(
            hosted=hosted,
            record_id=record_id,
            observed=observed,
        )

        seo_hosting_part.additional_properties = d
        return seo_hosting_part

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
