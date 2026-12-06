from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define

if TYPE_CHECKING:
    from ..models.site_lve_state import SiteLveState
    from ..models.site_php_banded_option import SitePhpBandedOption
    from ..models.site_php_extension import SitePhpExtension


T = TypeVar("T", bound="SitePhpSettings")


@_attrs_define
class SitePhpSettings:
    """A site's PHP extensions, its changeable `php.ini` settings with the plan's ceilings, and its LVE resource tier, §7
    and §7b.

        Attributes:
            php_version (str): The alt-php version this site runs, dotted (`8.3`). Empty if unset.
            extensions (list[SitePhpExtension]):
            ini (list[SitePhpBandedOption]):
            lve (None | SiteLveState): The site's resource tier and its 24-hour throttle history. `null` when the machine
                serving the site has no CloudLinux LVE (a customer's own server), so no tier or history exists to show.
            applied_at (datetime.datetime | None): When these settings were last confirmed by the machine. `null` means they
                have never been pushed — a different fact from "pushed and matched", and the only one of the two that needs an
                engineer.
    """

    php_version: str
    extensions: list[SitePhpExtension]
    ini: list[SitePhpBandedOption]
    lve: None | SiteLveState
    applied_at: datetime.datetime | None

    def to_dict(self) -> dict[str, Any]:
        from ..models.site_lve_state import SiteLveState  # noqa: PLC0415

        php_version = self.php_version

        extensions = []
        for extensions_item_data in self.extensions:
            extensions_item = extensions_item_data.to_dict()
            extensions.append(extensions_item)

        ini = []
        for ini_item_data in self.ini:
            ini_item = ini_item_data.to_dict()
            ini.append(ini_item)

        lve: dict[str, Any] | None
        if isinstance(self.lve, SiteLveState):
            lve = self.lve.to_dict()
        else:
            lve = self.lve

        applied_at: None | str
        if isinstance(self.applied_at, datetime.datetime):
            applied_at = self.applied_at.isoformat()
        else:
            applied_at = self.applied_at

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "php_version": php_version,
                "extensions": extensions,
                "ini": ini,
                "lve": lve,
                "applied_at": applied_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.site_lve_state import SiteLveState  # noqa: PLC0415
        from ..models.site_php_banded_option import SitePhpBandedOption  # noqa: PLC0415
        from ..models.site_php_extension import SitePhpExtension  # noqa: PLC0415

        d = dict(src_dict)
        php_version = d.pop("php_version")

        extensions = []
        _extensions = d.pop("extensions")
        for extensions_item_data in _extensions:
            extensions_item = SitePhpExtension.from_dict(extensions_item_data)

            extensions.append(extensions_item)

        ini = []
        _ini = d.pop("ini")
        for ini_item_data in _ini:
            ini_item = SitePhpBandedOption.from_dict(ini_item_data)

            ini.append(ini_item)

        def _parse_lve(data: object) -> None | SiteLveState:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                lve_type_1 = SiteLveState.from_dict(data)

                return lve_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | SiteLveState, data)

        lve = _parse_lve(d.pop("lve"))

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

        site_php_settings = cls(
            php_version=php_version,
            extensions=extensions,
            ini=ini,
            lve=lve,
            applied_at=applied_at,
        )

        return site_php_settings
