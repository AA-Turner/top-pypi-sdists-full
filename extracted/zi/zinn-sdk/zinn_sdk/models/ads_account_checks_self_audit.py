from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.ads_account_checks_self_audit_keywords_item import AdsAccountChecksSelfAuditKeywordsItem
    from ..models.ads_account_checks_self_audit_negatives import AdsAccountChecksSelfAuditNegatives


T = TypeVar("T", bound="AdsAccountChecksSelfAudit")


@_attrs_define
class AdsAccountChecksSelfAudit:
    """
    Attributes:
        window_days (int):
        negatives (AdsAccountChecksSelfAuditNegatives):
        keywords (list[AdsAccountChecksSelfAuditKeywordsItem]):
        collisions_refused (int):
    """

    window_days: int
    negatives: AdsAccountChecksSelfAuditNegatives
    keywords: list[AdsAccountChecksSelfAuditKeywordsItem]
    collisions_refused: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        window_days = self.window_days

        negatives = self.negatives.to_dict()

        keywords = []
        for keywords_item_data in self.keywords:
            keywords_item = keywords_item_data.to_dict()
            keywords.append(keywords_item)

        collisions_refused = self.collisions_refused

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "window_days": window_days,
                "negatives": negatives,
                "keywords": keywords,
                "collisions_refused": collisions_refused,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ads_account_checks_self_audit_keywords_item import AdsAccountChecksSelfAuditKeywordsItem  # noqa: PLC0415
        from ..models.ads_account_checks_self_audit_negatives import AdsAccountChecksSelfAuditNegatives  # noqa: PLC0415

        d = dict(src_dict)
        window_days = d.pop("window_days")

        negatives = AdsAccountChecksSelfAuditNegatives.from_dict(d.pop("negatives"))

        keywords = []
        _keywords = d.pop("keywords")
        for keywords_item_data in _keywords:
            keywords_item = AdsAccountChecksSelfAuditKeywordsItem.from_dict(keywords_item_data)

            keywords.append(keywords_item)

        collisions_refused = d.pop("collisions_refused")

        ads_account_checks_self_audit = cls(
            window_days=window_days,
            negatives=negatives,
            keywords=keywords,
            collisions_refused=collisions_refused,
        )

        ads_account_checks_self_audit.additional_properties = d
        return ads_account_checks_self_audit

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
