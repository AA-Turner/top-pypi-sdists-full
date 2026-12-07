from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define

if TYPE_CHECKING:
    from ..models.site_security_fixes_response_data_last_fix_type_1 import SiteSecurityFixesResponseDataLastFixType1
    from ..models.site_security_fixes_response_data_plugin_auto_updates import (
        SiteSecurityFixesResponseDataPluginAutoUpdates,
    )


T = TypeVar("T", bound="SiteSecurityFixesResponseData")


@_attrs_define
class SiteSecurityFixesResponseData:
    """
    Attributes:
        enabled (bool): Whether this site receives automatic security fixes.
        deactivate_unfixed (bool): P3-074. Whether a vulnerable plugin with no published fix is switched off by the
            daily check (false = reported only, the default).
        plugin_auto_updates (SiteSecurityFixesResponseDataPluginAutoUpdates): What the site's plugin auto-update policy
            really covers. `site_wide` is the site-wide switch; `except` names the plugins whose own setting differs from it
            (on when the site is off, off when the site is on).
        last_fix (None | SiteSecurityFixesResponseDataLastFixType1): The newest automatic security fix run, or null if
            none was started.
    """

    enabled: bool
    deactivate_unfixed: bool
    plugin_auto_updates: SiteSecurityFixesResponseDataPluginAutoUpdates
    last_fix: None | SiteSecurityFixesResponseDataLastFixType1

    def to_dict(self) -> dict[str, Any]:
        from ..models.site_security_fixes_response_data_last_fix_type_1 import SiteSecurityFixesResponseDataLastFixType1  # noqa: PLC0415

        enabled = self.enabled

        deactivate_unfixed = self.deactivate_unfixed

        plugin_auto_updates = self.plugin_auto_updates.to_dict()

        last_fix: dict[str, Any] | None
        if isinstance(self.last_fix, SiteSecurityFixesResponseDataLastFixType1):
            last_fix = self.last_fix.to_dict()
        else:
            last_fix = self.last_fix

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "enabled": enabled,
                "deactivate_unfixed": deactivate_unfixed,
                "plugin_auto_updates": plugin_auto_updates,
                "last_fix": last_fix,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.site_security_fixes_response_data_last_fix_type_1 import SiteSecurityFixesResponseDataLastFixType1  # noqa: PLC0415
        from ..models.site_security_fixes_response_data_plugin_auto_updates import (
            SiteSecurityFixesResponseDataPluginAutoUpdates,  # noqa: PLC0415
        )

        d = dict(src_dict)
        enabled = d.pop("enabled")

        deactivate_unfixed = d.pop("deactivate_unfixed")

        plugin_auto_updates = SiteSecurityFixesResponseDataPluginAutoUpdates.from_dict(d.pop("plugin_auto_updates"))

        def _parse_last_fix(data: object) -> None | SiteSecurityFixesResponseDataLastFixType1:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                last_fix_type_1 = SiteSecurityFixesResponseDataLastFixType1.from_dict(data)

                return last_fix_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | SiteSecurityFixesResponseDataLastFixType1, data)

        last_fix = _parse_last_fix(d.pop("last_fix"))

        site_security_fixes_response_data = cls(
            enabled=enabled,
            deactivate_unfixed=deactivate_unfixed,
            plugin_auto_updates=plugin_auto_updates,
            last_fix=last_fix,
        )

        return site_security_fixes_response_data
