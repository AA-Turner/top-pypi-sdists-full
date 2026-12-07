from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.word_press_network_site_mapping_status import WordPressNetworkSiteMappingStatus

if TYPE_CHECKING:
    from ..models.word_press_network_site_mapping_dns import WordPressNetworkSiteMappingDns


T = TypeVar("T", bound="WordPressNetworkSiteMapping")


@_attrs_define
class WordPressNetworkSiteMapping:
    """A request to serve a multisite sub-site on its own domain; the box steps run as a job.

    Attributes:
        id (UUID):
        blog_id (int):  Example: 2.
        domain (str):  Example: shop.example.com.
        status (WordPressNetworkSiteMappingStatus):
        detail (str): Why it failed (empty unless failed).
        dns (WordPressNetworkSiteMappingDns):
        updated_at (datetime.datetime):
    """

    id: UUID
    blog_id: int
    domain: str
    status: WordPressNetworkSiteMappingStatus
    detail: str
    dns: WordPressNetworkSiteMappingDns
    updated_at: datetime.datetime
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        blog_id = self.blog_id

        domain = self.domain

        status = self.status.value

        detail = self.detail

        dns = self.dns.to_dict()

        updated_at = self.updated_at.isoformat()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "blog_id": blog_id,
                "domain": domain,
                "status": status,
                "detail": detail,
                "dns": dns,
                "updated_at": updated_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.word_press_network_site_mapping_dns import WordPressNetworkSiteMappingDns  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        blog_id = d.pop("blog_id")

        domain = d.pop("domain")

        status = WordPressNetworkSiteMappingStatus(d.pop("status"))

        detail = d.pop("detail")

        dns = WordPressNetworkSiteMappingDns.from_dict(d.pop("dns"))

        updated_at = datetime.datetime.fromisoformat(d.pop("updated_at"))

        word_press_network_site_mapping = cls(
            id=id,
            blog_id=blog_id,
            domain=domain,
            status=status,
            detail=detail,
            dns=dns,
            updated_at=updated_at,
        )

        word_press_network_site_mapping.additional_properties = d
        return word_press_network_site_mapping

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
