from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.social_inbox_rule_kinds_item import SocialInboxRuleKindsItem
from ..models.social_inbox_rule_match import SocialInboxRuleMatch

T = TypeVar("T", bound="SocialInboxRule")


@_attrs_define
class SocialInboxRule:
    """
    Attributes:
        id (UUID):
        name (str):
        keywords (list[str]): Matched case-insensitively inside the message text.
        match (SocialInboxRuleMatch): "every" answers every message the kinds cover (an away message); any/all need a
            keyword.
        kinds (list[SocialInboxRuleKindsItem]): Empty = every kind except review; a rule answers reviews only when it
            names review (row 25).
        connection_id (None | UUID): One covered account; null = every covered account.
        text (str):
        active (bool):
        fired_count (int):
        last_fired_at (datetime.datetime | None):
        created_at (datetime.datetime):
    """

    id: UUID
    name: str
    keywords: list[str]
    match: SocialInboxRuleMatch
    kinds: list[SocialInboxRuleKindsItem]
    connection_id: None | UUID
    text: str
    active: bool
    fired_count: int
    last_fired_at: datetime.datetime | None
    created_at: datetime.datetime
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        name = self.name

        keywords = self.keywords

        match = self.match.value

        kinds = []
        for kinds_item_data in self.kinds:
            kinds_item = kinds_item_data.value
            kinds.append(kinds_item)

        connection_id: None | str
        if isinstance(self.connection_id, UUID):
            connection_id = str(self.connection_id)
        else:
            connection_id = self.connection_id

        text = self.text

        active = self.active

        fired_count = self.fired_count

        last_fired_at: None | str
        if isinstance(self.last_fired_at, datetime.datetime):
            last_fired_at = self.last_fired_at.isoformat()
        else:
            last_fired_at = self.last_fired_at

        created_at = self.created_at.isoformat()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "name": name,
                "keywords": keywords,
                "match": match,
                "kinds": kinds,
                "connection_id": connection_id,
                "text": text,
                "active": active,
                "fired_count": fired_count,
                "last_fired_at": last_fired_at,
                "created_at": created_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        name = d.pop("name")

        keywords = cast(list[str], d.pop("keywords"))

        match = SocialInboxRuleMatch(d.pop("match"))

        kinds = []
        _kinds = d.pop("kinds")
        for kinds_item_data in _kinds:
            kinds_item = SocialInboxRuleKindsItem(kinds_item_data)

            kinds.append(kinds_item)

        def _parse_connection_id(data: object) -> None | UUID:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                connection_id_type_0 = UUID(data)

                return connection_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | UUID, data)

        connection_id = _parse_connection_id(d.pop("connection_id"))

        text = d.pop("text")

        active = d.pop("active")

        fired_count = d.pop("fired_count")

        def _parse_last_fired_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                last_fired_at_type_0 = datetime.datetime.fromisoformat(data)

                return last_fired_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        last_fired_at = _parse_last_fired_at(d.pop("last_fired_at"))

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        social_inbox_rule = cls(
            id=id,
            name=name,
            keywords=keywords,
            match=match,
            kinds=kinds,
            connection_id=connection_id,
            text=text,
            active=active,
            fired_count=fired_count,
            last_fired_at=last_fired_at,
            created_at=created_at,
        )

        social_inbox_rule.additional_properties = d
        return social_inbox_rule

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
