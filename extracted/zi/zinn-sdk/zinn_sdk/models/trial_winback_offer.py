from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="TrialWinbackOffer")


@_attrs_define
class TrialWinbackOffer:
    """The one-time 7-day extension an ended free trial may take (s1014 L55).

    Attributes:
        trial_id (UUID):
        product_line (str):
        template_code (str):
        extra_days (int): Always 7 (the owner's one-time offer).
        ended_at (datetime.datetime):
        offer_ends_at (datetime.datetime): The last moment the extension can be taken.
    """

    trial_id: UUID
    product_line: str
    template_code: str
    extra_days: int
    ended_at: datetime.datetime
    offer_ends_at: datetime.datetime
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        trial_id = str(self.trial_id)

        product_line = self.product_line

        template_code = self.template_code

        extra_days = self.extra_days

        ended_at = self.ended_at.isoformat()

        offer_ends_at = self.offer_ends_at.isoformat()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "trial_id": trial_id,
                "product_line": product_line,
                "template_code": template_code,
                "extra_days": extra_days,
                "ended_at": ended_at,
                "offer_ends_at": offer_ends_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        trial_id = UUID(d.pop("trial_id"))

        product_line = d.pop("product_line")

        template_code = d.pop("template_code")

        extra_days = d.pop("extra_days")

        ended_at = datetime.datetime.fromisoformat(d.pop("ended_at"))

        offer_ends_at = datetime.datetime.fromisoformat(d.pop("offer_ends_at"))

        trial_winback_offer = cls(
            trial_id=trial_id,
            product_line=product_line,
            template_code=template_code,
            extra_days=extra_days,
            ended_at=ended_at,
            offer_ends_at=offer_ends_at,
        )

        trial_winback_offer.additional_properties = d
        return trial_winback_offer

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
