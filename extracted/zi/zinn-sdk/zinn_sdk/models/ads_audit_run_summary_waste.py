from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ads_audit_run_summary_waste_basis import AdsAuditRunSummaryWasteBasis
from ..models.ads_audit_run_summary_waste_offer import AdsAuditRunSummaryWasteOffer
from ..types import UNSET, Unset

T = TypeVar("T", bound="AdsAuditRunSummaryWaste")


@_attrs_define
class AdsAuditRunSummaryWaste:
    """za-331: the waste check on this network — every search judged by the za-325 judge (`guards.classify` with the
    OFFERFIT verdict and the account's maturity), the same one the Google audit uses; a search sharing a word with a
    converting search is no longer exempt. Zero counts are omitted. `unavailable` (with `unavailable_source`) means the
    network reports no search terms at all (`noSearchTermReport`: Pinterest, X, ChatGPT Ads, LinkedIn, Meta) — "could
    not see", never a 0 — and then `read.search_terms` is absent. `basis: keyword` with `keywords` means keyword-level
    figures (Pinterest's KEYWORD targeting breakdown, the only network whose rows are keywords) were judged instead,
    never called search terms; on the others `basis` stays `search_term` and `keywords` is absent. `pending`: the
    network builds the report asynchronously (Amazon) and the next audit reads it (`read.search_terms` is absent
    meanwhile). `read_only`: waste found on a network Zinn® Ads does not change yet, so nothing was sent. `offer`:
    `checked`, `skipped` (not in good standing: nothing spent, data-proven waste only) or `blind`.

        Attributes:
            network (str):
            terms (int | Unset):
            judged (int | Unset):
            off (int | Unset):
            learning (int | Unset):
            proposed (int | Unset):
            person (int | Unset):
            read_only (int | Unset):
            clicks_needed (int | Unset):
            offer (AdsAuditRunSummaryWasteOffer | Unset):
            pending (bool | Unset):
            unavailable (str | Unset):
            unavailable_source (str | Unset):
            basis (AdsAuditRunSummaryWasteBasis | Unset):
            keywords (int | Unset):
    """

    network: str
    terms: int | Unset = UNSET
    judged: int | Unset = UNSET
    off: int | Unset = UNSET
    learning: int | Unset = UNSET
    proposed: int | Unset = UNSET
    person: int | Unset = UNSET
    read_only: int | Unset = UNSET
    clicks_needed: int | Unset = UNSET
    offer: AdsAuditRunSummaryWasteOffer | Unset = UNSET
    pending: bool | Unset = UNSET
    unavailable: str | Unset = UNSET
    unavailable_source: str | Unset = UNSET
    basis: AdsAuditRunSummaryWasteBasis | Unset = UNSET
    keywords: int | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        network = self.network

        terms = self.terms

        judged = self.judged

        off = self.off

        learning = self.learning

        proposed = self.proposed

        person = self.person

        read_only = self.read_only

        clicks_needed = self.clicks_needed

        offer: str | Unset = UNSET
        if not isinstance(self.offer, Unset):
            offer = self.offer.value

        pending = self.pending

        unavailable = self.unavailable

        unavailable_source = self.unavailable_source

        basis: str | Unset = UNSET
        if not isinstance(self.basis, Unset):
            basis = self.basis.value

        keywords = self.keywords

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "network": network,
            }
        )
        if terms is not UNSET:
            field_dict["terms"] = terms
        if judged is not UNSET:
            field_dict["judged"] = judged
        if off is not UNSET:
            field_dict["off"] = off
        if learning is not UNSET:
            field_dict["learning"] = learning
        if proposed is not UNSET:
            field_dict["proposed"] = proposed
        if person is not UNSET:
            field_dict["person"] = person
        if read_only is not UNSET:
            field_dict["read_only"] = read_only
        if clicks_needed is not UNSET:
            field_dict["clicks_needed"] = clicks_needed
        if offer is not UNSET:
            field_dict["offer"] = offer
        if pending is not UNSET:
            field_dict["pending"] = pending
        if unavailable is not UNSET:
            field_dict["unavailable"] = unavailable
        if unavailable_source is not UNSET:
            field_dict["unavailable_source"] = unavailable_source
        if basis is not UNSET:
            field_dict["basis"] = basis
        if keywords is not UNSET:
            field_dict["keywords"] = keywords

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        network = d.pop("network")

        terms = d.pop("terms", UNSET)

        judged = d.pop("judged", UNSET)

        off = d.pop("off", UNSET)

        learning = d.pop("learning", UNSET)

        proposed = d.pop("proposed", UNSET)

        person = d.pop("person", UNSET)

        read_only = d.pop("read_only", UNSET)

        clicks_needed = d.pop("clicks_needed", UNSET)

        _offer = d.pop("offer", UNSET)
        offer: AdsAuditRunSummaryWasteOffer | Unset
        if isinstance(_offer, Unset):
            offer = UNSET
        else:
            offer = AdsAuditRunSummaryWasteOffer(_offer)

        pending = d.pop("pending", UNSET)

        unavailable = d.pop("unavailable", UNSET)

        unavailable_source = d.pop("unavailable_source", UNSET)

        _basis = d.pop("basis", UNSET)
        basis: AdsAuditRunSummaryWasteBasis | Unset
        if isinstance(_basis, Unset):
            basis = UNSET
        else:
            basis = AdsAuditRunSummaryWasteBasis(_basis)

        keywords = d.pop("keywords", UNSET)

        ads_audit_run_summary_waste = cls(
            network=network,
            terms=terms,
            judged=judged,
            off=off,
            learning=learning,
            proposed=proposed,
            person=person,
            read_only=read_only,
            clicks_needed=clicks_needed,
            offer=offer,
            pending=pending,
            unavailable=unavailable,
            unavailable_source=unavailable_source,
            basis=basis,
            keywords=keywords,
        )

        ads_audit_run_summary_waste.additional_properties = d
        return ads_audit_run_summary_waste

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
