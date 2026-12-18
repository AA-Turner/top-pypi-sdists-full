from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define

T = TypeVar("T", bound="ComputeNamedFirewallFollower")


@_attrs_define
class ComputeNamedFirewallFollower:
    """One machine following a named firewall.

    Attributes:
        server_id (str):
        stopped_following_at (datetime.datetime | None): Set when this machine's own rules were edited, so it stopped
            following this firewall and keeps the rules it has. `null` while it follows. Attaching again re-follows.
        applied_at (datetime.datetime | None): When the firewall's current rules were last written to this machine;
            `null` while a write is pending or after one failed.
        last_error (str): Why the last write failed, or `""`.
    """

    server_id: str
    stopped_following_at: datetime.datetime | None
    applied_at: datetime.datetime | None
    last_error: str

    def to_dict(self) -> dict[str, Any]:
        server_id = self.server_id

        stopped_following_at: None | str
        if isinstance(self.stopped_following_at, datetime.datetime):
            stopped_following_at = self.stopped_following_at.isoformat()
        else:
            stopped_following_at = self.stopped_following_at

        applied_at: None | str
        if isinstance(self.applied_at, datetime.datetime):
            applied_at = self.applied_at.isoformat()
        else:
            applied_at = self.applied_at

        last_error = self.last_error

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "server_id": server_id,
                "stopped_following_at": stopped_following_at,
                "applied_at": applied_at,
                "last_error": last_error,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        server_id = d.pop("server_id")

        def _parse_stopped_following_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                stopped_following_at_type_0 = datetime.datetime.fromisoformat(data)

                return stopped_following_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        stopped_following_at = _parse_stopped_following_at(d.pop("stopped_following_at"))

        def _parse_applied_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                applied_at_type_0 = datetime.datetime.fromisoformat(data)

                return applied_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        applied_at = _parse_applied_at(d.pop("applied_at"))

        last_error = d.pop("last_error")

        compute_named_firewall_follower = cls(
            server_id=server_id,
            stopped_following_at=stopped_following_at,
            applied_at=applied_at,
            last_error=last_error,
        )

        return compute_named_firewall_follower
