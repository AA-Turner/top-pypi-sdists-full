from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.ads_finding import AdsFinding


T = TypeVar("T", bound="ActOnAdsFindingResponse202")


@_attrs_define
class ActOnAdsFindingResponse202:
    """
    Attributes:
        data (AdsFinding): FINDALL1 (za-211) — one thing the daily audit found on the account, in figures. Money is in
            micros of `figures.currency` (the ad account's).
    """

    data: AdsFinding
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        data = self.data.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "data": data,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ads_finding import AdsFinding  # noqa: PLC0415

        d = dict(src_dict)
        data = AdsFinding.from_dict(d.pop("data"))

        act_on_ads_finding_response_202 = cls(
            data=data,
        )

        act_on_ads_finding_response_202.additional_properties = d
        return act_on_ads_finding_response_202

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
