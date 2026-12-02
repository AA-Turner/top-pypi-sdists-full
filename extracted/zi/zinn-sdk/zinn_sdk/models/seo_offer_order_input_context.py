from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.seo_offer_order_input_context_variant import SeoOfferOrderInputContextVariant
from ..types import UNSET, Unset

T = TypeVar("T", bound="SeoOfferOrderInputContext")


@_attrs_define
class SeoOfferOrderInputContext:
    """
    Attributes:
        finding (str | Unset):
        target_url (str | Unset):
        anchor (str | Unset):
        brief (str | Unset):
        variant (SeoOfferOrderInputContextVariant | Unset):
    """

    finding: str | Unset = UNSET
    target_url: str | Unset = UNSET
    anchor: str | Unset = UNSET
    brief: str | Unset = UNSET
    variant: SeoOfferOrderInputContextVariant | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        finding = self.finding

        target_url = self.target_url

        anchor = self.anchor

        brief = self.brief

        variant: str | Unset = UNSET
        if not isinstance(self.variant, Unset):
            variant = self.variant.value

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if finding is not UNSET:
            field_dict["finding"] = finding
        if target_url is not UNSET:
            field_dict["target_url"] = target_url
        if anchor is not UNSET:
            field_dict["anchor"] = anchor
        if brief is not UNSET:
            field_dict["brief"] = brief
        if variant is not UNSET:
            field_dict["variant"] = variant

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        finding = d.pop("finding", UNSET)

        target_url = d.pop("target_url", UNSET)

        anchor = d.pop("anchor", UNSET)

        brief = d.pop("brief", UNSET)

        _variant = d.pop("variant", UNSET)
        variant: SeoOfferOrderInputContextVariant | Unset
        if isinstance(_variant, Unset):
            variant = UNSET
        else:
            variant = SeoOfferOrderInputContextVariant(_variant)

        seo_offer_order_input_context = cls(
            finding=finding,
            target_url=target_url,
            anchor=anchor,
            brief=brief,
            variant=variant,
        )

        seo_offer_order_input_context.additional_properties = d
        return seo_offer_order_input_context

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
