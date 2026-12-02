from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.shared_board_sign_in_is_white_label import SharedBoardSignInIsWhiteLabel
from ..types import UNSET, Unset

T = TypeVar("T", bound="SharedBoardSignIn")


@_attrs_define
class SharedBoardSignIn:
    """Where this board's visitors sign in, and under whose name.

    ⛔⛔ Computed by the engine from the board, because nothing downstream knows whose board it is: the dashboard reads
    one hardcoded OIDC authority and a marketing page has no organisation at all, so a landing page resolving its own
    sign-in link would resolve **ours** — sending a reseller's client to a stranger's login on the one journey the
    reseller white-labelled.

        Attributes:
            brand_name (str):
            sign_in_url (str): The panel the brand is actually **serving**, so a reseller who has typed a hostname but not
                yet pointed DNS at it still sends their client somewhere that answers.
            is_white_label (SharedBoardSignInIsWhiteLabel):
            logo_url (str | Unset):
            primary_colour (str | Unset):
    """

    brand_name: str
    sign_in_url: str
    is_white_label: SharedBoardSignInIsWhiteLabel
    logo_url: str | Unset = UNSET
    primary_colour: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        brand_name = self.brand_name

        sign_in_url = self.sign_in_url

        is_white_label = self.is_white_label.value

        logo_url = self.logo_url

        primary_colour = self.primary_colour

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "brand_name": brand_name,
                "sign_in_url": sign_in_url,
                "is_white_label": is_white_label,
            }
        )
        if logo_url is not UNSET:
            field_dict["logo_url"] = logo_url
        if primary_colour is not UNSET:
            field_dict["primary_colour"] = primary_colour

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        brand_name = d.pop("brand_name")

        sign_in_url = d.pop("sign_in_url")

        is_white_label = SharedBoardSignInIsWhiteLabel(d.pop("is_white_label"))

        logo_url = d.pop("logo_url", UNSET)

        primary_colour = d.pop("primary_colour", UNSET)

        shared_board_sign_in = cls(
            brand_name=brand_name,
            sign_in_url=sign_in_url,
            is_white_label=is_white_label,
            logo_url=logo_url,
            primary_colour=primary_colour,
        )

        shared_board_sign_in.additional_properties = d
        return shared_board_sign_in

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
