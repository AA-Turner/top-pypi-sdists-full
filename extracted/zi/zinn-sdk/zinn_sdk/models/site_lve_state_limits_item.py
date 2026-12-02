from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

from ..models.site_lve_state_limits_item_key import SiteLveStateLimitsItemKey

T = TypeVar("T", bound="SiteLveStateLimitsItem")


@_attrs_define
class SiteLveStateLimitsItem:
    """
    Attributes:
        key (SiteLveStateLimitsItemKey):
        value (str):
        symptom_key (str): i18n key for what the customer SEES when this limit is reached — the translation of a
            resource number into a symptom.
    """

    key: SiteLveStateLimitsItemKey
    value: str
    symptom_key: str

    def to_dict(self) -> dict[str, Any]:
        key = self.key.value

        value = self.value

        symptom_key = self.symptom_key

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "key": key,
                "value": value,
                "symptom_key": symptom_key,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        key = SiteLveStateLimitsItemKey(d.pop("key"))

        value = d.pop("value")

        symptom_key = d.pop("symptom_key")

        site_lve_state_limits_item = cls(
            key=key,
            value=value,
            symptom_key=symptom_key,
        )

        return site_lve_state_limits_item
