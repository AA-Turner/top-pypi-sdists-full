from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.seo_offer_key import SeoOfferKey
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.seo_offer_order_input_context import SeoOfferOrderInputContext


T = TypeVar("T", bound="SeoOfferOrderInput")


@_attrs_define
class SeoOfferOrderInput:
    """
    Attributes:
        offer (SeoOfferKey):
        product (str):
        package_id (UUID | Unset):
        domain (str | Unset):
        context (SeoOfferOrderInputContext | Unset):
    """

    offer: SeoOfferKey
    product: str
    package_id: UUID | Unset = UNSET
    domain: str | Unset = UNSET
    context: SeoOfferOrderInputContext | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        offer = self.offer.value

        product = self.product

        package_id: str | Unset = UNSET
        if not isinstance(self.package_id, Unset):
            package_id = str(self.package_id)

        domain = self.domain

        context: dict[str, Any] | Unset = UNSET
        if not isinstance(self.context, Unset):
            context = self.context.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "offer": offer,
                "product": product,
            }
        )
        if package_id is not UNSET:
            field_dict["package_id"] = package_id
        if domain is not UNSET:
            field_dict["domain"] = domain
        if context is not UNSET:
            field_dict["context"] = context

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.seo_offer_order_input_context import SeoOfferOrderInputContext  # noqa: PLC0415

        d = dict(src_dict)
        offer = SeoOfferKey(d.pop("offer"))

        product = d.pop("product")

        _package_id = d.pop("package_id", UNSET)
        package_id: UUID | Unset
        if isinstance(_package_id, Unset):
            package_id = UNSET
        else:
            package_id = UUID(_package_id)

        domain = d.pop("domain", UNSET)

        _context = d.pop("context", UNSET)
        context: SeoOfferOrderInputContext | Unset
        if isinstance(_context, Unset):
            context = UNSET
        else:
            context = SeoOfferOrderInputContext.from_dict(_context)

        seo_offer_order_input = cls(
            offer=offer,
            product=product,
            package_id=package_id,
            domain=domain,
            context=context,
        )

        seo_offer_order_input.additional_properties = d
        return seo_offer_order_input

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
