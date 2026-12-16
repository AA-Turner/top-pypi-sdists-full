from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.partner_customer_state import PartnerCustomerState

T = TypeVar("T", bound="PartnerCustomer")


@_attrs_define
class PartnerCustomer:
    """
    Attributes:
        external_id (str):
        org_id (str): The organization you may act on, as `X-Zinn-Org`. Empty while the link is not active — a pending
            link names no organization you may use.
        state (PartnerCustomerState):
        created_org (bool): Whether we made this organization for you, or the customer already had one.
        has_registrant (bool): Whether a registrant contact is on file. An order is refused until it is.
        email (str):
        country (str): ISO 3166-1 alpha-2 country we hold for this customer (tax and invoice), or empty when none is on
            file — every order and plan is then refused `billing_country_required`. Re-POST the customer with `country` to
            fill a blank one; a country already held is never replaced by a re-POST.
    """

    external_id: str
    org_id: str
    state: PartnerCustomerState
    created_org: bool
    has_registrant: bool
    email: str
    country: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        external_id = self.external_id

        org_id = self.org_id

        state = self.state.value

        created_org = self.created_org

        has_registrant = self.has_registrant

        email = self.email

        country = self.country

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "external_id": external_id,
                "org_id": org_id,
                "state": state,
                "created_org": created_org,
                "has_registrant": has_registrant,
                "email": email,
                "country": country,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        external_id = d.pop("external_id")

        org_id = d.pop("org_id")

        state = PartnerCustomerState(d.pop("state"))

        created_org = d.pop("created_org")

        has_registrant = d.pop("has_registrant")

        email = d.pop("email")

        country = d.pop("country")

        partner_customer = cls(
            external_id=external_id,
            org_id=org_id,
            state=state,
            created_org=created_org,
            has_registrant=has_registrant,
            email=email,
            country=country,
        )

        partner_customer.additional_properties = d
        return partner_customer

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
