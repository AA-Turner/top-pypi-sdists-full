from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.local_business import LocalBusiness


T = TypeVar("T", bound="LocalBusinessSummary")


@_attrs_define
class LocalBusinessSummary:
    """
    Attributes:
        target_id (UUID):
        domain (str):
        label (str):
        business (LocalBusiness | None):
        places (int):
        rows (int):
        in_map_pack (int): Rows where the business is in the map's top three.
        in_local_pack (int): Rows where it is in the 3-pack on the results page.
        measured (int):
    """

    target_id: UUID
    domain: str
    label: str
    business: LocalBusiness | None
    places: int
    rows: int
    in_map_pack: int
    in_local_pack: int
    measured: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.local_business import LocalBusiness  # noqa: PLC0415

        target_id = str(self.target_id)

        domain = self.domain

        label = self.label

        business: dict[str, Any] | None
        if isinstance(self.business, LocalBusiness):
            business = self.business.to_dict()
        else:
            business = self.business

        places = self.places

        rows = self.rows

        in_map_pack = self.in_map_pack

        in_local_pack = self.in_local_pack

        measured = self.measured

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "target_id": target_id,
                "domain": domain,
                "label": label,
                "business": business,
                "places": places,
                "rows": rows,
                "in_map_pack": in_map_pack,
                "in_local_pack": in_local_pack,
                "measured": measured,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.local_business import LocalBusiness  # noqa: PLC0415

        d = dict(src_dict)
        target_id = UUID(d.pop("target_id"))

        domain = d.pop("domain")

        label = d.pop("label")

        def _parse_business(data: object) -> LocalBusiness | None:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                business_type_0 = LocalBusiness.from_dict(data)

                return business_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(LocalBusiness | None, data)

        business = _parse_business(d.pop("business"))

        places = d.pop("places")

        rows = d.pop("rows")

        in_map_pack = d.pop("in_map_pack")

        in_local_pack = d.pop("in_local_pack")

        measured = d.pop("measured")

        local_business_summary = cls(
            target_id=target_id,
            domain=domain,
            label=label,
            business=business,
            places=places,
            rows=rows,
            in_map_pack=in_map_pack,
            in_local_pack=in_local_pack,
            measured=measured,
        )

        local_business_summary.additional_properties = d
        return local_business_summary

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
