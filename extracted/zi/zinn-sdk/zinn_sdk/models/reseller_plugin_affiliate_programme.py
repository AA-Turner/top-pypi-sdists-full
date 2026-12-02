from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define

T = TypeVar("T", bound="ResellerPluginAffiliateProgramme")


@_attrs_define
class ResellerPluginAffiliateProgramme:
    """
    Attributes:
        product_slug (str):
        product_title (str):
        commission (int): Percentage points when `commission_type` is `percentage`; otherwise the amount Freemius holds.
        commission_type (str): Freemius commission type, e.g. `percentage`.
        cookie_days (int | None):
        landing_url (None | str):
        apply_url (None | str): The public page that takes an application, or null when there is none yet.
    """

    product_slug: str
    product_title: str
    commission: int
    commission_type: str
    cookie_days: int | None
    landing_url: None | str
    apply_url: None | str

    def to_dict(self) -> dict[str, Any]:
        product_slug = self.product_slug

        product_title = self.product_title

        commission = self.commission

        commission_type = self.commission_type

        cookie_days: int | None
        cookie_days = self.cookie_days

        landing_url: None | str
        landing_url = self.landing_url

        apply_url: None | str
        apply_url = self.apply_url

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "product_slug": product_slug,
                "product_title": product_title,
                "commission": commission,
                "commission_type": commission_type,
                "cookie_days": cookie_days,
                "landing_url": landing_url,
                "apply_url": apply_url,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        product_slug = d.pop("product_slug")

        product_title = d.pop("product_title")

        commission = d.pop("commission")

        commission_type = d.pop("commission_type")

        def _parse_cookie_days(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        cookie_days = _parse_cookie_days(d.pop("cookie_days"))

        def _parse_landing_url(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        landing_url = _parse_landing_url(d.pop("landing_url"))

        def _parse_apply_url(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        apply_url = _parse_apply_url(d.pop("apply_url"))

        reseller_plugin_affiliate_programme = cls(
            product_slug=product_slug,
            product_title=product_title,
            commission=commission,
            commission_type=commission_type,
            cookie_days=cookie_days,
            landing_url=landing_url,
            apply_url=apply_url,
        )

        return reseller_plugin_affiliate_programme
