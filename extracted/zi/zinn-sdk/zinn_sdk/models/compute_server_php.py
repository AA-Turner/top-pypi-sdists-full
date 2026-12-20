from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.compute_server_php_reason_type_1 import ComputeServerPhpReasonType1
from ..models.compute_server_php_reason_type_2_type_1 import ComputeServerPhpReasonType2Type1
from ..models.compute_server_php_reason_type_3_type_1 import ComputeServerPhpReasonType3Type1

T = TypeVar("T", bound="ComputeServerPhp")


@_attrs_define
class ComputeServerPhp:
    """The PHP builds on one server (read live) and the default a new site gets.

    Attributes:
        managed (bool): True when the platform runs this server as a site host.
        installed (list[str]): The PHP versions built on the server, oldest first; empty when unread.
        default (str): The PHP version a new site on this server starts on.
        default_installed (bool | None): Whether the server has the default build; null when there is no reading.
        offered (list[str]): The PHP versions a new site may pick, newest first.
        reason (ComputeServerPhpReasonType1 | ComputeServerPhpReasonType2Type1 | ComputeServerPhpReasonType3Type1 |
            None): Why there is no reading; null on a reading.
        server_default (str): CP-G6. The server's own default for new sites; empty when it follows the product line's
            default (then `default` equals `line_default`).
        line_default (str): The product line's default PHP version, used when `server_default` is empty.
    """

    managed: bool
    installed: list[str]
    default: str
    default_installed: bool | None
    offered: list[str]
    reason: ComputeServerPhpReasonType1 | ComputeServerPhpReasonType2Type1 | ComputeServerPhpReasonType3Type1 | None
    server_default: str
    line_default: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        managed = self.managed

        installed = self.installed

        default = self.default

        default_installed: bool | None
        default_installed = self.default_installed

        offered = self.offered

        reason: None | str
        if isinstance(self.reason, ComputeServerPhpReasonType1):
            reason = self.reason.value
        elif isinstance(self.reason, ComputeServerPhpReasonType2Type1):
            reason = self.reason.value
        elif isinstance(self.reason, ComputeServerPhpReasonType3Type1):
            reason = self.reason.value
        else:
            reason = self.reason

        server_default = self.server_default

        line_default = self.line_default

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "managed": managed,
                "installed": installed,
                "default": default,
                "default_installed": default_installed,
                "offered": offered,
                "reason": reason,
                "server_default": server_default,
                "line_default": line_default,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        managed = d.pop("managed")

        installed = cast(list[str], d.pop("installed"))

        default = d.pop("default")

        def _parse_default_installed(data: object) -> bool | None:
            if data is None:
                return data
            return cast(bool | None, data)

        default_installed = _parse_default_installed(d.pop("default_installed"))

        offered = cast(list[str], d.pop("offered"))

        def _parse_reason(
            data: object,
        ) -> ComputeServerPhpReasonType1 | ComputeServerPhpReasonType2Type1 | ComputeServerPhpReasonType3Type1 | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                reason_type_1 = ComputeServerPhpReasonType1(data)

                return reason_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            try:
                if not isinstance(data, str):
                    raise TypeError()
                reason_type_2_type_1 = ComputeServerPhpReasonType2Type1(data)

                return reason_type_2_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            try:
                if not isinstance(data, str):
                    raise TypeError()
                reason_type_3_type_1 = ComputeServerPhpReasonType3Type1(data)

                return reason_type_3_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(
                ComputeServerPhpReasonType1
                | ComputeServerPhpReasonType2Type1
                | ComputeServerPhpReasonType3Type1
                | None,
                data,
            )

        reason = _parse_reason(d.pop("reason"))

        server_default = d.pop("server_default")

        line_default = d.pop("line_default")

        compute_server_php = cls(
            managed=managed,
            installed=installed,
            default=default,
            default_installed=default_installed,
            offered=offered,
            reason=reason,
            server_default=server_default,
            line_default=line_default,
        )

        compute_server_php.additional_properties = d
        return compute_server_php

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
