from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.send_ads_word_press_refunds_body_refunds_item_kind import SendAdsWordPressRefundsBodyRefundsItemKind
from ..types import UNSET, Unset

T = TypeVar("T", bound="SendAdsWordPressRefundsBodyRefundsItem")


@_attrs_define
class SendAdsWordPressRefundsBodyRefundsItem:
    """
    Attributes:
        kind (SendAdsWordPressRefundsBodyRefundsItemKind):
        external_ref (str):
        refunded_minor (int | Unset): Refunded so far, in minor units (refunded in part). Absent, or a total reaching
            the order's value in the same currency = withdrawn in full.
        currency (str | Unset): Required with refunded_minor.
    """

    kind: SendAdsWordPressRefundsBodyRefundsItemKind
    external_ref: str
    refunded_minor: int | Unset = UNSET
    currency: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        kind = self.kind.value

        external_ref = self.external_ref

        refunded_minor = self.refunded_minor

        currency = self.currency

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "kind": kind,
                "external_ref": external_ref,
            }
        )
        if refunded_minor is not UNSET:
            field_dict["refunded_minor"] = refunded_minor
        if currency is not UNSET:
            field_dict["currency"] = currency

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        kind = SendAdsWordPressRefundsBodyRefundsItemKind(d.pop("kind"))

        external_ref = d.pop("external_ref")

        refunded_minor = d.pop("refunded_minor", UNSET)

        currency = d.pop("currency", UNSET)

        send_ads_word_press_refunds_body_refunds_item = cls(
            kind=kind,
            external_ref=external_ref,
            refunded_minor=refunded_minor,
            currency=currency,
        )

        send_ads_word_press_refunds_body_refunds_item.additional_properties = d
        return send_ads_word_press_refunds_body_refunds_item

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
