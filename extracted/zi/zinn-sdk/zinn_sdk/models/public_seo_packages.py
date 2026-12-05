from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.public_seo_package import PublicSeoPackage


T = TypeVar("T", bound="PublicSeoPackages")


@_attrs_define
class PublicSeoPackages:
    """
    Attributes:
        open_ (bool): Whether the SEO services packages are on sale to the public right now.
        currency (str): ISO 4217 code of every amount below (USD; checkout converts).
        packages (list[PublicSeoPackage]): The packages in display order, general packages before casino ones.
    """

    open_: bool
    currency: str
    packages: list[PublicSeoPackage]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        open_ = self.open_

        currency = self.currency

        packages = []
        for packages_item_data in self.packages:
            packages_item = packages_item_data.to_dict()
            packages.append(packages_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "open": open_,
                "currency": currency,
                "packages": packages,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.public_seo_package import PublicSeoPackage  # noqa: PLC0415

        d = dict(src_dict)
        open_ = d.pop("open")

        currency = d.pop("currency")

        packages = []
        _packages = d.pop("packages")
        for packages_item_data in _packages:
            packages_item = PublicSeoPackage.from_dict(packages_item_data)

            packages.append(packages_item)

        public_seo_packages = cls(
            open_=open_,
            currency=currency,
            packages=packages,
        )

        public_seo_packages.additional_properties = d
        return public_seo_packages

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
