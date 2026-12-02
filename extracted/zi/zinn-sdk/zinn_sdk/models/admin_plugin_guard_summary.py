from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.admin_plugin_guard_summary_open import AdminPluginGuardSummaryOpen


T = TypeVar("T", bound="AdminPluginGuardSummary")


@_attrs_define
class AdminPluginGuardSummary:
    """
    Attributes:
        entries (int):
        entries_enabled (int):
        open_ (AdminPluginGuardSummaryOpen): Unresolved findings by `kind:verdict`.
        review_requested (int):
        refused_24h (int):
        quarantined_total (int):
    """

    entries: int
    entries_enabled: int
    open_: AdminPluginGuardSummaryOpen
    review_requested: int
    refused_24h: int
    quarantined_total: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        entries = self.entries

        entries_enabled = self.entries_enabled

        open_ = self.open_.to_dict()

        review_requested = self.review_requested

        refused_24h = self.refused_24h

        quarantined_total = self.quarantined_total

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "entries": entries,
                "entries_enabled": entries_enabled,
                "open": open_,
                "review_requested": review_requested,
                "refused_24h": refused_24h,
                "quarantined_total": quarantined_total,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.admin_plugin_guard_summary_open import AdminPluginGuardSummaryOpen  # noqa: PLC0415

        d = dict(src_dict)
        entries = d.pop("entries")

        entries_enabled = d.pop("entries_enabled")

        open_ = AdminPluginGuardSummaryOpen.from_dict(d.pop("open"))

        review_requested = d.pop("review_requested")

        refused_24h = d.pop("refused_24h")

        quarantined_total = d.pop("quarantined_total")

        admin_plugin_guard_summary = cls(
            entries=entries,
            entries_enabled=entries_enabled,
            open_=open_,
            review_requested=review_requested,
            refused_24h=refused_24h,
            quarantined_total=quarantined_total,
        )

        admin_plugin_guard_summary.additional_properties = d
        return admin_plugin_guard_summary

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
