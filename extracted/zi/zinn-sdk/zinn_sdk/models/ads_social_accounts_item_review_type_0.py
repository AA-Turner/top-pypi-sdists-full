from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ads_social_accounts_item_review_type_0_not_judged import AdsSocialAccountsItemReviewType0NotJudged

if TYPE_CHECKING:
    from ..models.ads_social_accounts_item_review_type_0_findings_item import (
        AdsSocialAccountsItemReviewType0FindingsItem,
    )


T = TypeVar("T", bound="AdsSocialAccountsItemReviewType0")


@_attrs_define
class AdsSocialAccountsItemReviewType0:
    """
    Attributes:
        at (datetime.datetime):
        ok (bool):
        audiences (int):
        creatives (int):
        waste_micros (int):
        needs_permission (bool):
        not_judged (AdsSocialAccountsItemReviewType0NotJudged): Why nothing was judged; empty when something was.
        held (bool):
        proposed (int):
        applied (int):
        findings (list[AdsSocialAccountsItemReviewType0FindingsItem]):
    """

    at: datetime.datetime
    ok: bool
    audiences: int
    creatives: int
    waste_micros: int
    needs_permission: bool
    not_judged: AdsSocialAccountsItemReviewType0NotJudged
    held: bool
    proposed: int
    applied: int
    findings: list[AdsSocialAccountsItemReviewType0FindingsItem]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        at = self.at.isoformat()

        ok = self.ok

        audiences = self.audiences

        creatives = self.creatives

        waste_micros = self.waste_micros

        needs_permission = self.needs_permission

        not_judged = self.not_judged.value

        held = self.held

        proposed = self.proposed

        applied = self.applied

        findings = []
        for findings_item_data in self.findings:
            findings_item = findings_item_data.to_dict()
            findings.append(findings_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "at": at,
                "ok": ok,
                "audiences": audiences,
                "creatives": creatives,
                "waste_micros": waste_micros,
                "needs_permission": needs_permission,
                "not_judged": not_judged,
                "held": held,
                "proposed": proposed,
                "applied": applied,
                "findings": findings,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ads_social_accounts_item_review_type_0_findings_item import (
            AdsSocialAccountsItemReviewType0FindingsItem,  # noqa: PLC0415
        )

        d = dict(src_dict)
        at = datetime.datetime.fromisoformat(d.pop("at"))

        ok = d.pop("ok")

        audiences = d.pop("audiences")

        creatives = d.pop("creatives")

        waste_micros = d.pop("waste_micros")

        needs_permission = d.pop("needs_permission")

        not_judged = AdsSocialAccountsItemReviewType0NotJudged(d.pop("not_judged"))

        held = d.pop("held")

        proposed = d.pop("proposed")

        applied = d.pop("applied")

        findings = []
        _findings = d.pop("findings")
        for findings_item_data in _findings:
            findings_item = AdsSocialAccountsItemReviewType0FindingsItem.from_dict(findings_item_data)

            findings.append(findings_item)

        ads_social_accounts_item_review_type_0 = cls(
            at=at,
            ok=ok,
            audiences=audiences,
            creatives=creatives,
            waste_micros=waste_micros,
            needs_permission=needs_permission,
            not_judged=not_judged,
            held=held,
            proposed=proposed,
            applied=applied,
            findings=findings,
        )

        ads_social_accounts_item_review_type_0.additional_properties = d
        return ads_social_accounts_item_review_type_0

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
