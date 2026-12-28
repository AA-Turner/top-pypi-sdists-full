from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.email_marketing_segment_match import EmailMarketingSegmentMatch
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.email_marketing_segment_rule import EmailMarketingSegmentRule


T = TypeVar("T", bound="EmailMarketingSegment")


@_attrs_define
class EmailMarketingSegment:
    """
    Attributes:
        id (UUID):
        name (str):
        match (EmailMarketingSegmentMatch):
        rules (list[EmailMarketingSegmentRule]):
        created_at (datetime.datetime):
        updated_at (datetime.datetime):
        contacts (int | Unset): Contacts matching now (single reads and writes only).
    """

    id: UUID
    name: str
    match: EmailMarketingSegmentMatch
    rules: list[EmailMarketingSegmentRule]
    created_at: datetime.datetime
    updated_at: datetime.datetime
    contacts: int | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        name = self.name

        match = self.match.value

        rules = []
        for rules_item_data in self.rules:
            rules_item = rules_item_data.to_dict()
            rules.append(rules_item)

        created_at = self.created_at.isoformat()

        updated_at = self.updated_at.isoformat()

        contacts = self.contacts

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "name": name,
                "match": match,
                "rules": rules,
                "created_at": created_at,
                "updated_at": updated_at,
            }
        )
        if contacts is not UNSET:
            field_dict["contacts"] = contacts

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.email_marketing_segment_rule import EmailMarketingSegmentRule  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        name = d.pop("name")

        match = EmailMarketingSegmentMatch(d.pop("match"))

        rules = []
        _rules = d.pop("rules")
        for rules_item_data in _rules:
            rules_item = EmailMarketingSegmentRule.from_dict(rules_item_data)

            rules.append(rules_item)

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        updated_at = datetime.datetime.fromisoformat(d.pop("updated_at"))

        contacts = d.pop("contacts", UNSET)

        email_marketing_segment = cls(
            id=id,
            name=name,
            match=match,
            rules=rules,
            created_at=created_at,
            updated_at=updated_at,
            contacts=contacts,
        )

        email_marketing_segment.additional_properties = d
        return email_marketing_segment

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
