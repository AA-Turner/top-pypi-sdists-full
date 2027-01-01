from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, BinaryIO, TextIO, TYPE_CHECKING, Generator

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

from typing import cast

if TYPE_CHECKING:
  from ..models.facet_counts_item import FacetCountsItem





T = TypeVar("T", bound="ServerEventFacets")



@_attrs_define
class ServerEventFacets:
    """ 
        Attributes:
            severity (list[FacetCountsItem]):
            subject (list[FacetCountsItem]):
            initiator (list[FacetCountsItem]):
            repo (list[FacetCountsItem]):
            window (list[FacetCountsItem]):
     """

    severity: list[FacetCountsItem]
    subject: list[FacetCountsItem]
    initiator: list[FacetCountsItem]
    repo: list[FacetCountsItem]
    window: list[FacetCountsItem]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)





    def to_dict(self) -> dict[str, Any]:
        from ..models.facet_counts_item import FacetCountsItem # noqa: PLC0415
        severity = []
        for componentsschemas_facet_counts_item_data in self.severity:
            componentsschemas_facet_counts_item = componentsschemas_facet_counts_item_data.to_dict()
            severity.append(componentsschemas_facet_counts_item)



        subject = []
        for componentsschemas_facet_counts_item_data in self.subject:
            componentsschemas_facet_counts_item = componentsschemas_facet_counts_item_data.to_dict()
            subject.append(componentsschemas_facet_counts_item)



        initiator = []
        for componentsschemas_facet_counts_item_data in self.initiator:
            componentsschemas_facet_counts_item = componentsschemas_facet_counts_item_data.to_dict()
            initiator.append(componentsschemas_facet_counts_item)



        repo = []
        for componentsschemas_facet_counts_item_data in self.repo:
            componentsschemas_facet_counts_item = componentsschemas_facet_counts_item_data.to_dict()
            repo.append(componentsschemas_facet_counts_item)



        window = []
        for componentsschemas_facet_counts_item_data in self.window:
            componentsschemas_facet_counts_item = componentsschemas_facet_counts_item_data.to_dict()
            window.append(componentsschemas_facet_counts_item)




        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({
            "severity": severity,
            "subject": subject,
            "initiator": initiator,
            "repo": repo,
            "window": window,
        })

        return field_dict



    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.facet_counts_item import FacetCountsItem # noqa: PLC0415
        d = dict(src_dict)
        severity = []
        _severity = d.pop("severity")
        for componentsschemas_facet_counts_item_data in (_severity):
            componentsschemas_facet_counts_item = FacetCountsItem.from_dict(componentsschemas_facet_counts_item_data)



            severity.append(componentsschemas_facet_counts_item)


        subject = []
        _subject = d.pop("subject")
        for componentsschemas_facet_counts_item_data in (_subject):
            componentsschemas_facet_counts_item = FacetCountsItem.from_dict(componentsschemas_facet_counts_item_data)



            subject.append(componentsschemas_facet_counts_item)


        initiator = []
        _initiator = d.pop("initiator")
        for componentsschemas_facet_counts_item_data in (_initiator):
            componentsschemas_facet_counts_item = FacetCountsItem.from_dict(componentsschemas_facet_counts_item_data)



            initiator.append(componentsschemas_facet_counts_item)


        repo = []
        _repo = d.pop("repo")
        for componentsschemas_facet_counts_item_data in (_repo):
            componentsschemas_facet_counts_item = FacetCountsItem.from_dict(componentsschemas_facet_counts_item_data)



            repo.append(componentsschemas_facet_counts_item)


        window = []
        _window = d.pop("window")
        for componentsschemas_facet_counts_item_data in (_window):
            componentsschemas_facet_counts_item = FacetCountsItem.from_dict(componentsschemas_facet_counts_item_data)



            window.append(componentsschemas_facet_counts_item)


        server_event_facets = cls(
            severity=severity,
            subject=subject,
            initiator=initiator,
            repo=repo,
            window=window,
        )


        server_event_facets.additional_properties = d
        return server_event_facets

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
