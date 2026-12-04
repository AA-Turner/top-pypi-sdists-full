from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="SiteOptinTick")


@_attrs_define
class SiteOptinTick:
    """
    Attributes:
        site (str): The site's primary domain.
        idempotency_key (str):
        email (str):
        wording_version (str):
        form (str):
        consented_at (datetime.datetime):
        name (str | Unset):
        locale (str | Unset):
        page_url (str | Unset):
        ip (str | Unset): Hashed on arrival; never stored raw.
        user_agent (str | Unset):
        product_categories (list[str] | Unset):
    """

    site: str
    idempotency_key: str
    email: str
    wording_version: str
    form: str
    consented_at: datetime.datetime
    name: str | Unset = UNSET
    locale: str | Unset = UNSET
    page_url: str | Unset = UNSET
    ip: str | Unset = UNSET
    user_agent: str | Unset = UNSET
    product_categories: list[str] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        site = self.site

        idempotency_key = self.idempotency_key

        email = self.email

        wording_version = self.wording_version

        form = self.form

        consented_at = self.consented_at.isoformat()

        name = self.name

        locale = self.locale

        page_url = self.page_url

        ip = self.ip

        user_agent = self.user_agent

        product_categories: list[str] | Unset = UNSET
        if not isinstance(self.product_categories, Unset):
            product_categories = self.product_categories

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "site": site,
                "idempotency_key": idempotency_key,
                "email": email,
                "wording_version": wording_version,
                "form": form,
                "consented_at": consented_at,
            }
        )
        if name is not UNSET:
            field_dict["name"] = name
        if locale is not UNSET:
            field_dict["locale"] = locale
        if page_url is not UNSET:
            field_dict["page_url"] = page_url
        if ip is not UNSET:
            field_dict["ip"] = ip
        if user_agent is not UNSET:
            field_dict["user_agent"] = user_agent
        if product_categories is not UNSET:
            field_dict["product_categories"] = product_categories

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        site = d.pop("site")

        idempotency_key = d.pop("idempotency_key")

        email = d.pop("email")

        wording_version = d.pop("wording_version")

        form = d.pop("form")

        consented_at = datetime.datetime.fromisoformat(d.pop("consented_at"))

        name = d.pop("name", UNSET)

        locale = d.pop("locale", UNSET)

        page_url = d.pop("page_url", UNSET)

        ip = d.pop("ip", UNSET)

        user_agent = d.pop("user_agent", UNSET)

        product_categories = cast(list[str], d.pop("product_categories", UNSET))

        site_optin_tick = cls(
            site=site,
            idempotency_key=idempotency_key,
            email=email,
            wording_version=wording_version,
            form=form,
            consented_at=consented_at,
            name=name,
            locale=locale,
            page_url=page_url,
            ip=ip,
            user_agent=user_agent,
            product_categories=product_categories,
        )

        site_optin_tick.additional_properties = d
        return site_optin_tick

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
