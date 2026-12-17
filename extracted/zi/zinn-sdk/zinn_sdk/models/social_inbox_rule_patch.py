from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.social_inbox_rule_patch_kinds_item import SocialInboxRulePatchKindsItem
from ..models.social_inbox_rule_patch_match import SocialInboxRulePatchMatch
from ..types import UNSET, Unset

T = TypeVar("T", bound="SocialInboxRulePatch")


@_attrs_define
class SocialInboxRulePatch:
    """
    Attributes:
        name (str | Unset):
        keywords (list[str] | Unset): Matched case-insensitively inside the message text.
        match (SocialInboxRulePatchMatch | Unset): "every" answers every message the kinds cover (an away message);
            any/all need a keyword.
        kinds (list[SocialInboxRulePatchKindsItem] | Unset): Empty = every kind except review; a rule answers reviews
            only when it names review (row 25).
        connection_id (None | Unset | UUID): One covered account; null = every covered account.
        text (str | Unset):
        active (bool | Unset):
    """

    name: str | Unset = UNSET
    keywords: list[str] | Unset = UNSET
    match: SocialInboxRulePatchMatch | Unset = UNSET
    kinds: list[SocialInboxRulePatchKindsItem] | Unset = UNSET
    connection_id: None | Unset | UUID = UNSET
    text: str | Unset = UNSET
    active: bool | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        name = self.name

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

        text = self.text

        active = self.active

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if name is not UNSET:
            field_dict["name"] = name
        if keywords is not UNSET:
            field_dict["keywords"] = keywords
        if match is not UNSET:
            field_dict["match"] = match
        if kinds is not UNSET:
            field_dict["kinds"] = kinds
        if connection_id is not UNSET:
            field_dict["connection_id"] = connection_id
        if text is not UNSET:
            field_dict["text"] = text
        if active is not UNSET:
            field_dict["active"] = active

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        name = d.pop("name", UNSET)

        keywords = cast(list[str], d.pop("keywords", UNSET))

        _match = d.pop("match", UNSET)
        match: SocialInboxRulePatchMatch | Unset
        if isinstance(_match, Unset):
            match = UNSET
        else:
            match = SocialInboxRulePatchMatch(_match)

        _kinds = d.pop("kinds", UNSET)
        kinds: list[SocialInboxRulePatchKindsItem] | Unset = UNSET
        if _kinds is not UNSET:
            kinds = []
            for kinds_item_data in _kinds:
                kinds_item = SocialInboxRulePatchKindsItem(kinds_item_data)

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

        text = d.pop("text", UNSET)

        active = d.pop("active", UNSET)

        social_inbox_rule_patch = cls(
            name=name,
            keywords=keywords,
            match=match,
            kinds=kinds,
            connection_id=connection_id,
            text=text,
            active=active,
        )

        social_inbox_rule_patch.additional_properties = d
        return social_inbox_rule_patch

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
