from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.site_diagnosis_refused_item import SiteDiagnosisRefusedItem
    from ..models.site_diagnostic_probe import SiteDiagnosticProbe
    from ..models.support_recommendation import SupportRecommendation
    from ..models.ticket_deflection_finding import TicketDeflectionFinding


T = TypeVar("T", bound="SiteDiagnosis")


@_attrs_define
class SiteDiagnosis:
    """
    Attributes:
        complete (bool): False when any probe could not run.
        blind_probes (list[str]): The probes that could not look.
        probes (list[SiteDiagnosticProbe]):
        findings (list[TicketDeflectionFinding]):
        applied (list[str]): Remedies applied automatically, by key. Every one is audit-logged.
        recommendations (list[SupportRecommendation]):
        refused (list[SiteDiagnosisRefusedItem] | Unset): Remedies that were attempted and refused, with the reason
            code. `ENTITLEMENT_DRIFT` means the platform detected that a fix would have changed what the site is entitled to
            and stopped it.
        notified (int | Unset): How many customers were e-mailed. At most one message per finding, ever.
        notify_skipped_not_in_good_standing (int | Unset): Notifications skipped because the account is suspended or
            unpaid. ⛔ Counted rather than silently dropped — a skip and a broken emitter look identical otherwise.
        notify_failed (int | Unset): Notifications that were attempted and raised. ⛔ Its own number: a broken emitter
            and a quiet run both report `notified: 0`, so a customer who was never told would otherwise be indistinguishable
            from a customer who needed no e-mail.
    """

    complete: bool
    blind_probes: list[str]
    probes: list[SiteDiagnosticProbe]
    findings: list[TicketDeflectionFinding]
    applied: list[str]
    recommendations: list[SupportRecommendation]
    refused: list[SiteDiagnosisRefusedItem] | Unset = UNSET
    notified: int | Unset = UNSET
    notify_skipped_not_in_good_standing: int | Unset = UNSET
    notify_failed: int | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        complete = self.complete

        blind_probes = self.blind_probes

        probes = []
        for probes_item_data in self.probes:
            probes_item = probes_item_data.to_dict()
            probes.append(probes_item)

        findings = []
        for findings_item_data in self.findings:
            findings_item = findings_item_data.to_dict()
            findings.append(findings_item)

        applied = self.applied

        recommendations = []
        for recommendations_item_data in self.recommendations:
            recommendations_item = recommendations_item_data.to_dict()
            recommendations.append(recommendations_item)

        refused: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.refused, Unset):
            refused = []
            for refused_item_data in self.refused:
                refused_item = refused_item_data.to_dict()
                refused.append(refused_item)

        notified = self.notified

        notify_skipped_not_in_good_standing = self.notify_skipped_not_in_good_standing

        notify_failed = self.notify_failed

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "complete": complete,
                "blind_probes": blind_probes,
                "probes": probes,
                "findings": findings,
                "applied": applied,
                "recommendations": recommendations,
            }
        )
        if refused is not UNSET:
            field_dict["refused"] = refused
        if notified is not UNSET:
            field_dict["notified"] = notified
        if notify_skipped_not_in_good_standing is not UNSET:
            field_dict["notify_skipped_not_in_good_standing"] = notify_skipped_not_in_good_standing
        if notify_failed is not UNSET:
            field_dict["notify_failed"] = notify_failed

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.site_diagnosis_refused_item import SiteDiagnosisRefusedItem  # noqa: PLC0415
        from ..models.site_diagnostic_probe import SiteDiagnosticProbe  # noqa: PLC0415
        from ..models.support_recommendation import SupportRecommendation  # noqa: PLC0415
        from ..models.ticket_deflection_finding import TicketDeflectionFinding  # noqa: PLC0415

        d = dict(src_dict)
        complete = d.pop("complete")

        blind_probes = cast(list[str], d.pop("blind_probes"))

        probes = []
        _probes = d.pop("probes")
        for probes_item_data in _probes:
            probes_item = SiteDiagnosticProbe.from_dict(probes_item_data)

            probes.append(probes_item)

        findings = []
        _findings = d.pop("findings")
        for findings_item_data in _findings:
            findings_item = TicketDeflectionFinding.from_dict(findings_item_data)

            findings.append(findings_item)

        applied = cast(list[str], d.pop("applied"))

        recommendations = []
        _recommendations = d.pop("recommendations")
        for recommendations_item_data in _recommendations:
            recommendations_item = SupportRecommendation.from_dict(recommendations_item_data)

            recommendations.append(recommendations_item)

        _refused = d.pop("refused", UNSET)
        refused: list[SiteDiagnosisRefusedItem] | Unset = UNSET
        if _refused is not UNSET:
            refused = []
            for refused_item_data in _refused:
                refused_item = SiteDiagnosisRefusedItem.from_dict(refused_item_data)

                refused.append(refused_item)

        notified = d.pop("notified", UNSET)

        notify_skipped_not_in_good_standing = d.pop("notify_skipped_not_in_good_standing", UNSET)

        notify_failed = d.pop("notify_failed", UNSET)

        site_diagnosis = cls(
            complete=complete,
            blind_probes=blind_probes,
            probes=probes,
            findings=findings,
            applied=applied,
            recommendations=recommendations,
            refused=refused,
            notified=notified,
            notify_skipped_not_in_good_standing=notify_skipped_not_in_good_standing,
            notify_failed=notify_failed,
        )

        site_diagnosis.additional_properties = d
        return site_diagnosis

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
