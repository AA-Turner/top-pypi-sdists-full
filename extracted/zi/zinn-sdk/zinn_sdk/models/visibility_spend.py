from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.visibility_spend_by_kind import VisibilitySpendByKind
    from ..models.visibility_spend_provider import VisibilitySpendProvider
    from ..models.visibility_spend_statuses_30d import VisibilitySpendStatuses30D
    from ..models.visibility_spend_window_days import VisibilitySpendWindowDays


T = TypeVar("T", bound="VisibilitySpend")


@_attrs_define
class VisibilitySpend:
    """Staff view of audit volume, spend and freshness. Every count comes with its population, because a zero count and a
    blind screen are otherwise identical.

        Attributes:
            by_kind (VisibilitySpendByKind):
            targets_watched (int):
            window_days (VisibilitySpendWindowDays | Unset):
            targets_active (int | Unset):
            never_audited (int | Unset): Active targets that have never been audited. Separate from `stale_over_14d` on
                purpose — never-run is a wiring fault, stale is an operational one.
            stale_over_14d (int | Unset):
            statuses_30d (VisibilitySpendStatuses30D | Unset):
            cost_usd_30d (str | Unset): What the provider charged Zinn® over the window. Staff-only.
            charged_micros_30d (int | Unset):
            estimated_cost_per_audit_usd (str | Unset): The forecast from the measured price table, shown beside the actual
                so a reader can see whether the table still describes reality.
            engines (list[str] | Unset):
            provider (VisibilitySpendProvider | Unset): Whether the provider is configured and reachable, and the account
                balance. The most likely way this product silently stops working is the account running dry, which produces no
                failed run at all — only data that stops getting fresher.
    """

    by_kind: VisibilitySpendByKind
    targets_watched: int
    window_days: VisibilitySpendWindowDays | Unset = UNSET
    targets_active: int | Unset = UNSET
    never_audited: int | Unset = UNSET
    stale_over_14d: int | Unset = UNSET
    statuses_30d: VisibilitySpendStatuses30D | Unset = UNSET
    cost_usd_30d: str | Unset = UNSET
    charged_micros_30d: int | Unset = UNSET
    estimated_cost_per_audit_usd: str | Unset = UNSET
    engines: list[str] | Unset = UNSET
    provider: VisibilitySpendProvider | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        by_kind = self.by_kind.to_dict()

        targets_watched = self.targets_watched

        window_days: dict[str, Any] | Unset = UNSET
        if not isinstance(self.window_days, Unset):
            window_days = self.window_days.to_dict()

        targets_active = self.targets_active

        never_audited = self.never_audited

        stale_over_14d = self.stale_over_14d

        statuses_30d: dict[str, Any] | Unset = UNSET
        if not isinstance(self.statuses_30d, Unset):
            statuses_30d = self.statuses_30d.to_dict()

        cost_usd_30d = self.cost_usd_30d

        charged_micros_30d = self.charged_micros_30d

        estimated_cost_per_audit_usd = self.estimated_cost_per_audit_usd

        engines: list[str] | Unset = UNSET
        if not isinstance(self.engines, Unset):
            engines = self.engines

        provider: dict[str, Any] | Unset = UNSET
        if not isinstance(self.provider, Unset):
            provider = self.provider.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "by_kind": by_kind,
                "targets_watched": targets_watched,
            }
        )
        if window_days is not UNSET:
            field_dict["window_days"] = window_days
        if targets_active is not UNSET:
            field_dict["targets_active"] = targets_active
        if never_audited is not UNSET:
            field_dict["never_audited"] = never_audited
        if stale_over_14d is not UNSET:
            field_dict["stale_over_14d"] = stale_over_14d
        if statuses_30d is not UNSET:
            field_dict["statuses_30d"] = statuses_30d
        if cost_usd_30d is not UNSET:
            field_dict["cost_usd_30d"] = cost_usd_30d
        if charged_micros_30d is not UNSET:
            field_dict["charged_micros_30d"] = charged_micros_30d
        if estimated_cost_per_audit_usd is not UNSET:
            field_dict["estimated_cost_per_audit_usd"] = estimated_cost_per_audit_usd
        if engines is not UNSET:
            field_dict["engines"] = engines
        if provider is not UNSET:
            field_dict["provider"] = provider

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.visibility_spend_by_kind import VisibilitySpendByKind  # noqa: PLC0415
        from ..models.visibility_spend_provider import VisibilitySpendProvider  # noqa: PLC0415
        from ..models.visibility_spend_statuses_30d import VisibilitySpendStatuses30D  # noqa: PLC0415
        from ..models.visibility_spend_window_days import VisibilitySpendWindowDays  # noqa: PLC0415

        d = dict(src_dict)
        by_kind = VisibilitySpendByKind.from_dict(d.pop("by_kind"))

        targets_watched = d.pop("targets_watched")

        _window_days = d.pop("window_days", UNSET)
        window_days: VisibilitySpendWindowDays | Unset
        if isinstance(_window_days, Unset):
            window_days = UNSET
        else:
            window_days = VisibilitySpendWindowDays.from_dict(_window_days)

        targets_active = d.pop("targets_active", UNSET)

        never_audited = d.pop("never_audited", UNSET)

        stale_over_14d = d.pop("stale_over_14d", UNSET)

        _statuses_30d = d.pop("statuses_30d", UNSET)
        statuses_30d: VisibilitySpendStatuses30D | Unset
        if isinstance(_statuses_30d, Unset):
            statuses_30d = UNSET
        else:
            statuses_30d = VisibilitySpendStatuses30D.from_dict(_statuses_30d)

        cost_usd_30d = d.pop("cost_usd_30d", UNSET)

        charged_micros_30d = d.pop("charged_micros_30d", UNSET)

        estimated_cost_per_audit_usd = d.pop("estimated_cost_per_audit_usd", UNSET)

        engines = cast(list[str], d.pop("engines", UNSET))

        _provider = d.pop("provider", UNSET)
        provider: VisibilitySpendProvider | Unset
        if isinstance(_provider, Unset):
            provider = UNSET
        else:
            provider = VisibilitySpendProvider.from_dict(_provider)

        visibility_spend = cls(
            by_kind=by_kind,
            targets_watched=targets_watched,
            window_days=window_days,
            targets_active=targets_active,
            never_audited=never_audited,
            stale_over_14d=stale_over_14d,
            statuses_30d=statuses_30d,
            cost_usd_30d=cost_usd_30d,
            charged_micros_30d=charged_micros_30d,
            estimated_cost_per_audit_usd=estimated_cost_per_audit_usd,
            engines=engines,
            provider=provider,
        )

        visibility_spend.additional_properties = d
        return visibility_spend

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
