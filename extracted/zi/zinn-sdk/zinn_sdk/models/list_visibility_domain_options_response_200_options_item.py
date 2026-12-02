from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.list_visibility_domain_options_response_200_options_item_source import (
    ListVisibilityDomainOptionsResponse200OptionsItemSource,
)

T = TypeVar("T", bound="ListVisibilityDomainOptionsResponse200OptionsItem")


@_attrs_define
class ListVisibilityDomainOptionsResponse200OptionsItem:
    """
    Attributes:
        domain (str):
        source (ListVisibilityDomainOptionsResponse200OptionsItemSource):
        site_id (None | UUID):
        site_name (str):
        watched (bool):
    """

    domain: str
    source: ListVisibilityDomainOptionsResponse200OptionsItemSource
    site_id: None | UUID
    site_name: str
    watched: bool
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        domain = self.domain

        source = self.source.value

        site_id: None | str
        if isinstance(self.site_id, UUID):
            site_id = str(self.site_id)
        else:
            site_id = self.site_id

        site_name = self.site_name

        watched = self.watched

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "domain": domain,
                "source": source,
                "site_id": site_id,
                "site_name": site_name,
                "watched": watched,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        domain = d.pop("domain")

        source = ListVisibilityDomainOptionsResponse200OptionsItemSource(d.pop("source"))

        def _parse_site_id(data: object) -> None | UUID:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                site_id_type_0 = UUID(data)

                return site_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | UUID, data)

        site_id = _parse_site_id(d.pop("site_id"))

        site_name = d.pop("site_name")

        watched = d.pop("watched")

        list_visibility_domain_options_response_200_options_item = cls(
            domain=domain,
            source=source,
            site_id=site_id,
            site_name=site_name,
            watched=watched,
        )

        list_visibility_domain_options_response_200_options_item.additional_properties = d
        return list_visibility_domain_options_response_200_options_item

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
