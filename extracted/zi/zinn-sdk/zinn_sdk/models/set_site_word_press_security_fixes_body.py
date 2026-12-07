from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

from ..types import UNSET, Unset

T = TypeVar("T", bound="SetSiteWordPressSecurityFixesBody")


@_attrs_define
class SetSiteWordPressSecurityFixesBody:
    """
    Attributes:
        enabled (bool): True to receive automatic security fixes. Example: True.
        deactivate_unfixed (bool | Unset): P3-074. What happens to a vulnerable plugin with NO published fix: true
            switches it off on the next daily check (files and settings kept; each version once, so switching it back on is
            respected), recorded in Recent changes and e-mailed; false (the default) only reports it. Omit to leave the
            stored choice unchanged. Example: False.
    """

    enabled: bool
    deactivate_unfixed: bool | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        enabled = self.enabled

        deactivate_unfixed = self.deactivate_unfixed

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "enabled": enabled,
            }
        )
        if deactivate_unfixed is not UNSET:
            field_dict["deactivate_unfixed"] = deactivate_unfixed

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        enabled = d.pop("enabled")

        deactivate_unfixed = d.pop("deactivate_unfixed", UNSET)

        set_site_word_press_security_fixes_body = cls(
            enabled=enabled,
            deactivate_unfixed=deactivate_unfixed,
        )

        return set_site_word_press_security_fixes_body
