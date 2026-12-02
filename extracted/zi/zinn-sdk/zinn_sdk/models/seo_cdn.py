from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.zinn_cdn_price import ZinnCdnPrice
    from ..models.zinn_cdn_zone import ZinnCdnZone


T = TypeVar("T", bound="SeoCdn")


@_attrs_define
class SeoCdn:
    """
    Attributes:
        hosted (bool): The site is on Zinn® hosting (it keeps the Premium CDN tier).
        https (bool):
        offered (bool):
        zone (None | ZinnCdnZone):
        price (ZinnCdnPrice):
        created (bool | Unset): `enableSeoCdn` only: the zone was created by this call.
    """

    hosted: bool
    https: bool
    offered: bool
    zone: None | ZinnCdnZone
    price: ZinnCdnPrice
    created: bool | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.zinn_cdn_zone import ZinnCdnZone  # noqa: PLC0415

        hosted = self.hosted

        https = self.https

        offered = self.offered

        zone: dict[str, Any] | None
        if isinstance(self.zone, ZinnCdnZone):
            zone = self.zone.to_dict()
        else:
            zone = self.zone

        price = self.price.to_dict()

        created = self.created

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "hosted": hosted,
                "https": https,
                "offered": offered,
                "zone": zone,
                "price": price,
            }
        )
        if created is not UNSET:
            field_dict["created"] = created

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.zinn_cdn_price import ZinnCdnPrice  # noqa: PLC0415
        from ..models.zinn_cdn_zone import ZinnCdnZone  # noqa: PLC0415

        d = dict(src_dict)
        hosted = d.pop("hosted")

        https = d.pop("https")

        offered = d.pop("offered")

        def _parse_zone(data: object) -> None | ZinnCdnZone:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                zone_type_0 = ZinnCdnZone.from_dict(data)

                return zone_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | ZinnCdnZone, data)

        zone = _parse_zone(d.pop("zone"))

        price = ZinnCdnPrice.from_dict(d.pop("price"))

        created = d.pop("created", UNSET)

        seo_cdn = cls(
            hosted=hosted,
            https=https,
            offered=offered,
            zone=zone,
            price=price,
            created=created,
        )

        seo_cdn.additional_properties = d
        return seo_cdn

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
