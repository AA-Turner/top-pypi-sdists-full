from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ads_audit_run_summary_placements_status import AdsAuditRunSummaryPlacementsStatus
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.ads_audit_run_summary_placements_findings_item import AdsAuditRunSummaryPlacementsFindingsItem


T = TypeVar("T", bound="AdsAuditRunSummaryPlacements")


@_attrs_define
class AdsAuditRunSummaryPlacements:
    """za-331: the placement review on a network that serves ads on placements outside its own surface — the LinkedIn
    Audience Network per campaign, X Audience Platform per line item, every Meta placement per ad set. A placement that
    spent, recorded no conversion and has had the clicks or the spend the account's maturity says should have bought one
    is a finding; below that it is `learning`; one whose conversions the network could not report is `unread`, never
    judged. Judged per (campaign, placement), summed across the campaign's groups; a group's only spending placement is
    left to the audience rule. ⛔ Nothing is sent: every finding is a person's call in the network's own screen.
    `status`: `checked`; `unavailable` with `reason` (`notRead`: no reader for this network yet; `noConversionTag` (X) /
    `noConversionTracking` (Meta): the network counts no conversion, so no placement can be judged) — "could not see",
    never a 0; `guard`: the placement guard reviews them (`reason: placement_guard`, Microsoft); `error`: the read was
    refused, the rest of the audit stands. Absent on a network with no placements. Zero counts are omitted.

        Attributes:
            network (str):
            status (AdsAuditRunSummaryPlacementsStatus):
            proposed (int):
            reason (str | Unset):
            source (str | Unset):
            groups (int | Unset):
            placements (int | Unset):
            judged (int | Unset):
            learning (int | Unset):
            clicks_needed (int | Unset):
            unread (int | Unset):
            waste_micros (int | Unset):
            currency (str | Unset):
            findings (list[AdsAuditRunSummaryPlacementsFindingsItem] | Unset):
    """

    network: str
    status: AdsAuditRunSummaryPlacementsStatus
    proposed: int
    reason: str | Unset = UNSET
    source: str | Unset = UNSET
    groups: int | Unset = UNSET
    placements: int | Unset = UNSET
    judged: int | Unset = UNSET
    learning: int | Unset = UNSET
    clicks_needed: int | Unset = UNSET
    unread: int | Unset = UNSET
    waste_micros: int | Unset = UNSET
    currency: str | Unset = UNSET
    findings: list[AdsAuditRunSummaryPlacementsFindingsItem] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        network = self.network

        status = self.status.value

        proposed = self.proposed

        reason = self.reason

        source = self.source

        groups = self.groups

        placements = self.placements

        judged = self.judged

        learning = self.learning

        clicks_needed = self.clicks_needed

        unread = self.unread

        waste_micros = self.waste_micros

        currency = self.currency

        findings: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.findings, Unset):
            findings = []
            for findings_item_data in self.findings:
                findings_item = findings_item_data.to_dict()
                findings.append(findings_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "network": network,
                "status": status,
                "proposed": proposed,
            }
        )
        if reason is not UNSET:
            field_dict["reason"] = reason
        if source is not UNSET:
            field_dict["source"] = source
        if groups is not UNSET:
            field_dict["groups"] = groups
        if placements is not UNSET:
            field_dict["placements"] = placements
        if judged is not UNSET:
            field_dict["judged"] = judged
        if learning is not UNSET:
            field_dict["learning"] = learning
        if clicks_needed is not UNSET:
            field_dict["clicks_needed"] = clicks_needed
        if unread is not UNSET:
            field_dict["unread"] = unread
        if waste_micros is not UNSET:
            field_dict["waste_micros"] = waste_micros
        if currency is not UNSET:
            field_dict["currency"] = currency
        if findings is not UNSET:
            field_dict["findings"] = findings

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ads_audit_run_summary_placements_findings_item import AdsAuditRunSummaryPlacementsFindingsItem  # noqa: PLC0415

        d = dict(src_dict)
        network = d.pop("network")

        status = AdsAuditRunSummaryPlacementsStatus(d.pop("status"))

        proposed = d.pop("proposed")

        reason = d.pop("reason", UNSET)

        source = d.pop("source", UNSET)

        groups = d.pop("groups", UNSET)

        placements = d.pop("placements", UNSET)

        judged = d.pop("judged", UNSET)

        learning = d.pop("learning", UNSET)

        clicks_needed = d.pop("clicks_needed", UNSET)

        unread = d.pop("unread", UNSET)

        waste_micros = d.pop("waste_micros", UNSET)

        currency = d.pop("currency", UNSET)

        _findings = d.pop("findings", UNSET)
        findings: list[AdsAuditRunSummaryPlacementsFindingsItem] | Unset = UNSET
        if _findings is not UNSET:
            findings = []
            for findings_item_data in _findings:
                findings_item = AdsAuditRunSummaryPlacementsFindingsItem.from_dict(findings_item_data)

                findings.append(findings_item)

        ads_audit_run_summary_placements = cls(
            network=network,
            status=status,
            proposed=proposed,
            reason=reason,
            source=source,
            groups=groups,
            placements=placements,
            judged=judged,
            learning=learning,
            clicks_needed=clicks_needed,
            unread=unread,
            waste_micros=waste_micros,
            currency=currency,
            findings=findings,
        )

        ads_audit_run_summary_placements.additional_properties = d
        return ads_audit_run_summary_placements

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
