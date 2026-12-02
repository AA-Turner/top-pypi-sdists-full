from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="SitePhpHardening")


@_attrs_define
class SitePhpHardening:
    """Whether snuffleupagus runtime hardening is on for this site.

    Example:
        {'enabled': True, 'disabledReason': '', 'disabledBy': '', 'disabledAt': None, 'ruleCount': 8}

    Attributes:
        enabled (bool): `true` when the account's interpreter is loading our rule set. This is the state the machine
            confirmed, not the state we asked for.
        disabled_reason (str): Why it was turned off. Empty while hardening is on.
        disabled_by (str): Who turned it off. Empty while hardening is on.
        disabled_at (datetime.datetime | None): When it was turned off, or `null` while hardening is on.
        rule_count (int): How many hardening rules are in force.
    """

    enabled: bool
    disabled_reason: str
    disabled_by: str
    disabled_at: datetime.datetime | None
    rule_count: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        enabled = self.enabled

        disabled_reason = self.disabled_reason

        disabled_by = self.disabled_by

        disabled_at: None | str
        if isinstance(self.disabled_at, datetime.datetime):
            disabled_at = self.disabled_at.isoformat()
        else:
            disabled_at = self.disabled_at

        rule_count = self.rule_count

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "enabled": enabled,
                "disabledReason": disabled_reason,
                "disabledBy": disabled_by,
                "disabledAt": disabled_at,
                "ruleCount": rule_count,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        enabled = d.pop("enabled")

        disabled_reason = d.pop("disabledReason")

        disabled_by = d.pop("disabledBy")

        def _parse_disabled_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                disabled_at_type_0 = datetime.datetime.fromisoformat(data)

                return disabled_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        disabled_at = _parse_disabled_at(d.pop("disabledAt"))

        rule_count = d.pop("ruleCount")

        site_php_hardening = cls(
            enabled=enabled,
            disabled_reason=disabled_reason,
            disabled_by=disabled_by,
            disabled_at=disabled_at,
            rule_count=rule_count,
        )

        site_php_hardening.additional_properties = d
        return site_php_hardening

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
