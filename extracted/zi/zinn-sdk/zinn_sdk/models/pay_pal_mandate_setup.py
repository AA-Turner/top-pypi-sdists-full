from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="PayPalMandateSetup")


@_attrs_define
class PayPalMandateSetup:
    """An opened PayPal vault setup. `approval_url` is single-use, short-lived, is for the buyer's browser only and is
    never persisted by Zinn®.

        Attributes:
            setup_token_id (str):  Example: 5C991763VB2781234.
            approval_url (None | str): Where to send the buyer to approve the mandate. `null` when PayPal returned no
                approval link, in which case the setup cannot be completed and the customer should try again.
    """

    setup_token_id: str
    approval_url: None | str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        setup_token_id = self.setup_token_id

        approval_url: None | str
        approval_url = self.approval_url

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "setup_token_id": setup_token_id,
                "approval_url": approval_url,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        setup_token_id = d.pop("setup_token_id")

        def _parse_approval_url(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        approval_url = _parse_approval_url(d.pop("approval_url"))

        pay_pal_mandate_setup = cls(
            setup_token_id=setup_token_id,
            approval_url=approval_url,
        )

        pay_pal_mandate_setup.additional_properties = d
        return pay_pal_mandate_setup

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
