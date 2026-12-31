from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.get_app_booking_slots_response_200_services_item import GetAppBookingSlotsResponse200ServicesItem
    from ..models.get_app_booking_slots_response_200_staff_item import GetAppBookingSlotsResponse200StaffItem
    from ..models.get_app_booking_slots_response_200_times_item import GetAppBookingSlotsResponse200TimesItem


T = TypeVar("T", bound="GetAppBookingSlotsResponse200")


@_attrs_define
class GetAppBookingSlotsResponse200:
    """
    Attributes:
        time_zone (str | Unset):
        from_ (datetime.date | Unset):
        days (int | Unset):
        service (None | str | Unset):
        services (list[GetAppBookingSlotsResponse200ServicesItem] | Unset):
        staff (list[GetAppBookingSlotsResponse200StaffItem] | Unset):
        times (list[GetAppBookingSlotsResponse200TimesItem] | Unset):
    """

    time_zone: str | Unset = UNSET
    from_: datetime.date | Unset = UNSET
    days: int | Unset = UNSET
    service: None | str | Unset = UNSET
    services: list[GetAppBookingSlotsResponse200ServicesItem] | Unset = UNSET
    staff: list[GetAppBookingSlotsResponse200StaffItem] | Unset = UNSET
    times: list[GetAppBookingSlotsResponse200TimesItem] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        time_zone = self.time_zone

        from_: str | Unset = UNSET
        if not isinstance(self.from_, Unset):
            from_ = self.from_.isoformat()

        days = self.days

        service: None | str | Unset
        if isinstance(self.service, Unset):
            service = UNSET
        else:
            service = self.service

        services: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.services, Unset):
            services = []
            for services_item_data in self.services:
                services_item = services_item_data.to_dict()
                services.append(services_item)

        staff: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.staff, Unset):
            staff = []
            for staff_item_data in self.staff:
                staff_item = staff_item_data.to_dict()
                staff.append(staff_item)

        times: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.times, Unset):
            times = []
            for times_item_data in self.times:
                times_item = times_item_data.to_dict()
                times.append(times_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if time_zone is not UNSET:
            field_dict["time_zone"] = time_zone
        if from_ is not UNSET:
            field_dict["from"] = from_
        if days is not UNSET:
            field_dict["days"] = days
        if service is not UNSET:
            field_dict["service"] = service
        if services is not UNSET:
            field_dict["services"] = services
        if staff is not UNSET:
            field_dict["staff"] = staff
        if times is not UNSET:
            field_dict["times"] = times

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.get_app_booking_slots_response_200_services_item import GetAppBookingSlotsResponse200ServicesItem  # noqa: PLC0415
        from ..models.get_app_booking_slots_response_200_staff_item import GetAppBookingSlotsResponse200StaffItem  # noqa: PLC0415
        from ..models.get_app_booking_slots_response_200_times_item import GetAppBookingSlotsResponse200TimesItem  # noqa: PLC0415

        d = dict(src_dict)
        time_zone = d.pop("time_zone", UNSET)

        _from_ = d.pop("from", UNSET)
        from_: datetime.date | Unset
        if isinstance(_from_, Unset):
            from_ = UNSET
        else:
            from_ = datetime.date.fromisoformat(_from_)

        days = d.pop("days", UNSET)

        def _parse_service(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        service = _parse_service(d.pop("service", UNSET))

        _services = d.pop("services", UNSET)
        services: list[GetAppBookingSlotsResponse200ServicesItem] | Unset = UNSET
        if _services is not UNSET:
            services = []
            for services_item_data in _services:
                services_item = GetAppBookingSlotsResponse200ServicesItem.from_dict(services_item_data)

                services.append(services_item)

        _staff = d.pop("staff", UNSET)
        staff: list[GetAppBookingSlotsResponse200StaffItem] | Unset = UNSET
        if _staff is not UNSET:
            staff = []
            for staff_item_data in _staff:
                staff_item = GetAppBookingSlotsResponse200StaffItem.from_dict(staff_item_data)

                staff.append(staff_item)

        _times = d.pop("times", UNSET)
        times: list[GetAppBookingSlotsResponse200TimesItem] | Unset = UNSET
        if _times is not UNSET:
            times = []
            for times_item_data in _times:
                times_item = GetAppBookingSlotsResponse200TimesItem.from_dict(times_item_data)

                times.append(times_item)

        get_app_booking_slots_response_200 = cls(
            time_zone=time_zone,
            from_=from_,
            days=days,
            service=service,
            services=services,
            staff=staff,
            times=times,
        )

        get_app_booking_slots_response_200.additional_properties = d
        return get_app_booking_slots_response_200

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
