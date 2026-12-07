from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.compute_server_scheduled_tasks_reason_type_1 import ComputeServerScheduledTasksReasonType1
from ..models.compute_server_scheduled_tasks_reason_type_2_type_1 import ComputeServerScheduledTasksReasonType2Type1
from ..models.compute_server_scheduled_tasks_reason_type_3_type_1 import ComputeServerScheduledTasksReasonType3Type1

if TYPE_CHECKING:
    from ..models.compute_server_scheduled_task import ComputeServerScheduledTask


T = TypeVar("T", bound="ComputeServerScheduledTasks")


@_attrs_define
class ComputeServerScheduledTasks:
    """The scheduled tasks of a server's login user (read live).

    Attributes:
        managed (bool): True when the platform runs this server as a site host.
        reason (ComputeServerScheduledTasksReasonType1 | ComputeServerScheduledTasksReasonType2Type1 |
            ComputeServerScheduledTasksReasonType3Type1 | None): `null` on a reading (then an empty `data` means no tasks);
            otherwise why nothing was read.
        login_user (str): The account whose crontab this is.
        data (list[ComputeServerScheduledTask]):
    """

    managed: bool
    reason: (
        ComputeServerScheduledTasksReasonType1
        | ComputeServerScheduledTasksReasonType2Type1
        | ComputeServerScheduledTasksReasonType3Type1
        | None
    )
    login_user: str
    data: list[ComputeServerScheduledTask]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        managed = self.managed

        reason: None | str
        if isinstance(self.reason, ComputeServerScheduledTasksReasonType1):
            reason = self.reason.value
        elif isinstance(self.reason, ComputeServerScheduledTasksReasonType2Type1):
            reason = self.reason.value
        elif isinstance(self.reason, ComputeServerScheduledTasksReasonType3Type1):
            reason = self.reason.value
        else:
            reason = self.reason

        login_user = self.login_user

        data = []
        for data_item_data in self.data:
            data_item = data_item_data.to_dict()
            data.append(data_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "managed": managed,
                "reason": reason,
                "login_user": login_user,
                "data": data,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.compute_server_scheduled_task import ComputeServerScheduledTask  # noqa: PLC0415

        d = dict(src_dict)
        managed = d.pop("managed")

        def _parse_reason(
            data: object,
        ) -> (
            ComputeServerScheduledTasksReasonType1
            | ComputeServerScheduledTasksReasonType2Type1
            | ComputeServerScheduledTasksReasonType3Type1
            | None
        ):
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                reason_type_1 = ComputeServerScheduledTasksReasonType1(data)

                return reason_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            try:
                if not isinstance(data, str):
                    raise TypeError()
                reason_type_2_type_1 = ComputeServerScheduledTasksReasonType2Type1(data)

                return reason_type_2_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            try:
                if not isinstance(data, str):
                    raise TypeError()
                reason_type_3_type_1 = ComputeServerScheduledTasksReasonType3Type1(data)

                return reason_type_3_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(
                ComputeServerScheduledTasksReasonType1
                | ComputeServerScheduledTasksReasonType2Type1
                | ComputeServerScheduledTasksReasonType3Type1
                | None,
                data,
            )

        reason = _parse_reason(d.pop("reason"))

        login_user = d.pop("login_user")

        data = []
        _data = d.pop("data")
        for data_item_data in _data:
            data_item = ComputeServerScheduledTask.from_dict(data_item_data)

            data.append(data_item)

        compute_server_scheduled_tasks = cls(
            managed=managed,
            reason=reason,
            login_user=login_user,
            data=data,
        )

        compute_server_scheduled_tasks.additional_properties = d
        return compute_server_scheduled_tasks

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
