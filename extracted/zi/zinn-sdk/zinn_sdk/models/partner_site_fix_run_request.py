from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define

from ..models.partner_site_fix_run_request_code import PartnerSiteFixRunRequestCode

if TYPE_CHECKING:
    from ..models.partner_site_fix_run_request_current import PartnerSiteFixRunRequestCurrent


T = TypeVar("T", bound="PartnerSiteFixRunRequest")


@_attrs_define
class PartnerSiteFixRunRequest:
    """
    Attributes:
        order_ref (str): V1's order id; one run per order.
        code (PartnerSiteFixRunRequestCode):
        site_url (str): The bought site, e.g. https://example.com/.
        current (PartnerSiteFixRunRequestCurrent): Probe files keyed by path relative to the site root.
    """

    order_ref: str
    code: PartnerSiteFixRunRequestCode
    site_url: str
    current: PartnerSiteFixRunRequestCurrent

    def to_dict(self) -> dict[str, Any]:
        order_ref = self.order_ref

        code = self.code.value

        site_url = self.site_url

        current = self.current.to_dict()

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "order_ref": order_ref,
                "code": code,
                "site_url": site_url,
                "current": current,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.partner_site_fix_run_request_current import PartnerSiteFixRunRequestCurrent  # noqa: PLC0415

        d = dict(src_dict)
        order_ref = d.pop("order_ref")

        code = PartnerSiteFixRunRequestCode(d.pop("code"))

        site_url = d.pop("site_url")

        current = PartnerSiteFixRunRequestCurrent.from_dict(d.pop("current"))

        partner_site_fix_run_request = cls(
            order_ref=order_ref,
            code=code,
            site_url=site_url,
            current=current,
        )

        return partner_site_fix_run_request
