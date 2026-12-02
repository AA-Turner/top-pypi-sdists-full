from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define

T = TypeVar("T", bound="ComputeServerNamedFirewallRef")


@_attrs_define
class ComputeServerNamedFirewallRef:
    """The named firewall a machine follows, or stopped following because its own rules were edited (`following: false`).
    Re-follow with `POST /v1/compute/firewalls/{firewallId}/attach`.

        Attributes:
            id (str):
            name (str):
            applied_at (datetime.datetime | None):
            following (bool):
            stopped_following_at (datetime.datetime | None):
    """

    id: str
    name: str
    applied_at: datetime.datetime | None
    following: bool
    stopped_following_at: datetime.datetime | None

    def to_dict(self) -> dict[str, Any]:
        id = self.id

        name = self.name

        applied_at: None | str
        if isinstance(self.applied_at, datetime.datetime):
            applied_at = self.applied_at.isoformat()
        else:
            applied_at = self.applied_at

        following = self.following

        stopped_following_at: None | str
        if isinstance(self.stopped_following_at, datetime.datetime):
            stopped_following_at = self.stopped_following_at.isoformat()
        else:
            stopped_following_at = self.stopped_following_at

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "id": id,
                "name": name,
                "applied_at": applied_at,
                "following": following,
                "stopped_following_at": stopped_following_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = d.pop("id")

        name = d.pop("name")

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

        following = d.pop("following")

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

        compute_server_named_firewall_ref = cls(
            id=id,
            name=name,
            applied_at=applied_at,
            following=following,
            stopped_following_at=stopped_following_at,
        )

        return compute_server_named_firewall_ref
