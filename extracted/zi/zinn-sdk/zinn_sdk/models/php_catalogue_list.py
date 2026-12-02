from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.page_meta import PageMeta
    from ..models.php_catalogue_event import PhpCatalogueEvent
    from ..models.php_catalogue_version import PhpCatalogueVersion


T = TypeVar("T", bound="PhpCatalogueList")


@_attrs_define
class PhpCatalogueList:
    """Cursor-paginated over the change history. `versions` is present on the **first** page only — it describes the whole
    shelf, not the page.

        Attributes:
            data (list[PhpCatalogueEvent]):
            page (PageMeta):
            versions (list[PhpCatalogueVersion] | Unset):
    """

    data: list[PhpCatalogueEvent]
    page: PageMeta
    versions: list[PhpCatalogueVersion] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        data = []
        for data_item_data in self.data:
            data_item = data_item_data.to_dict()
            data.append(data_item)

        page = self.page.to_dict()

        versions: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.versions, Unset):
            versions = []
            for versions_item_data in self.versions:
                versions_item = versions_item_data.to_dict()
                versions.append(versions_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "data": data,
                "page": page,
            }
        )
        if versions is not UNSET:
            field_dict["versions"] = versions

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.page_meta import PageMeta  # noqa: PLC0415
        from ..models.php_catalogue_event import PhpCatalogueEvent  # noqa: PLC0415
        from ..models.php_catalogue_version import PhpCatalogueVersion  # noqa: PLC0415

        d = dict(src_dict)
        data = []
        _data = d.pop("data")
        for data_item_data in _data:
            data_item = PhpCatalogueEvent.from_dict(data_item_data)

            data.append(data_item)

        page = PageMeta.from_dict(d.pop("page"))

        _versions = d.pop("versions", UNSET)
        versions: list[PhpCatalogueVersion] | Unset = UNSET
        if _versions is not UNSET:
            versions = []
            for versions_item_data in _versions:
                versions_item = PhpCatalogueVersion.from_dict(versions_item_data)

                versions.append(versions_item)

        php_catalogue_list = cls(
            data=data,
            page=page,
            versions=versions,
        )

        php_catalogue_list.additional_properties = d
        return php_catalogue_list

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
