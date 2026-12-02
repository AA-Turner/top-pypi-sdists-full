from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.site_application_reinstall_refusal_type_1 import SiteApplicationReinstallRefusalType1
from ..models.site_application_reinstall_refusal_type_2_type_1 import SiteApplicationReinstallRefusalType2Type1
from ..models.site_application_reinstall_refusal_type_3_type_1 import SiteApplicationReinstallRefusalType3Type1

if TYPE_CHECKING:
    from ..models.site_application_reinstall_application_type_0 import SiteApplicationReinstallApplicationType0
    from ..models.site_application_reinstall_modes_item import SiteApplicationReinstallModesItem
    from ..models.site_application_reinstall_run_type_0 import SiteApplicationReinstallRunType0


T = TypeVar("T", bound="SiteApplicationReinstall")


@_attrs_define
class SiteApplicationReinstall:
    """
    Attributes:
        site_id (UUID):
        primary_domain (str):
        available (bool):
        refusal (None | SiteApplicationReinstallRefusalType1 | SiteApplicationReinstallRefusalType2Type1 |
            SiteApplicationReinstallRefusalType3Type1): Why the site cannot be reinstalled; `null` when it can.
        application (None | SiteApplicationReinstallApplicationType0):
        modes (list[SiteApplicationReinstallModesItem]):
        run (None | SiteApplicationReinstallRunType0): The latest reinstall of this site; `null` when there has never
            been one.
    """

    site_id: UUID
    primary_domain: str
    available: bool
    refusal: (
        None
        | SiteApplicationReinstallRefusalType1
        | SiteApplicationReinstallRefusalType2Type1
        | SiteApplicationReinstallRefusalType3Type1
    )
    application: None | SiteApplicationReinstallApplicationType0
    modes: list[SiteApplicationReinstallModesItem]
    run: None | SiteApplicationReinstallRunType0
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.site_application_reinstall_application_type_0 import SiteApplicationReinstallApplicationType0  # noqa: PLC0415
        from ..models.site_application_reinstall_run_type_0 import SiteApplicationReinstallRunType0  # noqa: PLC0415

        site_id = str(self.site_id)

        primary_domain = self.primary_domain

        available = self.available

        refusal: None | str
        if isinstance(self.refusal, SiteApplicationReinstallRefusalType1):
            refusal = self.refusal.value
        elif isinstance(self.refusal, SiteApplicationReinstallRefusalType2Type1):
            refusal = self.refusal.value
        elif isinstance(self.refusal, SiteApplicationReinstallRefusalType3Type1):
            refusal = self.refusal.value
        else:
            refusal = self.refusal

        application: dict[str, Any] | None
        if isinstance(self.application, SiteApplicationReinstallApplicationType0):
            application = self.application.to_dict()
        else:
            application = self.application

        modes = []
        for modes_item_data in self.modes:
            modes_item = modes_item_data.to_dict()
            modes.append(modes_item)

        run: dict[str, Any] | None
        if isinstance(self.run, SiteApplicationReinstallRunType0):
            run = self.run.to_dict()
        else:
            run = self.run

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "site_id": site_id,
                "primary_domain": primary_domain,
                "available": available,
                "refusal": refusal,
                "application": application,
                "modes": modes,
                "run": run,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.site_application_reinstall_application_type_0 import SiteApplicationReinstallApplicationType0  # noqa: PLC0415
        from ..models.site_application_reinstall_modes_item import SiteApplicationReinstallModesItem  # noqa: PLC0415
        from ..models.site_application_reinstall_run_type_0 import SiteApplicationReinstallRunType0  # noqa: PLC0415

        d = dict(src_dict)
        site_id = UUID(d.pop("site_id"))

        primary_domain = d.pop("primary_domain")

        available = d.pop("available")

        def _parse_refusal(
            data: object,
        ) -> (
            None
            | SiteApplicationReinstallRefusalType1
            | SiteApplicationReinstallRefusalType2Type1
            | SiteApplicationReinstallRefusalType3Type1
        ):
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                refusal_type_1 = SiteApplicationReinstallRefusalType1(data)

                return refusal_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            try:
                if not isinstance(data, str):
                    raise TypeError()
                refusal_type_2_type_1 = SiteApplicationReinstallRefusalType2Type1(data)

                return refusal_type_2_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            try:
                if not isinstance(data, str):
                    raise TypeError()
                refusal_type_3_type_1 = SiteApplicationReinstallRefusalType3Type1(data)

                return refusal_type_3_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(
                None
                | SiteApplicationReinstallRefusalType1
                | SiteApplicationReinstallRefusalType2Type1
                | SiteApplicationReinstallRefusalType3Type1,
                data,
            )

        refusal = _parse_refusal(d.pop("refusal"))

        def _parse_application(data: object) -> None | SiteApplicationReinstallApplicationType0:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                application_type_0 = SiteApplicationReinstallApplicationType0.from_dict(data)

                return application_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | SiteApplicationReinstallApplicationType0, data)

        application = _parse_application(d.pop("application"))

        modes = []
        _modes = d.pop("modes")
        for modes_item_data in _modes:
            modes_item = SiteApplicationReinstallModesItem.from_dict(modes_item_data)

            modes.append(modes_item)

        def _parse_run(data: object) -> None | SiteApplicationReinstallRunType0:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                run_type_0 = SiteApplicationReinstallRunType0.from_dict(data)

                return run_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | SiteApplicationReinstallRunType0, data)

        run = _parse_run(d.pop("run"))

        site_application_reinstall = cls(
            site_id=site_id,
            primary_domain=primary_domain,
            available=available,
            refusal=refusal,
            application=application,
            modes=modes,
            run=run,
        )

        site_application_reinstall.additional_properties = d
        return site_application_reinstall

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
