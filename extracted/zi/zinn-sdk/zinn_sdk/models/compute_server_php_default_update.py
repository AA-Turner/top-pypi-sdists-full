from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

T = TypeVar("T", bound="ComputeServerPhpDefaultUpdate")


@_attrs_define
class ComputeServerPhpDefaultUpdate:
    """CP-G6. The PHP version a new site on the server starts on.

    Attributes:
        default (str): A PHP version the server has and the line sells; empty for the line's default.
    """

    default: str

    def to_dict(self) -> dict[str, Any]:
        default = self.default

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "default": default,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        default = d.pop("default")

        compute_server_php_default_update = cls(
            default=default,
        )

        return compute_server_php_default_update
