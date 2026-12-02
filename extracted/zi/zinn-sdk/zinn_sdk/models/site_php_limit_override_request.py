from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

T = TypeVar("T", bound="SitePhpLimitOverrideRequest")


@_attrs_define
class SitePhpLimitOverrideRequest:
    """
    Attributes:
        directive (str): A `capped` directive — `memory_limit`, `max_execution_time`, and so on.
        value (str): The raised ceiling, in the directive's own notation (`2G`, `600`).
        reason (str): Required. An override with no reason is indistinguishable from a mistake six months later, and the
            person who could explain it has left the conversation.
        expires_at (datetime.datetime): Required and not nullable. A nullable expiry is a permanent override with extra
            steps. At most 90 days out.
    """

    directive: str
    value: str
    reason: str
    expires_at: datetime.datetime

    def to_dict(self) -> dict[str, Any]:
        directive = self.directive

        value = self.value

        reason = self.reason

        expires_at = self.expires_at.isoformat()

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "directive": directive,
                "value": value,
                "reason": reason,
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

        expires_at = datetime.datetime.fromisoformat(d.pop("expires_at"))

        site_php_limit_override_request = cls(
            directive=directive,
            value=value,
            reason=reason,
            expires_at=expires_at,
        )

        return site_php_limit_override_request
