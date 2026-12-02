from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.prohibited_term_action import ProhibitedTermAction
from ..models.prohibited_term_match_type import ProhibitedTermMatchType
from ..types import UNSET, Unset

T = TypeVar("T", bound="ProhibitedTerm")


@_attrs_define
class ProhibitedTerm:
    """
    Attributes:
        id (UUID):
        term (str):
        match_type (ProhibitedTermMatchType):
        action (ProhibitedTermAction): `flag` is first-class, not a courtesy: an ambiguous term routes to a human, and a
            human costs ten seconds. A wrongly-rejected legitimate seller costs a support ticket and a lost listing, and
            most of them never tell us.
        enabled (bool):
        marketplace_id (None | Unset | UUID): Null means every vertical, which is the default. A scoped row lets a word
            be blocked in Domains and allowed in Guest-Post (docs/10 §0a).
        severity (str | Unset):  Example: adult.
        normalise_evasion (bool | Unset): Fold leetspeak and confusables (`p0rn`, `pоrn` with a Cyrillic о). Off by
            default, because normalisation also INCREASES false positives — which is why it pairs with `flag`.
        locale (str | Unset): Blank means language-independent.
        note (str | Unset):
    """

    id: UUID
    term: str
    match_type: ProhibitedTermMatchType
    action: ProhibitedTermAction
    enabled: bool
    marketplace_id: None | Unset | UUID = UNSET
    severity: str | Unset = UNSET
    normalise_evasion: bool | Unset = UNSET
    locale: str | Unset = UNSET
    note: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        term = self.term

        match_type = self.match_type.value

        action = self.action.value

        enabled = self.enabled

        marketplace_id: None | str | Unset
        if isinstance(self.marketplace_id, Unset):
            marketplace_id = UNSET
        elif isinstance(self.marketplace_id, UUID):
            marketplace_id = str(self.marketplace_id)
        else:
            marketplace_id = self.marketplace_id

        severity = self.severity

        normalise_evasion = self.normalise_evasion

        locale = self.locale

        note = self.note

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "term": term,
                "match_type": match_type,
                "action": action,
                "enabled": enabled,
            }
        )
        if marketplace_id is not UNSET:
            field_dict["marketplace_id"] = marketplace_id
        if severity is not UNSET:
            field_dict["severity"] = severity
        if normalise_evasion is not UNSET:
            field_dict["normalise_evasion"] = normalise_evasion
        if locale is not UNSET:
            field_dict["locale"] = locale
        if note is not UNSET:
            field_dict["note"] = note

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        term = d.pop("term")

        match_type = ProhibitedTermMatchType(d.pop("match_type"))

        action = ProhibitedTermAction(d.pop("action"))

        enabled = d.pop("enabled")

        def _parse_marketplace_id(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                marketplace_id_type_0 = UUID(data)

                return marketplace_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        marketplace_id = _parse_marketplace_id(d.pop("marketplace_id", UNSET))

        severity = d.pop("severity", UNSET)

        normalise_evasion = d.pop("normalise_evasion", UNSET)

        locale = d.pop("locale", UNSET)

        note = d.pop("note", UNSET)

        prohibited_term = cls(
            id=id,
            term=term,
            match_type=match_type,
            action=action,
            enabled=enabled,
            marketplace_id=marketplace_id,
            severity=severity,
            normalise_evasion=normalise_evasion,
            locale=locale,
            note=note,
        )

        prohibited_term.additional_properties = d
        return prohibited_term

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
