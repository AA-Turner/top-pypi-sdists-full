from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define

from ..types import UNSET, Unset

T = TypeVar("T", bound="AdminComputeServerPanelBoxType0")


@_attrs_define
class AdminComputeServerPanelBoxType0:
    """P3-023 — the fleet box a panel server became (list only; null on a bare server or before the set-up made its box).
    Read in one query per page.

        Attributes:
            hostname (str | Unset):
            stack (str | Unset): The box's web server (e.g. openlitespeed, litespeed).
            status (str | Unset):
            accepts_deploys (bool | Unset):
            placed_sites (int | Unset):
            capacity (int | Unset):
            last_heartbeat_at (datetime.datetime | None | Unset):
            last_converged_at (datetime.datetime | None | Unset):
            last_converge_note (str | Unset): What the last converge did: ok, failed or a short reason.
    """

    hostname: str | Unset = UNSET
    stack: str | Unset = UNSET
    status: str | Unset = UNSET
    accepts_deploys: bool | Unset = UNSET
    placed_sites: int | Unset = UNSET
    capacity: int | Unset = UNSET
    last_heartbeat_at: datetime.datetime | None | Unset = UNSET
    last_converged_at: datetime.datetime | None | Unset = UNSET
    last_converge_note: str | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        hostname = self.hostname

        stack = self.stack

        status = self.status

        accepts_deploys = self.accepts_deploys

        placed_sites = self.placed_sites

        capacity = self.capacity

        last_heartbeat_at: None | str | Unset
        if isinstance(self.last_heartbeat_at, Unset):
            last_heartbeat_at = UNSET
        elif isinstance(self.last_heartbeat_at, datetime.datetime):
            last_heartbeat_at = self.last_heartbeat_at.isoformat()
        else:
            last_heartbeat_at = self.last_heartbeat_at

        last_converged_at: None | str | Unset
        if isinstance(self.last_converged_at, Unset):
            last_converged_at = UNSET
        elif isinstance(self.last_converged_at, datetime.datetime):
            last_converged_at = self.last_converged_at.isoformat()
        else:
            last_converged_at = self.last_converged_at

        last_converge_note = self.last_converge_note

        field_dict: dict[str, Any] = {}

        field_dict.update({})
        if hostname is not UNSET:
            field_dict["hostname"] = hostname
        if stack is not UNSET:
            field_dict["stack"] = stack
        if status is not UNSET:
            field_dict["status"] = status
        if accepts_deploys is not UNSET:
            field_dict["accepts_deploys"] = accepts_deploys
        if placed_sites is not UNSET:
            field_dict["placed_sites"] = placed_sites
        if capacity is not UNSET:
            field_dict["capacity"] = capacity
        if last_heartbeat_at is not UNSET:
            field_dict["last_heartbeat_at"] = last_heartbeat_at
        if last_converged_at is not UNSET:
            field_dict["last_converged_at"] = last_converged_at
        if last_converge_note is not UNSET:
            field_dict["last_converge_note"] = last_converge_note

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        hostname = d.pop("hostname", UNSET)

        stack = d.pop("stack", UNSET)

        status = d.pop("status", UNSET)

        accepts_deploys = d.pop("accepts_deploys", UNSET)

        placed_sites = d.pop("placed_sites", UNSET)

        capacity = d.pop("capacity", UNSET)

        def _parse_last_heartbeat_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                last_heartbeat_at_type_0 = datetime.datetime.fromisoformat(data)

                return last_heartbeat_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        last_heartbeat_at = _parse_last_heartbeat_at(d.pop("last_heartbeat_at", UNSET))

        def _parse_last_converged_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                last_converged_at_type_0 = datetime.datetime.fromisoformat(data)

                return last_converged_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        last_converged_at = _parse_last_converged_at(d.pop("last_converged_at", UNSET))

        last_converge_note = d.pop("last_converge_note", UNSET)

        admin_compute_server_panel_box_type_0 = cls(
            hostname=hostname,
            stack=stack,
            status=status,
            accepts_deploys=accepts_deploys,
            placed_sites=placed_sites,
            capacity=capacity,
            last_heartbeat_at=last_heartbeat_at,
            last_converged_at=last_converged_at,
            last_converge_note=last_converge_note,
        )

        return admin_compute_server_panel_box_type_0
