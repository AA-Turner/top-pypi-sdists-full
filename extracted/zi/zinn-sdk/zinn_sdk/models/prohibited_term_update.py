from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.prohibited_term_update_action import ProhibitedTermUpdateAction
from ..models.prohibited_term_update_match_type import ProhibitedTermUpdateMatchType
from ..types import UNSET, Unset

T = TypeVar("T", bound="ProhibitedTermUpdate")


@_attrs_define
class ProhibitedTermUpdate:
    """Any subset.

    Attributes:
        term (str | Unset):
        match_type (ProhibitedTermUpdateMatchType | Unset):
        action (ProhibitedTermUpdateAction | Unset):
        severity (str | Unset):
        normalise_evasion (bool | Unset):
        locale (str | Unset):
        note (str | Unset):
        enabled (bool | Unset):
    """

    term: str | Unset = UNSET
    match_type: ProhibitedTermUpdateMatchType | Unset = UNSET
    action: ProhibitedTermUpdateAction | Unset = UNSET
    severity: str | Unset = UNSET
    normalise_evasion: bool | Unset = UNSET
    locale: str | Unset = UNSET
    note: str | Unset = UNSET
    enabled: bool | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        term = self.term

        match_type: str | Unset = UNSET
        if not isinstance(self.match_type, Unset):
            match_type = self.match_type.value

        action: str | Unset = UNSET
        if not isinstance(self.action, Unset):
            action = self.action.value

        severity = self.severity

        normalise_evasion = self.normalise_evasion

        locale = self.locale

        note = self.note

        enabled = self.enabled

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if term is not UNSET:
            field_dict["term"] = term
        if match_type is not UNSET:
            field_dict["match_type"] = match_type
        if action is not UNSET:
            field_dict["action"] = action
        if severity is not UNSET:
            field_dict["severity"] = severity
        if normalise_evasion is not UNSET:
            field_dict["normalise_evasion"] = normalise_evasion
        if locale is not UNSET:
            field_dict["locale"] = locale
        if note is not UNSET:
            field_dict["note"] = note
        if enabled is not UNSET:
            field_dict["enabled"] = enabled

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        term = d.pop("term", UNSET)

        _match_type = d.pop("match_type", UNSET)
        match_type: ProhibitedTermUpdateMatchType | Unset
        if isinstance(_match_type, Unset):
            match_type = UNSET
        else:
            match_type = ProhibitedTermUpdateMatchType(_match_type)

        _action = d.pop("action", UNSET)
        action: ProhibitedTermUpdateAction | Unset
        if isinstance(_action, Unset):
            action = UNSET
        else:
            action = ProhibitedTermUpdateAction(_action)

        severity = d.pop("severity", UNSET)

        normalise_evasion = d.pop("normalise_evasion", UNSET)

        locale = d.pop("locale", UNSET)

        note = d.pop("note", UNSET)

        enabled = d.pop("enabled", UNSET)

        prohibited_term_update = cls(
            term=term,
            match_type=match_type,
            action=action,
            severity=severity,
            normalise_evasion=normalise_evasion,
            locale=locale,
            note=note,
            enabled=enabled,
        )

        prohibited_term_update.additional_properties = d
        return prohibited_term_update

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
