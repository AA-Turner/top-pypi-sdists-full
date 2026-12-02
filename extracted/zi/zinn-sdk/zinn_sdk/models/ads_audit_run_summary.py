from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ads_audit_run_summary_sanity_unchecked import AdsAuditRunSummarySanityUnchecked
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.ads_audit_run_summary_found import AdsAuditRunSummaryFound
    from ..models.ads_audit_run_summary_learning_held import AdsAuditRunSummaryLearningHeld
    from ..models.ads_audit_run_summary_placements import AdsAuditRunSummaryPlacements
    from ..models.ads_audit_run_summary_read import AdsAuditRunSummaryRead
    from ..models.ads_audit_run_summary_search_term_report import AdsAuditRunSummarySearchTermReport
    from ..models.ads_audit_run_summary_waste import AdsAuditRunSummaryWaste
    from ..models.vendor_failure import VendorFailure


T = TypeVar("T", bound="AdsAuditRunSummary")


@_attrs_define
class AdsAuditRunSummary:
    """
    Attributes:
        changes (int | Unset):
        proposed (int | Unset):
        applied (int | Unset):
        refused (int | Unset):
        skipped_recent (int | Unset):
        failed (int | Unset):
        found (AdsAuditRunSummaryFound | Unset):
        read (AdsAuditRunSummaryRead | Unset):
        failure (VendorFailure | Unset): One vendor failure, in the shape every AI surface renders. ⚖️ `CLAUDE.md` §57,
            owner ruling 2026-09-03: when an AI call fails, tell the customer whether the **provider** is down or whether
            **their own** account with that provider needs attention, and link that provider's own status board in a new
            tab.

            ⛔⛔ The vendor is named only when the CUSTOMER chose it — an AI provider they may hold the key for, their Stripe,
            their Xero, their own mail server. The suppliers *we* chose (hosting, compute, CDN, network) are never named:
            the customer bought hosting and never picked them, so naming one leaks our supply chain, teaches them a vendor
            to blame, and gives them nothing they can act on. The registry behind this is default-deny, so an unregistered
            vendor is silent rather than exposed.
        skipped_learning (int | Unset): Proposals a learning rule held (nothing sent or queued).
        learning_held (AdsAuditRunSummaryLearningHeld | Unset): za-326: the proposals a learning rule held, per rule
            code — `bid_strategy` (our 14-day freeze after a bid-strategy switch), `meta_learning_phase` (Meta reports the
            ad set as learning), `tiktok_learning_phase` (TikTok's first 7 days / 25 results). Each network's rule comes
            from the network registry; a Google negative or exclusion is never held (Google: targeting changes never trigger
            Learning). Absent when none.
        sanity_unchecked (AdsAuditRunSummarySanityUnchecked | Unset): ZA323-r2: the keyword sweep and the shield check
            (za-323) did not run on this network because it reports no keyword-targeting rows or search terms
            (`x_no_targeting_read` on X). ZA323-FU: `held_<reason>` (`held` for another reason) when the za-116 tracking
            hold stopped the whole audit; never on Meta or LinkedIn, which have no keywords. ZA323-GAPS: `names_unread` when
            the sweep ran only PARTLY — the account's rival names could not be read, so at least one one-word or rival
            keyword was not judged (fragments still were). Absent where they ran in full. Every keyword WRITE is still
            judged by the gate.
        waste (AdsAuditRunSummaryWaste | Unset): za-331: the waste check on this network — every search judged by the
            za-325 judge (`guards.classify` with the OFFERFIT verdict and the account's maturity), the same one the Google
            audit uses; a search sharing a word with a converting search is no longer exempt. Zero counts are omitted.
            `unavailable` (with `unavailable_source`) means the network reports no search terms at all
            (`noSearchTermReport`: Pinterest, X, ChatGPT Ads, LinkedIn, Meta) — "could not see", never a 0 — and then
            `read.search_terms` is absent. `basis: keyword` with `keywords` means keyword-level figures (Pinterest's KEYWORD
            targeting breakdown, the only network whose rows are keywords) were judged instead, never called search terms;
            on the others `basis` stays `search_term` and `keywords` is absent. `pending`: the network builds the report
            asynchronously (Amazon) and the next audit reads it (`read.search_terms` is absent meanwhile). `read_only`:
            waste found on a network Zinn® Ads does not change yet, so nothing was sent. `offer`: `checked`, `skipped` (not
            in good standing: nothing spent, data-proven waste only) or `blind`.
        search_term_report (AdsAuditRunSummarySearchTermReport | Unset): za-331: Amazon's search-term report handle
            while Amazon builds it; the next audit polls that same report (never a second request).
        placements (AdsAuditRunSummaryPlacements | Unset): za-331: the placement review on a network that serves ads on
            placements outside its own surface — the LinkedIn Audience Network per campaign, X Audience Platform per line
            item, every Meta placement per ad set. A placement that spent, recorded no conversion and has had the clicks or
            the spend the account's maturity says should have bought one is a finding; below that it is `learning`; one
            whose conversions the network could not report is `unread`, never judged. Judged per (campaign, placement),
            summed across the campaign's groups; a group's only spending placement is left to the audience rule. ⛔ Nothing
            is sent: every finding is a person's call in the network's own screen. `status`: `checked`; `unavailable` with
            `reason` (`notRead`: no reader for this network yet; `noConversionTag` (X) / `noConversionTracking` (Meta): the
            network counts no conversion, so no placement can be judged) — "could not see", never a 0; `guard`: the
            placement guard reviews them (`reason: placement_guard`, Microsoft); `error`: the read was refused, the rest of
            the audit stands. Absent on a network with no placements. Zero counts are omitted.
    """

    changes: int | Unset = UNSET
    proposed: int | Unset = UNSET
    applied: int | Unset = UNSET
    refused: int | Unset = UNSET
    skipped_recent: int | Unset = UNSET
    failed: int | Unset = UNSET
    found: AdsAuditRunSummaryFound | Unset = UNSET
    read: AdsAuditRunSummaryRead | Unset = UNSET
    failure: VendorFailure | Unset = UNSET
    skipped_learning: int | Unset = UNSET
    learning_held: AdsAuditRunSummaryLearningHeld | Unset = UNSET
    sanity_unchecked: AdsAuditRunSummarySanityUnchecked | Unset = UNSET
    waste: AdsAuditRunSummaryWaste | Unset = UNSET
    search_term_report: AdsAuditRunSummarySearchTermReport | Unset = UNSET
    placements: AdsAuditRunSummaryPlacements | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        changes = self.changes

        proposed = self.proposed

        applied = self.applied

        refused = self.refused

        skipped_recent = self.skipped_recent

        failed = self.failed

        found: dict[str, Any] | Unset = UNSET
        if not isinstance(self.found, Unset):
            found = self.found.to_dict()

        read: dict[str, Any] | Unset = UNSET
        if not isinstance(self.read, Unset):
            read = self.read.to_dict()

        failure: dict[str, Any] | Unset = UNSET
        if not isinstance(self.failure, Unset):
            failure = self.failure.to_dict()

        skipped_learning = self.skipped_learning

        learning_held: dict[str, Any] | Unset = UNSET
        if not isinstance(self.learning_held, Unset):
            learning_held = self.learning_held.to_dict()

        sanity_unchecked: str | Unset = UNSET
        if not isinstance(self.sanity_unchecked, Unset):
            sanity_unchecked = self.sanity_unchecked.value

        waste: dict[str, Any] | Unset = UNSET
        if not isinstance(self.waste, Unset):
            waste = self.waste.to_dict()

        search_term_report: dict[str, Any] | Unset = UNSET
        if not isinstance(self.search_term_report, Unset):
            search_term_report = self.search_term_report.to_dict()

        placements: dict[str, Any] | Unset = UNSET
        if not isinstance(self.placements, Unset):
            placements = self.placements.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if changes is not UNSET:
            field_dict["changes"] = changes
        if proposed is not UNSET:
            field_dict["proposed"] = proposed
        if applied is not UNSET:
            field_dict["applied"] = applied
        if refused is not UNSET:
            field_dict["refused"] = refused
        if skipped_recent is not UNSET:
            field_dict["skipped_recent"] = skipped_recent
        if failed is not UNSET:
            field_dict["failed"] = failed
        if found is not UNSET:
            field_dict["found"] = found
        if read is not UNSET:
            field_dict["read"] = read
        if failure is not UNSET:
            field_dict["failure"] = failure
        if skipped_learning is not UNSET:
            field_dict["skipped_learning"] = skipped_learning
        if learning_held is not UNSET:
            field_dict["learning_held"] = learning_held
        if sanity_unchecked is not UNSET:
            field_dict["sanity_unchecked"] = sanity_unchecked
        if waste is not UNSET:
            field_dict["waste"] = waste
        if search_term_report is not UNSET:
            field_dict["search_term_report"] = search_term_report
        if placements is not UNSET:
            field_dict["placements"] = placements

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ads_audit_run_summary_found import AdsAuditRunSummaryFound  # noqa: PLC0415
        from ..models.ads_audit_run_summary_learning_held import AdsAuditRunSummaryLearningHeld  # noqa: PLC0415
        from ..models.ads_audit_run_summary_placements import AdsAuditRunSummaryPlacements  # noqa: PLC0415
        from ..models.ads_audit_run_summary_read import AdsAuditRunSummaryRead  # noqa: PLC0415
        from ..models.ads_audit_run_summary_search_term_report import AdsAuditRunSummarySearchTermReport  # noqa: PLC0415
        from ..models.ads_audit_run_summary_waste import AdsAuditRunSummaryWaste  # noqa: PLC0415
        from ..models.vendor_failure import VendorFailure  # noqa: PLC0415

        d = dict(src_dict)
        changes = d.pop("changes", UNSET)

        proposed = d.pop("proposed", UNSET)

        applied = d.pop("applied", UNSET)

        refused = d.pop("refused", UNSET)

        skipped_recent = d.pop("skipped_recent", UNSET)

        failed = d.pop("failed", UNSET)

        _found = d.pop("found", UNSET)
        found: AdsAuditRunSummaryFound | Unset
        if isinstance(_found, Unset):
            found = UNSET
        else:
            found = AdsAuditRunSummaryFound.from_dict(_found)

        _read = d.pop("read", UNSET)
        read: AdsAuditRunSummaryRead | Unset
        if isinstance(_read, Unset):
            read = UNSET
        else:
            read = AdsAuditRunSummaryRead.from_dict(_read)

        _failure = d.pop("failure", UNSET)
        failure: VendorFailure | Unset
        if isinstance(_failure, Unset):
            failure = UNSET
        else:
            failure = VendorFailure.from_dict(_failure)

        skipped_learning = d.pop("skipped_learning", UNSET)

        _learning_held = d.pop("learning_held", UNSET)
        learning_held: AdsAuditRunSummaryLearningHeld | Unset
        if isinstance(_learning_held, Unset):
            learning_held = UNSET
        else:
            learning_held = AdsAuditRunSummaryLearningHeld.from_dict(_learning_held)

        _sanity_unchecked = d.pop("sanity_unchecked", UNSET)
        sanity_unchecked: AdsAuditRunSummarySanityUnchecked | Unset
        if isinstance(_sanity_unchecked, Unset):
            sanity_unchecked = UNSET
        else:
            sanity_unchecked = AdsAuditRunSummarySanityUnchecked(_sanity_unchecked)

        _waste = d.pop("waste", UNSET)
        waste: AdsAuditRunSummaryWaste | Unset
        if isinstance(_waste, Unset):
            waste = UNSET
        else:
            waste = AdsAuditRunSummaryWaste.from_dict(_waste)

        _search_term_report = d.pop("search_term_report", UNSET)
        search_term_report: AdsAuditRunSummarySearchTermReport | Unset
        if isinstance(_search_term_report, Unset):
            search_term_report = UNSET
        else:
            search_term_report = AdsAuditRunSummarySearchTermReport.from_dict(_search_term_report)

        _placements = d.pop("placements", UNSET)
        placements: AdsAuditRunSummaryPlacements | Unset
        if isinstance(_placements, Unset):
            placements = UNSET
        else:
            placements = AdsAuditRunSummaryPlacements.from_dict(_placements)

        ads_audit_run_summary = cls(
            changes=changes,
            proposed=proposed,
            applied=applied,
            refused=refused,
            skipped_recent=skipped_recent,
            failed=failed,
            found=found,
            read=read,
            failure=failure,
            skipped_learning=skipped_learning,
            learning_held=learning_held,
            sanity_unchecked=sanity_unchecked,
            waste=waste,
            search_term_report=search_term_report,
            placements=placements,
        )

        ads_audit_run_summary.additional_properties = d
        return ads_audit_run_summary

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
