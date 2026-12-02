from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.pbs_kit_summary import PbsKitSummary


T = TypeVar("T", bound="PbsKitCatalogue")


@_attrs_define
class PbsKitCatalogue:
    """
    Attributes:
        pro_unlocked (bool):
        locale (str): The platform locale the catalogue is in.
        kits (list[PbsKitSummary]):
    """

    pro_unlocked: bool
    locale: str
    kits: list[PbsKitSummary]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        pro_unlocked = self.pro_unlocked

        locale = self.locale

        kits = []
        for kits_item_data in self.kits:
            kits_item = kits_item_data.to_dict()
            kits.append(kits_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "pro_unlocked": pro_unlocked,
                "locale": locale,
                "kits": kits,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.pbs_kit_summary import PbsKitSummary  # noqa: PLC0415

        d = dict(src_dict)
        pro_unlocked = d.pop("pro_unlocked")

        locale = d.pop("locale")

        kits = []
        _kits = d.pop("kits")
        for kits_item_data in _kits:
            kits_item = PbsKitSummary.from_dict(kits_item_data)

            kits.append(kits_item)

        pbs_kit_catalogue = cls(
            pro_unlocked=pro_unlocked,
            locale=locale,
            kits=kits,
        )

        pbs_kit_catalogue.additional_properties = d
        return pbs_kit_catalogue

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
