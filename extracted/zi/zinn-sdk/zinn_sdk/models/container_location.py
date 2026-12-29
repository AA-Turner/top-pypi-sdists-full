from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.container_location_refused import ContainerLocationRefused


T = TypeVar("T", bound="ContainerLocation")


@_attrs_define
class ContainerLocation:
    """
    Attributes:
        code (str): The value `createContainer` takes as `location`.
        country (str): ISO 3166-1 alpha-2 country code.
        city (str):
        max_mbit (int | None): The top speed of one app's outgoing traffic there, in Mbit/s, on every plan. Null where
            there is no such ceiling.
        refused (ContainerLocationRefused): The plans this location cannot take right now, by plan code, and why:
            `full`, `closed` (no new apps), `too_big` or `paid_only` (free apps run in Nuremberg only). A plan that is not
            named can be created there.
        keeps_files (bool): Whether an app that stores files (`volume`, and every ready-made app) can be created there.
            Where this is false it is refused with `location_no_files`.
    """

    code: str
    country: str
    city: str
    max_mbit: int | None
    refused: ContainerLocationRefused
    keeps_files: bool
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        code = self.code

        country = self.country

        city = self.city

        max_mbit: int | None
        max_mbit = self.max_mbit

        refused = self.refused.to_dict()

        keeps_files = self.keeps_files

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "code": code,
                "country": country,
                "city": city,
                "max_mbit": max_mbit,
                "refused": refused,
                "keeps_files": keeps_files,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.container_location_refused import ContainerLocationRefused  # noqa: PLC0415

        d = dict(src_dict)
        code = d.pop("code")

        country = d.pop("country")

        city = d.pop("city")

        def _parse_max_mbit(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        max_mbit = _parse_max_mbit(d.pop("max_mbit"))

        refused = ContainerLocationRefused.from_dict(d.pop("refused"))

        keeps_files = d.pop("keeps_files")

        container_location = cls(
            code=code,
            country=country,
            city=city,
            max_mbit=max_mbit,
            refused=refused,
            keeps_files=keeps_files,
        )

        container_location.additional_properties = d
        return container_location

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
