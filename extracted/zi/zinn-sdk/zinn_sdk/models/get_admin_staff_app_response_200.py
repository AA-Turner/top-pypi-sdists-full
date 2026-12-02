from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.staff_app_build import StaffAppBuild


T = TypeVar("T", bound="GetAdminStaffAppResponse200")


@_attrs_define
class GetAdminStaffAppResponse200:
    """
    Attributes:
        app (None | StaffAppBuild): The Android app (TWA APK), or null.
        windows (None | StaffAppBuild): The Windows desktop app (J50): an installer for the same screen with desktop
            notifications, sound and a tray icon, or null.
    """

    app: None | StaffAppBuild
    windows: None | StaffAppBuild
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.staff_app_build import StaffAppBuild  # noqa: PLC0415

        app: dict[str, Any] | None
        if isinstance(self.app, StaffAppBuild):
            app = self.app.to_dict()
        else:
            app = self.app

        windows: dict[str, Any] | None
        if isinstance(self.windows, StaffAppBuild):
            windows = self.windows.to_dict()
        else:
            windows = self.windows

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "app": app,
                "windows": windows,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.staff_app_build import StaffAppBuild  # noqa: PLC0415

        d = dict(src_dict)

        def _parse_app(data: object) -> None | StaffAppBuild:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                app_type_1 = StaffAppBuild.from_dict(data)

                return app_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | StaffAppBuild, data)

        app = _parse_app(d.pop("app"))

        def _parse_windows(data: object) -> None | StaffAppBuild:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                windows_type_1 = StaffAppBuild.from_dict(data)

                return windows_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | StaffAppBuild, data)

        windows = _parse_windows(d.pop("windows"))

        get_admin_staff_app_response_200 = cls(
            app=app,
            windows=windows,
        )

        get_admin_staff_app_response_200.additional_properties = d
        return get_admin_staff_app_response_200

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
