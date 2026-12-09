from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="ChatAgentsOverviewSitesItem")


@_attrs_define
class ChatAgentsOverviewSitesItem:
    """
    Attributes:
        site_id (UUID):
        domain (str):
        questions (int):
        answered (int):
        declined (int):
        leads (int):
    """

    site_id: UUID
    domain: str
    questions: int
    answered: int
    declined: int
    leads: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        site_id = str(self.site_id)

        domain = self.domain

        questions = self.questions

        answered = self.answered

        declined = self.declined

        leads = self.leads

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "site_id": site_id,
                "domain": domain,
                "questions": questions,
                "answered": answered,
                "declined": declined,
                "leads": leads,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        site_id = UUID(d.pop("site_id"))

        domain = d.pop("domain")

        questions = d.pop("questions")

        answered = d.pop("answered")

        declined = d.pop("declined")

        leads = d.pop("leads")

        chat_agents_overview_sites_item = cls(
            site_id=site_id,
            domain=domain,
            questions=questions,
            answered=answered,
            declined=declined,
            leads=leads,
        )

        chat_agents_overview_sites_item.additional_properties = d
        return chat_agents_overview_sites_item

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
