from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.trial_winback_offer import TrialWinbackOffer


T = TypeVar("T", bound="TrialWinbackOfferEnvelope")


@_attrs_define
class TrialWinbackOfferEnvelope:
    """
    Attributes:
        offer (None | TrialWinbackOffer):
    """

    offer: None | TrialWinbackOffer
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.trial_winback_offer import TrialWinbackOffer  # noqa: PLC0415

        offer: dict[str, Any] | None
        if isinstance(self.offer, TrialWinbackOffer):
            offer = self.offer.to_dict()
        else:
            offer = self.offer

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "offer": offer,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.trial_winback_offer import TrialWinbackOffer  # noqa: PLC0415

        d = dict(src_dict)

        def _parse_offer(data: object) -> None | TrialWinbackOffer:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                offer_type_0 = TrialWinbackOffer.from_dict(data)

                return offer_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | TrialWinbackOffer, data)

        offer = _parse_offer(d.pop("offer"))

        trial_winback_offer_envelope = cls(
            offer=offer,
        )

        trial_winback_offer_envelope.additional_properties = d
        return trial_winback_offer_envelope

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
