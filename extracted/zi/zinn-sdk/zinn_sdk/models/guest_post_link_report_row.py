from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="GuestPostLinkReportRow")


@_attrs_define
class GuestPostLinkReportRow:
    """
    Attributes:
        ordered_at (datetime.datetime):
        order_id (str):
        site_uid (str):
        domain (str): Empty unless the feed reveals identities.
        package (str):
        price_minor (int):
        currency (str):
        state (str):
        dr (int | None | Unset):
        live_url (str | Unset):
        target_url (str | Unset):
        link_status (str | Unset):
        last_checked_at (str | Unset):
        last_result (str | Unset):
        replacements (int | Unset):
    """

    ordered_at: datetime.datetime
    order_id: str
    site_uid: str
    domain: str
    package: str
    price_minor: int
    currency: str
    state: str
    dr: int | None | Unset = UNSET
    live_url: str | Unset = UNSET
    target_url: str | Unset = UNSET
    link_status: str | Unset = UNSET
    last_checked_at: str | Unset = UNSET
    last_result: str | Unset = UNSET
    replacements: int | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        ordered_at = self.ordered_at.isoformat()

        order_id = self.order_id

        site_uid = self.site_uid

        domain = self.domain

        package = self.package

        price_minor = self.price_minor

        currency = self.currency

        state = self.state

        dr: int | None | Unset
        if isinstance(self.dr, Unset):
            dr = UNSET
        else:
            dr = self.dr

        live_url = self.live_url

        target_url = self.target_url

        link_status = self.link_status

        last_checked_at = self.last_checked_at

        last_result = self.last_result

        replacements = self.replacements

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "ordered_at": ordered_at,
                "order_id": order_id,
                "site_uid": site_uid,
                "domain": domain,
                "package": package,
                "price_minor": price_minor,
                "currency": currency,
                "state": state,
            }
        )
        if dr is not UNSET:
            field_dict["dr"] = dr
        if live_url is not UNSET:
            field_dict["live_url"] = live_url
        if target_url is not UNSET:
            field_dict["target_url"] = target_url
        if link_status is not UNSET:
            field_dict["link_status"] = link_status
        if last_checked_at is not UNSET:
            field_dict["last_checked_at"] = last_checked_at
        if last_result is not UNSET:
            field_dict["last_result"] = last_result
        if replacements is not UNSET:
            field_dict["replacements"] = replacements

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        ordered_at = datetime.datetime.fromisoformat(d.pop("ordered_at"))

        order_id = d.pop("order_id")

        site_uid = d.pop("site_uid")

        domain = d.pop("domain")

        package = d.pop("package")

        price_minor = d.pop("price_minor")

        currency = d.pop("currency")

        state = d.pop("state")

        def _parse_dr(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        dr = _parse_dr(d.pop("dr", UNSET))

        live_url = d.pop("live_url", UNSET)

        target_url = d.pop("target_url", UNSET)

        link_status = d.pop("link_status", UNSET)

        last_checked_at = d.pop("last_checked_at", UNSET)

        last_result = d.pop("last_result", UNSET)

        replacements = d.pop("replacements", UNSET)

        guest_post_link_report_row = cls(
            ordered_at=ordered_at,
            order_id=order_id,
            site_uid=site_uid,
            domain=domain,
            package=package,
            price_minor=price_minor,
            currency=currency,
            state=state,
            dr=dr,
            live_url=live_url,
            target_url=target_url,
            link_status=link_status,
            last_checked_at=last_checked_at,
            last_result=last_result,
            replacements=replacements,
        )

        guest_post_link_report_row.additional_properties = d
        return guest_post_link_report_row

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
