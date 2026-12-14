from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.signup_link_state_state import SignupLinkStateState
from ..types import UNSET, Unset

T = TypeVar("T", bound="SignupLinkState")


@_attrs_define
class SignupLinkState:
    """
    Attributes:
        state (SignupLinkStateState): `valid` shows the password form; `expired` offers a new link; `used` and `exists`
            offer sign-in; `invalid` offers starting again.
        email (str): The address the link was sent to, or empty for an invalid token.
        intent (str):
        plan (str):
        trial (str):
        product (str | Unset): The `/signup?product=` slug the sign-up came from, or empty.
    """

    state: SignupLinkStateState
    email: str
    intent: str
    plan: str
    trial: str
    product: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        state = self.state.value

        email = self.email

        intent = self.intent

        plan = self.plan

        trial = self.trial

        product = self.product

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "state": state,
                "email": email,
                "intent": intent,
                "plan": plan,
                "trial": trial,
            }
        )
        if product is not UNSET:
            field_dict["product"] = product

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        state = SignupLinkStateState(d.pop("state"))

        email = d.pop("email")

        intent = d.pop("intent")

        plan = d.pop("plan")

        trial = d.pop("trial")

        product = d.pop("product", UNSET)

        signup_link_state = cls(
            state=state,
            email=email,
            intent=intent,
            plan=plan,
            trial=trial,
            product=product,
        )

        signup_link_state.additional_properties = d
        return signup_link_state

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
