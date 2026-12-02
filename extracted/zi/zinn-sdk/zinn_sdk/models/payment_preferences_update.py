from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.card_reuse import CardReuse
from ..types import UNSET, Unset

T = TypeVar("T", bound="PaymentPreferencesUpdate")


@_attrs_define
class PaymentPreferencesUpdate:
    """
    Attributes:
        credit_first_for_renewals (bool | Unset): Turn "Use my Zinn® credit first for renewals" on or off. Audited.
        card_reuse_default (CardReuse | None | Unset): Store the account's preference; `null` clears it. Audited. Stored
            only: no card payment reads it yet.
        pays_by_crypto (bool | Unset): Elect (or stop) paying by crypto. ⛔ Turning it **off** is refused with `409` when
            crypto is currently the only way the account can be charged and something is still going to charge it — the
            floor is on the resulting state, not on one of the two actions that can breach it. Example: True.
    """

    credit_first_for_renewals: bool | Unset = UNSET
    card_reuse_default: CardReuse | None | Unset = UNSET
    pays_by_crypto: bool | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        credit_first_for_renewals = self.credit_first_for_renewals

        card_reuse_default: None | str | Unset
        if isinstance(self.card_reuse_default, Unset):
            card_reuse_default = UNSET
        elif isinstance(self.card_reuse_default, CardReuse):
            card_reuse_default = self.card_reuse_default.value
        else:
            card_reuse_default = self.card_reuse_default

        pays_by_crypto = self.pays_by_crypto

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if credit_first_for_renewals is not UNSET:
            field_dict["credit_first_for_renewals"] = credit_first_for_renewals
        if card_reuse_default is not UNSET:
            field_dict["card_reuse_default"] = card_reuse_default
        if pays_by_crypto is not UNSET:
            field_dict["pays_by_crypto"] = pays_by_crypto

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        credit_first_for_renewals = d.pop("credit_first_for_renewals", UNSET)

        def _parse_card_reuse_default(data: object) -> CardReuse | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                card_reuse_default_type_1 = CardReuse(data)

                return card_reuse_default_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(CardReuse | None | Unset, data)

        card_reuse_default = _parse_card_reuse_default(d.pop("card_reuse_default", UNSET))

        pays_by_crypto = d.pop("pays_by_crypto", UNSET)

        payment_preferences_update = cls(
            credit_first_for_renewals=credit_first_for_renewals,
            card_reuse_default=card_reuse_default,
            pays_by_crypto=pays_by_crypto,
        )

        payment_preferences_update.additional_properties = d
        return payment_preferences_update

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
