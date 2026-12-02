from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.platform_seo_target import PlatformSeoTarget


T = TypeVar("T", bound="PlatformSeoIndexRun")


@_attrs_define
class PlatformSeoIndexRun:
    """
    Attributes:
        domain (str):
        targets (list[PlatformSeoTarget]):
        total_cost_usd (str): Total spent checking our own site, as a decimal string (money is never a float). Shown on
            the screen that causes the spend rather than discovered on a statement.
        queued_target (str): The monitored prefix the check was queued for, e.g. `zinndigital.com/fr`.
        already_running (bool): True when a check for this target was already in flight, so nothing new was started and
            nothing more was spent.
        last_checked_at (datetime.datetime | None | Unset):
    """

    domain: str
    targets: list[PlatformSeoTarget]
    total_cost_usd: str
    queued_target: str
    already_running: bool
    last_checked_at: datetime.datetime | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        domain = self.domain

        targets = []
        for targets_item_data in self.targets:
            targets_item = targets_item_data.to_dict()
            targets.append(targets_item)

        total_cost_usd = self.total_cost_usd

        queued_target = self.queued_target

        already_running = self.already_running

        last_checked_at: None | str | Unset
        if isinstance(self.last_checked_at, Unset):
            last_checked_at = UNSET
        elif isinstance(self.last_checked_at, datetime.datetime):
            last_checked_at = self.last_checked_at.isoformat()
        else:
            last_checked_at = self.last_checked_at

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "domain": domain,
                "targets": targets,
                "total_cost_usd": total_cost_usd,
                "queued_target": queued_target,
                "already_running": already_running,
            }
        )
        if last_checked_at is not UNSET:
            field_dict["last_checked_at"] = last_checked_at

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.platform_seo_target import PlatformSeoTarget  # noqa: PLC0415

        d = dict(src_dict)
        domain = d.pop("domain")

        targets = []
        _targets = d.pop("targets")
        for targets_item_data in _targets:
            targets_item = PlatformSeoTarget.from_dict(targets_item_data)

            targets.append(targets_item)

        total_cost_usd = d.pop("total_cost_usd")

        queued_target = d.pop("queued_target")

        already_running = d.pop("already_running")

        def _parse_last_checked_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                last_checked_at_type_0 = datetime.datetime.fromisoformat(data)

                return last_checked_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        last_checked_at = _parse_last_checked_at(d.pop("last_checked_at", UNSET))

        platform_seo_index_run = cls(
            domain=domain,
            targets=targets,
            total_cost_usd=total_cost_usd,
            queued_target=queued_target,
            already_running=already_running,
            last_checked_at=last_checked_at,
        )

        platform_seo_index_run.additional_properties = d
        return platform_seo_index_run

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
