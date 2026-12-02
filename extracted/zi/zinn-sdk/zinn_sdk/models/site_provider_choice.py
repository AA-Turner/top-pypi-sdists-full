from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="SiteProviderChoice")


@_attrs_define
class SiteProviderChoice:
    """The choice available for one provider category. When `managed` is true the platform selects the vendor and does not
    disclose which — `vendors` is then empty, and a client must render no picker rather than a disabled one.

        Attributes:
            managed (bool): The platform chooses the **vendor**, and does not disclose which; `vendors` is then empty and a
                client renders no picker rather than a disabled one.

                ⛔ It is `false` on every line today, including Footprint-Free (owner ruling, 2026-09-09). A Footprint-Free
                customer chooses the CDN vendor exactly as V1 let them; what stays ours and undisclosed is **which account** of
                that vendor their site lands on, which is where the footprint actually comes from. Naming the vendor costs none
                of it — a `dig` reveals it in a second — while naming the account would defeat the rotation the line is sold on.
                The field remains because a future line may genuinely not offer the choice. Example: False.
            vendors (list[str]): Vendor keys with a usable account serving this organization. Example: ['bunnycdn',
                'cdn77'].
    """

    managed: bool
    vendors: list[str]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        managed = self.managed

        vendors = self.vendors

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "managed": managed,
                "vendors": vendors,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        managed = d.pop("managed")

        vendors = cast(list[str], d.pop("vendors"))

        site_provider_choice = cls(
            managed=managed,
            vendors=vendors,
        )

        site_provider_choice.additional_properties = d
        return site_provider_choice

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
