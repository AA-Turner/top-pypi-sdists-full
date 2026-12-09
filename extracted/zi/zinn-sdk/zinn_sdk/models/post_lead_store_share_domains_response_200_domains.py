from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.post_lead_store_share_domains_response_200_domains_additional_property import (
        PostLeadStoreShareDomainsResponse200DomainsAdditionalProperty,
    )


T = TypeVar("T", bound="PostLeadStoreShareDomainsResponse200Domains")


@_attrs_define
class PostLeadStoreShareDomainsResponse200Domains:
    additional_properties: dict[str, PostLeadStoreShareDomainsResponse200DomainsAdditionalProperty] = _attrs_field(
        init=False, factory=dict
    )

    def to_dict(self) -> dict[str, Any]:

        field_dict: dict[str, Any] = {}
        for prop_name, prop in self.additional_properties.items():
            field_dict[prop_name] = prop.to_dict()

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.post_lead_store_share_domains_response_200_domains_additional_property import (
            PostLeadStoreShareDomainsResponse200DomainsAdditionalProperty,  # noqa: PLC0415
        )

        d = dict(src_dict)
        post_lead_store_share_domains_response_200_domains = cls()

        additional_properties = {}
        for prop_name, prop_dict in d.items():
            additional_property = PostLeadStoreShareDomainsResponse200DomainsAdditionalProperty.from_dict(prop_dict)

            additional_properties[prop_name] = additional_property

        post_lead_store_share_domains_response_200_domains.additional_properties = additional_properties
        return post_lead_store_share_domains_response_200_domains

    @property
    def additional_keys(self) -> list[str]:
        return list(self.additional_properties.keys())

    def __getitem__(self, key: str) -> PostLeadStoreShareDomainsResponse200DomainsAdditionalProperty:
        return self.additional_properties[key]

    def __setitem__(self, key: str, value: PostLeadStoreShareDomainsResponse200DomainsAdditionalProperty) -> None:
        self.additional_properties[key] = value

    def __delitem__(self, key: str) -> None:
        del self.additional_properties[key]

    def __contains__(self, key: str) -> bool:
        return key in self.additional_properties
