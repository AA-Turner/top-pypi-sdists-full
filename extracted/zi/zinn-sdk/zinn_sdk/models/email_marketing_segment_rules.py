from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.email_marketing_segment_rules_match import EmailMarketingSegmentRulesMatch
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.email_marketing_segment_rule import EmailMarketingSegmentRule


T = TypeVar("T", bound="EmailMarketingSegmentRules")


@_attrs_define
class EmailMarketingSegmentRules:
    """
    Attributes:
        match (EmailMarketingSegmentRulesMatch | Unset): `all` = every rule must hold; `any` = at least one. Default:
            EmailMarketingSegmentRulesMatch.ALL.
        rules (list[EmailMarketingSegmentRule] | Unset):
    """

    match: EmailMarketingSegmentRulesMatch | Unset = EmailMarketingSegmentRulesMatch.ALL
    rules: list[EmailMarketingSegmentRule] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        match: str | Unset = UNSET
        if not isinstance(self.match, Unset):
            match = self.match.value

        rules: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.rules, Unset):
            rules = []
            for rules_item_data in self.rules:
                rules_item = rules_item_data.to_dict()
                rules.append(rules_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if match is not UNSET:
            field_dict["match"] = match
        if rules is not UNSET:
            field_dict["rules"] = rules

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.email_marketing_segment_rule import EmailMarketingSegmentRule  # noqa: PLC0415

        d = dict(src_dict)
        _match = d.pop("match", UNSET)
        match: EmailMarketingSegmentRulesMatch | Unset
        if isinstance(_match, Unset):
            match = UNSET
        else:
            match = EmailMarketingSegmentRulesMatch(_match)

        _rules = d.pop("rules", UNSET)
        rules: list[EmailMarketingSegmentRule] | Unset = UNSET
        if _rules is not UNSET:
            rules = []
            for rules_item_data in _rules:
                rules_item = EmailMarketingSegmentRule.from_dict(rules_item_data)

                rules.append(rules_item)

        email_marketing_segment_rules = cls(
            match=match,
            rules=rules,
        )

        email_marketing_segment_rules.additional_properties = d
        return email_marketing_segment_rules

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
