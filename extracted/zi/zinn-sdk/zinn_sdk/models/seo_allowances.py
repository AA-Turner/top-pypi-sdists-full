from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.seo_allowance_meter import SeoAllowanceMeter


T = TypeVar("T", bound="SeoAllowances")


@_attrs_define
class SeoAllowances:
    """Every allowance a V1-parity SEO tier sells, metered at the point of use. Monthly: `audits` (site audits),
    `refreshes` (backlink profile readings), `lists` (keyword research requests), `reports` (domain-score and competitor
    reads). Standing: `prompts` (AI questions asked per check, summed over AI targets), `links` (watched links),
    `profiles` (domains whose backlink profile is watched). A use past a cap is refused with `422` naming the allowance;
    nothing set up is deleted when a plan shrinks — the point of use stops at the cap, oldest first.

        Attributes:
            prompts (SeoAllowanceMeter): One allowance axis. `metered: false` means this organisation is not metered on it —
                the product is not held, or arrives only in a hosting plan and keeps the pay-per-run model (`cap` and
                `remaining` are then `null`). `resets_at` is set for a monthly axis (the first instant of next month, UTC) and
                `null` for a standing one.
            audits (SeoAllowanceMeter): One allowance axis. `metered: false` means this organisation is not metered on it —
                the product is not held, or arrives only in a hosting plan and keeps the pay-per-run model (`cap` and
                `remaining` are then `null`). `resets_at` is set for a monthly axis (the first instant of next month, UTC) and
                `null` for a standing one.
            links (SeoAllowanceMeter): One allowance axis. `metered: false` means this organisation is not metered on it —
                the product is not held, or arrives only in a hosting plan and keeps the pay-per-run model (`cap` and
                `remaining` are then `null`). `resets_at` is set for a monthly axis (the first instant of next month, UTC) and
                `null` for a standing one.
            profiles (SeoAllowanceMeter): One allowance axis. `metered: false` means this organisation is not metered on it
                — the product is not held, or arrives only in a hosting plan and keeps the pay-per-run model (`cap` and
                `remaining` are then `null`). `resets_at` is set for a monthly axis (the first instant of next month, UTC) and
                `null` for a standing one.
            refreshes (SeoAllowanceMeter): One allowance axis. `metered: false` means this organisation is not metered on it
                — the product is not held, or arrives only in a hosting plan and keeps the pay-per-run model (`cap` and
                `remaining` are then `null`). `resets_at` is set for a monthly axis (the first instant of next month, UTC) and
                `null` for a standing one.
            lists (SeoAllowanceMeter): One allowance axis. `metered: false` means this organisation is not metered on it —
                the product is not held, or arrives only in a hosting plan and keeps the pay-per-run model (`cap` and
                `remaining` are then `null`). `resets_at` is set for a monthly axis (the first instant of next month, UTC) and
                `null` for a standing one.
            reports (SeoAllowanceMeter): One allowance axis. `metered: false` means this organisation is not metered on it —
                the product is not held, or arrives only in a hosting plan and keeps the pay-per-run model (`cap` and
                `remaining` are then `null`). `resets_at` is set for a monthly axis (the first instant of next month, UTC) and
                `null` for a standing one.
            audit_pages (int): Pages one site audit may crawl — the largest any held tier grants.
    """

    prompts: SeoAllowanceMeter
    audits: SeoAllowanceMeter
    links: SeoAllowanceMeter
    profiles: SeoAllowanceMeter
    refreshes: SeoAllowanceMeter
    lists: SeoAllowanceMeter
    reports: SeoAllowanceMeter
    audit_pages: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        prompts = self.prompts.to_dict()

        audits = self.audits.to_dict()

        links = self.links.to_dict()

        profiles = self.profiles.to_dict()

        refreshes = self.refreshes.to_dict()

        lists = self.lists.to_dict()

        reports = self.reports.to_dict()

        audit_pages = self.audit_pages

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "prompts": prompts,
                "audits": audits,
                "links": links,
                "profiles": profiles,
                "refreshes": refreshes,
                "lists": lists,
                "reports": reports,
                "audit_pages": audit_pages,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.seo_allowance_meter import SeoAllowanceMeter  # noqa: PLC0415

        d = dict(src_dict)
        prompts = SeoAllowanceMeter.from_dict(d.pop("prompts"))

        audits = SeoAllowanceMeter.from_dict(d.pop("audits"))

        links = SeoAllowanceMeter.from_dict(d.pop("links"))

        profiles = SeoAllowanceMeter.from_dict(d.pop("profiles"))

        refreshes = SeoAllowanceMeter.from_dict(d.pop("refreshes"))

        lists = SeoAllowanceMeter.from_dict(d.pop("lists"))

        reports = SeoAllowanceMeter.from_dict(d.pop("reports"))

        audit_pages = d.pop("audit_pages")

        seo_allowances = cls(
            prompts=prompts,
            audits=audits,
            links=links,
            profiles=profiles,
            refreshes=refreshes,
            lists=lists,
            reports=reports,
            audit_pages=audit_pages,
        )

        seo_allowances.additional_properties = d
        return seo_allowances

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
