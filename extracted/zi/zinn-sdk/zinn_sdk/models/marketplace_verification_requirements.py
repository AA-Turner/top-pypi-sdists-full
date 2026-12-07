from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="MarketplaceVerificationRequirements")


@_attrs_define
class MarketplaceVerificationRequirements:
    """What the file still needs, computed from the track. ⭐ Published so a screen renders the checklist rather than re-
    implementing the track rules and drifting from them.

        Attributes:
            missing (list[str]): Machine-readable tokens — `photo_id:missing:<subject_id>` for a person's document,
                `certificate_of_incorporation:missing` for a company-level one, `authorised_person:missing` when no one is named
                as able to act.
            can_submit (bool):
            information_needed (list[str] | Unset): The DATA tokens still owed (DAC7 items such as `dac7:tin`, and the
                country items `dac7:country_invalid`, `dac7:tin_issued_in_invalid`, `kyc:payout_bank_country`,
                `kyc:payout_bank_country_invalid`, `kyc:residence_country_invalid`). Never documents. On an approved file these
                hold the payout until supplied.
            identity_carryover_available (bool | Unset): Whether the seller may reuse a verified Zinn Hub® Stripe Identity
                check (`carryMarketplaceVendorIdentityCheck`) instead of starting a new one. False while the asking side is
                switched off.
    """

    missing: list[str]
    can_submit: bool
    information_needed: list[str] | Unset = UNSET
    identity_carryover_available: bool | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        missing = self.missing

        can_submit = self.can_submit

        information_needed: list[str] | Unset = UNSET
        if not isinstance(self.information_needed, Unset):
            information_needed = self.information_needed

        identity_carryover_available = self.identity_carryover_available

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "missing": missing,
                "can_submit": can_submit,
            }
        )
        if information_needed is not UNSET:
            field_dict["information_needed"] = information_needed
        if identity_carryover_available is not UNSET:
            field_dict["identity_carryover_available"] = identity_carryover_available

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        missing = cast(list[str], d.pop("missing"))

        can_submit = d.pop("can_submit")

        information_needed = cast(list[str], d.pop("information_needed", UNSET))

        identity_carryover_available = d.pop("identity_carryover_available", UNSET)

        marketplace_verification_requirements = cls(
            missing=missing,
            can_submit=can_submit,
            information_needed=information_needed,
            identity_carryover_available=identity_carryover_available,
        )

        marketplace_verification_requirements.additional_properties = d
        return marketplace_verification_requirements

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
