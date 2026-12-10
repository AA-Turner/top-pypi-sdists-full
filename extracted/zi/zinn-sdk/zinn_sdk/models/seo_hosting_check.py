from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.seo_hosting_part import SeoHostingPart


T = TypeVar("T", bound="SeoHostingCheck")


@_attrs_define
class SeoHostingCheck:
    """
    Attributes:
        domain (str): The normalised domain (no scheme, no www).
        site (SeoHostingPart):
        dns (SeoHostingPart):
        mail (SeoHostingPart):
        fully_hosted (bool):
        checked_at (datetime.datetime):
    """

    domain: str
    site: SeoHostingPart
    dns: SeoHostingPart
    mail: SeoHostingPart
    fully_hosted: bool
    checked_at: datetime.datetime
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        domain = self.domain

        site = self.site.to_dict()

        dns = self.dns.to_dict()

        mail = self.mail.to_dict()

        fully_hosted = self.fully_hosted

        checked_at = self.checked_at.isoformat()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "domain": domain,
                "site": site,
                "dns": dns,
                "mail": mail,
                "fully_hosted": fully_hosted,
                "checked_at": checked_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.seo_hosting_part import SeoHostingPart  # noqa: PLC0415

        d = dict(src_dict)
        domain = d.pop("domain")

        site = SeoHostingPart.from_dict(d.pop("site"))

        dns = SeoHostingPart.from_dict(d.pop("dns"))

        mail = SeoHostingPart.from_dict(d.pop("mail"))

        fully_hosted = d.pop("fully_hosted")

        checked_at = datetime.datetime.fromisoformat(d.pop("checked_at"))

        seo_hosting_check = cls(
            domain=domain,
            site=site,
            dns=dns,
            mail=mail,
            fully_hosted=fully_hosted,
            checked_at=checked_at,
        )

        seo_hosting_check.additional_properties = d
        return seo_hosting_check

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
