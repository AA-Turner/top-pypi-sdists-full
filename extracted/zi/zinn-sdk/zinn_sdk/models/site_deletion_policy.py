from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define

T = TypeVar("T", bound="SiteDeletionPolicy")


@_attrs_define
class SiteDeletionPolicy:
    """The platform-wide grace period between a confirmed deletion and the teardown.

    ⚖️ Owner ruling 2026-08-24. It was a Django setting on no manifest in this repository, so the number every customer
    is promised was 7 by fallback and reachable from no screen.

        Attributes:
            grace_days (int): The value the teardown will actually use, read through the same clamp the teardown reads it
                through — never the raw column, which could disagree. Example: 7.
            configured (bool): Whether a row exists. `false` means the number is the built-in default that nobody has
                chosen, which is a different fact from the same number chosen deliberately. Example: False.
            changed_by (str): Who last changed it. Empty when nobody has. Example: user:6d0f….
            updated_at (datetime.datetime | None):
    """

    grace_days: int
    configured: bool
    changed_by: str
    updated_at: datetime.datetime | None

    def to_dict(self) -> dict[str, Any]:
        grace_days = self.grace_days

        configured = self.configured

        changed_by = self.changed_by

        updated_at: None | str
        if isinstance(self.updated_at, datetime.datetime):
            updated_at = self.updated_at.isoformat()
        else:
            updated_at = self.updated_at

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "grace_days": grace_days,
                "configured": configured,
                "changed_by": changed_by,
                "updated_at": updated_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        grace_days = d.pop("grace_days")

        configured = d.pop("configured")

        changed_by = d.pop("changed_by")

        def _parse_updated_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                updated_at_type_0 = datetime.datetime.fromisoformat(data)

                return updated_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        updated_at = _parse_updated_at(d.pop("updated_at"))

        site_deletion_policy = cls(
            grace_days=grace_days,
            configured=configured,
            changed_by=changed_by,
            updated_at=updated_at,
        )

        return site_deletion_policy
