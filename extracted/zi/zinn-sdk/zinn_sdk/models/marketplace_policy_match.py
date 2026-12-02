from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.marketplace_policy_match_action import MarketplacePolicyMatchAction
from ..types import UNSET, Unset

T = TypeVar("T", bound="MarketplacePolicyMatch")


@_attrs_define
class MarketplacePolicyMatch:
    """One content-policy term firing on one part of a listing (docs/10 §0a). Frozen onto the review row at submit time,
    never re-scanned when the reviewer opens it — a term edited in between would otherwise change what the reviewer is
    told the vendor did.

        Attributes:
            term (str):
            action (MarketplacePolicyMatchAction):
            surface (str): Where it fired — `title`, `summary`, `slug`, `domain`, `field:<key>`.
            term_id (str | Unset):
            severity (str | Unset):  Example: adult.
            excerpt (str | Unset): The surrounding text AS THE VENDOR TYPED IT, not our casefolded copy. A reviewer decides
                from the sentence, and showing them our normalised form makes an innocent listing look doctored.
    """

    term: str
    action: MarketplacePolicyMatchAction
    surface: str
    term_id: str | Unset = UNSET
    severity: str | Unset = UNSET
    excerpt: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        term = self.term

        action = self.action.value

        surface = self.surface

        term_id = self.term_id

        severity = self.severity

        excerpt = self.excerpt

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "term": term,
                "action": action,
                "surface": surface,
            }
        )
        if term_id is not UNSET:
            field_dict["term_id"] = term_id
        if severity is not UNSET:
            field_dict["severity"] = severity
        if excerpt is not UNSET:
            field_dict["excerpt"] = excerpt

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        term = d.pop("term")

        action = MarketplacePolicyMatchAction(d.pop("action"))

        surface = d.pop("surface")

        term_id = d.pop("term_id", UNSET)

        severity = d.pop("severity", UNSET)

        excerpt = d.pop("excerpt", UNSET)

        marketplace_policy_match = cls(
            term=term,
            action=action,
            surface=surface,
            term_id=term_id,
            severity=severity,
            excerpt=excerpt,
        )

        marketplace_policy_match.additional_properties = d
        return marketplace_policy_match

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
