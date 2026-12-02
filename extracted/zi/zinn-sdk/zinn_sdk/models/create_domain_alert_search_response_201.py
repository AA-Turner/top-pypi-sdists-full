from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.domain_alert_search import DomainAlertSearch


T = TypeVar("T", bound="CreateDomainAlertSearchResponse201")


@_attrs_define
class CreateDomainAlertSearchResponse201:
    """
    Attributes:
        search (DomainAlertSearch): A saved aged-domain search (Q321).
    """

    search: DomainAlertSearch
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        search = self.search.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "search": search,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.domain_alert_search import DomainAlertSearch  # noqa: PLC0415

        d = dict(src_dict)
        search = DomainAlertSearch.from_dict(d.pop("search"))

        create_domain_alert_search_response_201 = cls(
            search=search,
        )

        create_domain_alert_search_response_201.additional_properties = d
        return create_domain_alert_search_response_201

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
