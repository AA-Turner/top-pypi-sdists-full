from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="AdsGrantAccount")


@_attrs_define
class AdsGrantAccount:
    """
    Attributes:
        customer_id (str):
        login_customer_id (str):
        name (str):
        manager (bool):
        currency (str):
        status (str):
        connected (bool):
        connected_org_id (str | Unset): za-52: the organisation (this one or one of its client organisations) the
            account is connected under; "" when it is not connected.
        error (str | Unset): Why Google would not list this account's details.
        business_id (str | Unset): METABUILD (Meta, `business_management` granted): the Meta business portfolio the ad
            account sits in; the picker groups accounts under it. Absent otherwise.
        business_name (str | Unset): METABUILD — the business portfolio's name.
        parent_id (str | Unset): Google only (za-52): the manager account this account sits under ("" for one the person
            reaches directly).
        parent_name (str | Unset): Google only (za-52): that manager's name.
        sandbox (bool | Unset): X Ads only (XADS1): a SANDBOX account (`ads-api-sandbox`), which runs no ads and spends
            nothing. Its `customer_id` is `sbx-<id>`.
        timezone (str | Unset): ChatGPT Ads only (za-318): the account's IANA time zone.
        review_status (str | Unset): ChatGPT Ads only (za-318): OpenAI's brand review of the account (`in_review`,
            `rejected`, `approved`); an account serves only once it is `approved`.
    """

    customer_id: str
    login_customer_id: str
    name: str
    manager: bool
    currency: str
    status: str
    connected: bool
    connected_org_id: str | Unset = UNSET
    error: str | Unset = UNSET
    business_id: str | Unset = UNSET
    business_name: str | Unset = UNSET
    parent_id: str | Unset = UNSET
    parent_name: str | Unset = UNSET
    sandbox: bool | Unset = UNSET
    timezone: str | Unset = UNSET
    review_status: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        customer_id = self.customer_id

        login_customer_id = self.login_customer_id

        name = self.name

        manager = self.manager

        currency = self.currency

        status = self.status

        connected = self.connected

        connected_org_id = self.connected_org_id

        error = self.error

        business_id = self.business_id

        business_name = self.business_name

        parent_id = self.parent_id

        parent_name = self.parent_name

        sandbox = self.sandbox

        timezone = self.timezone

        review_status = self.review_status

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "customer_id": customer_id,
                "login_customer_id": login_customer_id,
                "name": name,
                "manager": manager,
                "currency": currency,
                "status": status,
                "connected": connected,
            }
        )
        if connected_org_id is not UNSET:
            field_dict["connected_org_id"] = connected_org_id
        if error is not UNSET:
            field_dict["error"] = error
        if business_id is not UNSET:
            field_dict["business_id"] = business_id
        if business_name is not UNSET:
            field_dict["business_name"] = business_name
        if parent_id is not UNSET:
            field_dict["parent_id"] = parent_id
        if parent_name is not UNSET:
            field_dict["parent_name"] = parent_name
        if sandbox is not UNSET:
            field_dict["sandbox"] = sandbox
        if timezone is not UNSET:
            field_dict["timezone"] = timezone
        if review_status is not UNSET:
            field_dict["review_status"] = review_status

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        customer_id = d.pop("customer_id")

        login_customer_id = d.pop("login_customer_id")

        name = d.pop("name")

        manager = d.pop("manager")

        currency = d.pop("currency")

        status = d.pop("status")

        connected = d.pop("connected")

        connected_org_id = d.pop("connected_org_id", UNSET)

        error = d.pop("error", UNSET)

        business_id = d.pop("business_id", UNSET)

        business_name = d.pop("business_name", UNSET)

        parent_id = d.pop("parent_id", UNSET)

        parent_name = d.pop("parent_name", UNSET)

        sandbox = d.pop("sandbox", UNSET)

        timezone = d.pop("timezone", UNSET)

        review_status = d.pop("review_status", UNSET)

        ads_grant_account = cls(
            customer_id=customer_id,
            login_customer_id=login_customer_id,
            name=name,
            manager=manager,
            currency=currency,
            status=status,
            connected=connected,
            connected_org_id=connected_org_id,
            error=error,
            business_id=business_id,
            business_name=business_name,
            parent_id=parent_id,
            parent_name=parent_name,
            sandbox=sandbox,
            timezone=timezone,
            review_status=review_status,
        )

        ads_grant_account.additional_properties = d
        return ads_grant_account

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
