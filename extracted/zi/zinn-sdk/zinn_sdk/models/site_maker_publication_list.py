from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.site_maker_auto_publish import SiteMakerAutoPublish
    from ..models.site_maker_publication import SiteMakerPublication


T = TypeVar("T", bound="SiteMakerPublicationList")


@_attrs_define
class SiteMakerPublicationList:
    """
    Attributes:
        publications (list[SiteMakerPublication]):
        auto_publish (SiteMakerAutoPublish): Whether this draft goes online by itself on a site created with
            `ai_build_id`, and how far the newest such request is.
    """

    publications: list[SiteMakerPublication]
    auto_publish: SiteMakerAutoPublish
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        publications = []
        for publications_item_data in self.publications:
            publications_item = publications_item_data.to_dict()
            publications.append(publications_item)

        auto_publish = self.auto_publish.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "publications": publications,
                "auto_publish": auto_publish,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.site_maker_auto_publish import SiteMakerAutoPublish  # noqa: PLC0415
        from ..models.site_maker_publication import SiteMakerPublication  # noqa: PLC0415

        d = dict(src_dict)
        publications = []
        _publications = d.pop("publications")
        for publications_item_data in _publications:
            publications_item = SiteMakerPublication.from_dict(publications_item_data)

            publications.append(publications_item)

        auto_publish = SiteMakerAutoPublish.from_dict(d.pop("auto_publish"))

        site_maker_publication_list = cls(
            publications=publications,
            auto_publish=auto_publish,
        )

        site_maker_publication_list.additional_properties = d
        return site_maker_publication_list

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
