from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define

from ..models.index_monitoring_target_kind import IndexMonitoringTargetKind

T = TypeVar("T", bound="IndexMonitoringTarget")


@_attrs_define
class IndexMonitoringTarget:
    """One page, section or whole external site being monitored for indexing.

    Attributes:
        id (UUID):
        kind (IndexMonitoringTargetKind): `section` is a page or path prefix inside a site, on top of the free whole-
            site check. `external_site` is an entire website hosted somewhere else, billed per site per month. They consume
            different allowances and are not interchangeable.
        fqdn (str): The hostname, lower-cased.
        path (str): The path prefix without slashes (`blog`, `shop/offers`). Always empty on an `external_site`, and
            never empty on a `section`.
        label (str): What the customer calls it, so a list of twelve paths is readable.
        operand (str): The exact search operand checked, e.g. `example.com/blog`.
        created_at (datetime.datetime):
        indexed (bool | None): ⛔ **Three-valued.** `true` and `false` are answers from the provider. `null` means no
            reading exists yet, **or** this row is beyond the current allowance and is not being checked — read `monitored`
            to tell those apart. A client that renders `null` as `false` tells a customer their pages have been deindexed
            when nobody looked.
        checked_at (datetime.datetime | None): When the reading was taken. `null` when there has never been one.
        monitored (bool): Whether the sweep is currently checking this row. `false` with the row still present is the
            "you have downgraded, this one is paused" state — shown rather than hidden, because the row is kept deliberately
            and the customer can free a slot.
    """

    id: UUID
    kind: IndexMonitoringTargetKind
    fqdn: str
    path: str
    label: str
    operand: str
    created_at: datetime.datetime
    indexed: bool | None
    checked_at: datetime.datetime | None
    monitored: bool

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        kind = self.kind.value

        fqdn = self.fqdn

        path = self.path

        label = self.label

        operand = self.operand

        created_at = self.created_at.isoformat()

        indexed: bool | None
        indexed = self.indexed

        checked_at: None | str
        if isinstance(self.checked_at, datetime.datetime):
            checked_at = self.checked_at.isoformat()
        else:
            checked_at = self.checked_at

        monitored = self.monitored

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "id": id,
                "kind": kind,
                "fqdn": fqdn,
                "path": path,
                "label": label,
                "operand": operand,
                "created_at": created_at,
                "indexed": indexed,
                "checked_at": checked_at,
                "monitored": monitored,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        kind = IndexMonitoringTargetKind(d.pop("kind"))

        fqdn = d.pop("fqdn")

        path = d.pop("path")

        label = d.pop("label")

        operand = d.pop("operand")

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        def _parse_indexed(data: object) -> bool | None:
            if data is None:
                return data
            return cast(bool | None, data)

        indexed = _parse_indexed(d.pop("indexed"))

        def _parse_checked_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                checked_at_type_0 = datetime.datetime.fromisoformat(data)

                return checked_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        checked_at = _parse_checked_at(d.pop("checked_at"))

        monitored = d.pop("monitored")

        index_monitoring_target = cls(
            id=id,
            kind=kind,
            fqdn=fqdn,
            path=path,
            label=label,
            operand=operand,
            created_at=created_at,
            indexed=indexed,
            checked_at=checked_at,
            monitored=monitored,
        )

        return index_monitoring_target
