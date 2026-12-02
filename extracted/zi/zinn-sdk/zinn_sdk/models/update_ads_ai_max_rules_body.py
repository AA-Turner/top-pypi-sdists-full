from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.update_ads_ai_max_rules_body_rules_type_0 import UpdateAdsAiMaxRulesBodyRulesType0


T = TypeVar("T", bound="UpdateAdsAiMaxRulesBody")


@_attrs_define
class UpdateAdsAiMaxRulesBody:
    """
    Attributes:
        rules (None | UpdateAdsAiMaxRulesBodyRulesType0):
    """

    rules: None | UpdateAdsAiMaxRulesBodyRulesType0
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.update_ads_ai_max_rules_body_rules_type_0 import UpdateAdsAiMaxRulesBodyRulesType0  # noqa: PLC0415

        rules: dict[str, Any] | None
        if isinstance(self.rules, UpdateAdsAiMaxRulesBodyRulesType0):
            rules = self.rules.to_dict()
        else:
            rules = self.rules

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "rules": rules,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.update_ads_ai_max_rules_body_rules_type_0 import UpdateAdsAiMaxRulesBodyRulesType0  # noqa: PLC0415

        d = dict(src_dict)

        def _parse_rules(data: object) -> None | UpdateAdsAiMaxRulesBodyRulesType0:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                rules_type_0 = UpdateAdsAiMaxRulesBodyRulesType0.from_dict(data)

                return rules_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | UpdateAdsAiMaxRulesBodyRulesType0, data)

        rules = _parse_rules(d.pop("rules"))

        update_ads_ai_max_rules_body = cls(
            rules=rules,
        )

        update_ads_ai_max_rules_body.additional_properties = d
        return update_ads_ai_max_rules_body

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
