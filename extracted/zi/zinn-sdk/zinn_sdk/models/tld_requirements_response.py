from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.tld_requirements import TldRequirements
    from ..models.tld_requirements_response_sources import TldRequirementsResponseSources


T = TypeVar("T", bound="TldRequirementsResponse")


@_attrs_define
class TldRequirementsResponse:
    """
    Attributes:
        tlds (list[TldRequirements]):
        sources (TldRequirementsResponseSources): Where and when the registry data was read (API, knowledge base,
            curated rules).
    """

    tlds: list[TldRequirements]
    sources: TldRequirementsResponseSources
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        tlds = []
        for tlds_item_data in self.tlds:
            tlds_item = tlds_item_data.to_dict()
            tlds.append(tlds_item)

        sources = self.sources.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "tlds": tlds,
                "sources": sources,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.tld_requirements import TldRequirements  # noqa: PLC0415
        from ..models.tld_requirements_response_sources import TldRequirementsResponseSources  # noqa: PLC0415

        d = dict(src_dict)
        tlds = []
        _tlds = d.pop("tlds")
        for tlds_item_data in _tlds:
            tlds_item = TldRequirements.from_dict(tlds_item_data)

            tlds.append(tlds_item)

        sources = TldRequirementsResponseSources.from_dict(d.pop("sources"))

        tld_requirements_response = cls(
            tlds=tlds,
            sources=sources,
        )

        tld_requirements_response.additional_properties = d
        return tld_requirements_response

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
