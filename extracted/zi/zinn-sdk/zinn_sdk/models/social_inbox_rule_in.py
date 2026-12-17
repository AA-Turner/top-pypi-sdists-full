from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.social_inbox_rule_in_kinds_item import SocialInboxRuleInKindsItem
from ..models.social_inbox_rule_in_match import SocialInboxRuleInMatch
from ..types import UNSET, Unset

T = TypeVar("T", bound="SocialInboxRuleIn")


@_attrs_define
class SocialInboxRuleIn:
    """
    Attributes:
        name (str):
        text (str):
        org_id (UUID | Unset): The workspace; defaults to the caller's.
        keywords (list[str] | Unset): Matched case-insensitively inside the message text.
        match (SocialInboxRuleInMatch | Unset): "every" answers every message the kinds cover (an away message); any/all
            need a keyword.
        kinds (list[SocialInboxRuleInKindsItem] | Unset): Empty = every kind except review; a rule answers reviews only
            when it names review (row 25).
        connection_id (None | Unset | UUID): One covered account; null = every covered account.
    """

    name: str
    text: str
    org_id: UUID | Unset = UNSET
    keywords: list[str] | Unset = UNSET
    match: SocialInboxRuleInMatch | Unset = UNSET
    kinds: list[SocialInboxRuleInKindsItem] | Unset = UNSET
    connection_id: None | Unset | UUID = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        name = self.name

        text = self.text

        org_id: str | Unset = UNSET
        if not isinstance(self.org_id, Unset):
            org_id = str(self.org_id)

        keywords: list[str] | Unset = UNSET
        if not isinstance(self.keywords, Unset):
            keywords = self.keywords

        match: str | Unset = UNSET
        if not isinstance(self.match, Unset):
            match = self.match.value

        kinds: list[str] | Unset = UNSET
        if not isinstance(self.kinds, Unset):
            kinds = []
            for kinds_item_data in self.kinds:
                kinds_item = kinds_item_data.value
                kinds.append(kinds_item)

        connection_id: None | str | Unset
        if isinstance(self.connection_id, Unset):
            connection_id = UNSET
        elif isinstance(self.connection_id, UUID):
            connection_id = str(self.connection_id)
        else:
            connection_id = self.connection_id

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "name": name,
                "text": text,
            }
        )
        if org_id is not UNSET:
            field_dict["org_id"] = org_id
        if keywords is not UNSET:
            field_dict["keywords"] = keywords
        if match is not UNSET:
            field_dict["match"] = match
        if kinds is not UNSET:
            field_dict["kinds"] = kinds
        if connection_id is not UNSET:
            field_dict["connection_id"] = connection_id

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        name = d.pop("name")

        text = d.pop("text")

        _org_id = d.pop("org_id", UNSET)
        org_id: UUID | Unset
        if isinstance(_org_id, Unset):
            org_id = UNSET
        else:
            org_id = UUID(_org_id)

        keywords = cast(list[str], d.pop("keywords", UNSET))

        _match = d.pop("match", UNSET)
        match: SocialInboxRuleInMatch | Unset
        if isinstance(_match, Unset):
            match = UNSET
        else:
            match = SocialInboxRuleInMatch(_match)

        _kinds = d.pop("kinds", UNSET)
        kinds: list[SocialInboxRuleInKindsItem] | Unset = UNSET
        if _kinds is not UNSET:
            kinds = []
            for kinds_item_data in _kinds:
                kinds_item = SocialInboxRuleInKindsItem(kinds_item_data)

                kinds.append(kinds_item)

        def _parse_connection_id(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                connection_id_type_0 = UUID(data)

                return connection_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        connection_id = _parse_connection_id(d.pop("connection_id", UNSET))

        social_inbox_rule_in = cls(
            name=name,
            text=text,
            org_id=org_id,
            keywords=keywords,
            match=match,
            kinds=kinds,
            connection_id=connection_id,
        )

        social_inbox_rule_in.additional_properties = d
        return social_inbox_rule_in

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
