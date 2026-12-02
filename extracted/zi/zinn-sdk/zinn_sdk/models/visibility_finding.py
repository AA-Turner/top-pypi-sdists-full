from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.visibility_finding_severity import VisibilityFindingSeverity
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.visibility_finding_detail import VisibilityFindingDetail


T = TypeVar("T", bound="VisibilityFinding")


@_attrs_define
class VisibilityFinding:
    """One check within an audit, with the evidence behind it.

    Attributes:
        code (str): A stable machine code — `llms_txt`, `robots_allows_answer_engines`, `server_rendered`,
            `cited_perplexity`. Stable because it keys both the translated copy and the week-on-week comparison.

            ⛔ For `rank`, the AI-answer codes come in two kinds and a client must not merge them. `rank_ai_overview_cited` /
            `rank_ai_overview_missing` and their `rank_ai_mode_*` counterparts are **states**: true of this run, and true
            every morning until Google changes its mind. `rank_ai_overview_lost` / `rank_ai_overview_gained` and the AI Mode
            pair are **transitions**, emitted only when this run disagrees with the last one that measured the same phrase —
            the losses are `critical`, and they are what a notification is sent for.
        severity (VisibilityFindingSeverity): `pass` is a severity rather than a separate flag because the passes are
            half the product: an audit that listed only faults would show a healthy site an empty screen.
        passed (bool):
        detail (VisibilityFindingDetail | Unset): Evidence — the URLs seen, the counts, which engine answered.
        weight (int | Unset): How much this check contributes to the score. `0` for a purely informational finding, so
            adding one can never move a customer's score without a decision.
    """

    code: str
    severity: VisibilityFindingSeverity
    passed: bool
    detail: VisibilityFindingDetail | Unset = UNSET
    weight: int | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        code = self.code

        severity = self.severity.value

        passed = self.passed

        detail: dict[str, Any] | Unset = UNSET
        if not isinstance(self.detail, Unset):
            detail = self.detail.to_dict()

        weight = self.weight

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "code": code,
                "severity": severity,
                "passed": passed,
            }
        )
        if detail is not UNSET:
            field_dict["detail"] = detail
        if weight is not UNSET:
            field_dict["weight"] = weight

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.visibility_finding_detail import VisibilityFindingDetail  # noqa: PLC0415

        d = dict(src_dict)
        code = d.pop("code")

        severity = VisibilityFindingSeverity(d.pop("severity"))

        passed = d.pop("passed")

        _detail = d.pop("detail", UNSET)
        detail: VisibilityFindingDetail | Unset
        if isinstance(_detail, Unset):
            detail = UNSET
        else:
            detail = VisibilityFindingDetail.from_dict(_detail)

        weight = d.pop("weight", UNSET)

        visibility_finding = cls(
            code=code,
            severity=severity,
            passed=passed,
            detail=detail,
            weight=weight,
        )

        visibility_finding.additional_properties = d
        return visibility_finding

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
