from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.entitlements import Entitlements


T = TypeVar("T", bound="ProductLine")


@_attrs_define
class ProductLine:
    """A family of plans sharing one surface and entitlement bundle (CLAUDE.md §2.14).

    Attributes:
        code (str): Stable machine code for the product line. Example: footprint_free.
        name (str):  Example: Footprint-Free Hosting.
        included_features (list[str]): Display-only marketing bullets (not enforced entitlements).
        default_entitlements (Entitlements): The effective grants for a plan — feature flags (`bool`), quotas (`int`)
            and tier codes (`string`), keyed by the entitlement catalogue codes (docs/18). A free-form map by design: the
            key set is the entitlement catalogue, which versions independently of this API.

            A quota value of `-1` is the canonical **unlimited** sentinel (no cap) — never the string `"unlimited"`;
            consumers treat any negative quota as unbounded. Trial-eligible plans also carry a derived `trial_days` quota
            (the plan's free trial length in days); it is absent on plans that do not offer a trial, which a consumer reads
            as `0`. Example: {'footprint_free': True, 'max_sites': 25, 'backup_retention_days': 30, 'trial_days': 7}.
        description (str | Unset):  Example: Zero-footprint PBN hosting built for SEOs..
    """

    code: str
    name: str
    included_features: list[str]
    default_entitlements: Entitlements
    description: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        code = self.code

        name = self.name

        included_features = self.included_features

        default_entitlements = self.default_entitlements.to_dict()

        description = self.description

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "code": code,
                "name": name,
                "included_features": included_features,
                "default_entitlements": default_entitlements,
            }
        )
        if description is not UNSET:
            field_dict["description"] = description

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.entitlements import Entitlements  # noqa: PLC0415

        d = dict(src_dict)
        code = d.pop("code")

        name = d.pop("name")

        included_features = cast(list[str], d.pop("included_features"))

        default_entitlements = Entitlements.from_dict(d.pop("default_entitlements"))

        description = d.pop("description", UNSET)

        product_line = cls(
            code=code,
            name=name,
            included_features=included_features,
            default_entitlements=default_entitlements,
            description=description,
        )

        product_line.additional_properties = d
        return product_line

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
