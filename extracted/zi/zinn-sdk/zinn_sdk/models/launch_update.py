from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.launch_facts_update import LaunchFactsUpdate


T = TypeVar("T", bound="LaunchUpdate")


@_attrs_define
class LaunchUpdate:
    """
    Attributes:
        facts (LaunchFactsUpdate | Unset):
        language (str | Unset):
    """

    facts: LaunchFactsUpdate | Unset = UNSET
    language: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        facts: dict[str, Any] | Unset = UNSET
        if not isinstance(self.facts, Unset):
            facts = self.facts.to_dict()

        language = self.language

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if facts is not UNSET:
            field_dict["facts"] = facts
        if language is not UNSET:
            field_dict["language"] = language

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.launch_facts_update import LaunchFactsUpdate  # noqa: PLC0415

        d = dict(src_dict)
        _facts = d.pop("facts", UNSET)
        facts: LaunchFactsUpdate | Unset
        if isinstance(_facts, Unset):
            facts = UNSET
        else:
            facts = LaunchFactsUpdate.from_dict(_facts)

        language = d.pop("language", UNSET)

        launch_update = cls(
            facts=facts,
            language=language,
        )

        launch_update.additional_properties = d
        return launch_update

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
