from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define

from ..models.word_press_component_risk_kind import WordPressComponentRiskKind

if TYPE_CHECKING:
    from ..models.word_press_advisory import WordPressAdvisory


T = TypeVar("T", bound="WordPressComponentRisk")


@_attrs_define
class WordPressComponentRisk:
    """One installed plugin or theme, and what is known about its version.

    Attributes:
        kind (WordPressComponentRiskKind):
        name (str): The component's slug, as WordPress knows it.
        version (str): The version installed here.
        checked (bool): ⛔⛔ `false` means **we could not assess this**, not "nothing found". A client MUST NOT render an
            unchecked row as clean.
        severity (str): The worst severity among `advisories`, or `""`.
        advisories (list[WordPressAdvisory]):
    """

    kind: WordPressComponentRiskKind
    name: str
    version: str
    checked: bool
    severity: str
    advisories: list[WordPressAdvisory]

    def to_dict(self) -> dict[str, Any]:
        kind = self.kind.value

        name = self.name

        version = self.version

        checked = self.checked

        severity = self.severity

        advisories = []
        for advisories_item_data in self.advisories:
            advisories_item = advisories_item_data.to_dict()
            advisories.append(advisories_item)

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "kind": kind,
                "name": name,
                "version": version,
                "checked": checked,
                "severity": severity,
                "advisories": advisories,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.word_press_advisory import WordPressAdvisory  # noqa: PLC0415

        d = dict(src_dict)
        kind = WordPressComponentRiskKind(d.pop("kind"))

        name = d.pop("name")

        version = d.pop("version")

        checked = d.pop("checked")

        severity = d.pop("severity")

        advisories = []
        _advisories = d.pop("advisories")
        for advisories_item_data in _advisories:
            advisories_item = WordPressAdvisory.from_dict(advisories_item_data)

            advisories.append(advisories_item)

        word_press_component_risk = cls(
            kind=kind,
            name=name,
            version=version,
            checked=checked,
            severity=severity,
            advisories=advisories,
        )

        return word_press_component_risk
