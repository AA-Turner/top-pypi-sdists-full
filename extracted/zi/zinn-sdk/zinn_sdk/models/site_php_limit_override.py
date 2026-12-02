from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

T = TypeVar("T", bound="SitePhpLimitOverride")


@_attrs_define
class SitePhpLimitOverride:
    """
    Attributes:
        directive (str):
        value (str):
        reason (str):
        set_by (str): The staff member who granted it.
        expires_at (datetime.datetime):
    """

    directive: str
    value: str
    reason: str
    set_by: str
    expires_at: datetime.datetime

    def to_dict(self) -> dict[str, Any]:
        directive = self.directive

        value = self.value

        reason = self.reason

        set_by = self.set_by

        expires_at = self.expires_at.isoformat()

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "directive": directive,
                "value": value,
                "reason": reason,
                "set_by": set_by,
                "expires_at": expires_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        directive = d.pop("directive")

        value = d.pop("value")

        reason = d.pop("reason")

        set_by = d.pop("set_by")

        expires_at = datetime.datetime.fromisoformat(d.pop("expires_at"))

        site_php_limit_override = cls(
            directive=directive,
            value=value,
            reason=reason,
            set_by=set_by,
            expires_at=expires_at,
        )

        return site_php_limit_override
