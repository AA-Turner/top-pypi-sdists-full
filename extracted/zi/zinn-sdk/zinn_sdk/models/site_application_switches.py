from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.site_application_switches_application_type_0 import SiteApplicationSwitchesApplicationType0
    from ..models.site_application_switches_switches import SiteApplicationSwitchesSwitches


T = TypeVar("T", bound="SiteApplicationSwitches")


@_attrs_define
class SiteApplicationSwitches:
    """The application's own debug and maintenance switches (P3-115). `switches` is read from the site; it is empty when
    `available` is false.

        Attributes:
            available (bool): False when this site's application has no switch we can change.
            application (None | SiteApplicationSwitchesApplicationType0):
            switches (SiteApplicationSwitchesSwitches):
            debug_setting (str | Unset): The setting the debug switch changes, in the application's own words. Example:
                $debug, $error_reporting.
            debug_shows_visitors (bool | Unset): True when debug shows error details to visitors, not only in a log.
            offers_maintenance (bool | Unset): True when the application has its own maintenance mode we can switch.
    """

    available: bool
    application: None | SiteApplicationSwitchesApplicationType0
    switches: SiteApplicationSwitchesSwitches
    debug_setting: str | Unset = UNSET
    debug_shows_visitors: bool | Unset = UNSET
    offers_maintenance: bool | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.site_application_switches_application_type_0 import SiteApplicationSwitchesApplicationType0  # noqa: PLC0415

        available = self.available

        application: dict[str, Any] | None
        if isinstance(self.application, SiteApplicationSwitchesApplicationType0):
            application = self.application.to_dict()
        else:
            application = self.application

        switches = self.switches.to_dict()

        debug_setting = self.debug_setting

        debug_shows_visitors = self.debug_shows_visitors

        offers_maintenance = self.offers_maintenance

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "available": available,
                "application": application,
                "switches": switches,
            }
        )
        if debug_setting is not UNSET:
            field_dict["debug_setting"] = debug_setting
        if debug_shows_visitors is not UNSET:
            field_dict["debug_shows_visitors"] = debug_shows_visitors
        if offers_maintenance is not UNSET:
            field_dict["offers_maintenance"] = offers_maintenance

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.site_application_switches_application_type_0 import SiteApplicationSwitchesApplicationType0  # noqa: PLC0415
        from ..models.site_application_switches_switches import SiteApplicationSwitchesSwitches  # noqa: PLC0415

        d = dict(src_dict)
        available = d.pop("available")

        def _parse_application(data: object) -> None | SiteApplicationSwitchesApplicationType0:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                application_type_0 = SiteApplicationSwitchesApplicationType0.from_dict(data)

                return application_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | SiteApplicationSwitchesApplicationType0, data)

        application = _parse_application(d.pop("application"))

        switches = SiteApplicationSwitchesSwitches.from_dict(d.pop("switches"))

        debug_setting = d.pop("debug_setting", UNSET)

        debug_shows_visitors = d.pop("debug_shows_visitors", UNSET)

        offers_maintenance = d.pop("offers_maintenance", UNSET)

        site_application_switches = cls(
            available=available,
            application=application,
            switches=switches,
            debug_setting=debug_setting,
            debug_shows_visitors=debug_shows_visitors,
            offers_maintenance=offers_maintenance,
        )

        site_application_switches.additional_properties = d
        return site_application_switches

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
