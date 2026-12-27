from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.container_import_provider import ContainerImportProvider

if TYPE_CHECKING:
    from ..models.container_import_project_list_results_item import ContainerImportProjectListResultsItem


T = TypeVar("T", bound="ContainerImportProjectList")


@_attrs_define
class ContainerImportProjectList:
    """
    Attributes:
        provider (ContainerImportProvider): The platform the project is imported from.
        results (list[ContainerImportProjectListResultsItem]):
        more (bool):
    """

    provider: ContainerImportProvider
    results: list[ContainerImportProjectListResultsItem]
    more: bool
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        provider = self.provider.value

        results = []
        for results_item_data in self.results:
            results_item = results_item_data.to_dict()
            results.append(results_item)

        more = self.more

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "provider": provider,
                "results": results,
                "more": more,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.container_import_project_list_results_item import ContainerImportProjectListResultsItem  # noqa: PLC0415

        d = dict(src_dict)
        provider = ContainerImportProvider(d.pop("provider"))

        results = []
        _results = d.pop("results")
        for results_item_data in _results:
            results_item = ContainerImportProjectListResultsItem.from_dict(results_item_data)

            results.append(results_item)

        more = d.pop("more")

        container_import_project_list = cls(
            provider=provider,
            results=results,
            more=more,
        )

        container_import_project_list.additional_properties = d
        return container_import_project_list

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
