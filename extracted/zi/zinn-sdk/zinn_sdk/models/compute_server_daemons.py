from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.compute_server_daemons_reason_type_1 import ComputeServerDaemonsReasonType1
from ..models.compute_server_daemons_reason_type_2_type_1 import ComputeServerDaemonsReasonType2Type1
from ..models.compute_server_daemons_reason_type_3_type_1 import ComputeServerDaemonsReasonType3Type1

if TYPE_CHECKING:
    from ..models.compute_server_daemon import ComputeServerDaemon


T = TypeVar("T", bound="ComputeServerDaemons")


@_attrs_define
class ComputeServerDaemons:
    """The background processes a server keeps running for its login user (read live).

    Attributes:
        managed (bool): True when the platform runs this server as a site host.
        reason (ComputeServerDaemonsReasonType1 | ComputeServerDaemonsReasonType2Type1 |
            ComputeServerDaemonsReasonType3Type1 | None): `null` on a reading (then an empty `data` means no processes);
            otherwise why nothing was read.
        login_user (str): The account the processes run as.
        max_daemons (int): The most background processes one server keeps.
        max_processes (int): The most copies of one process.
        data (list[ComputeServerDaemon]):
    """

    managed: bool
    reason: (
        ComputeServerDaemonsReasonType1
        | ComputeServerDaemonsReasonType2Type1
        | ComputeServerDaemonsReasonType3Type1
        | None
    )
    login_user: str
    max_daemons: int
    max_processes: int
    data: list[ComputeServerDaemon]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        managed = self.managed

        reason: None | str
        if isinstance(self.reason, ComputeServerDaemonsReasonType1):
            reason = self.reason.value
        elif isinstance(self.reason, ComputeServerDaemonsReasonType2Type1):
            reason = self.reason.value
        elif isinstance(self.reason, ComputeServerDaemonsReasonType3Type1):
            reason = self.reason.value
        else:
            reason = self.reason

        login_user = self.login_user

        max_daemons = self.max_daemons

        max_processes = self.max_processes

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
                "max_daemons": max_daemons,
                "max_processes": max_processes,
                "data": data,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.compute_server_daemon import ComputeServerDaemon  # noqa: PLC0415

        d = dict(src_dict)
        managed = d.pop("managed")

        def _parse_reason(
            data: object,
        ) -> (
            ComputeServerDaemonsReasonType1
            | ComputeServerDaemonsReasonType2Type1
            | ComputeServerDaemonsReasonType3Type1
            | None
        ):
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                reason_type_1 = ComputeServerDaemonsReasonType1(data)

                return reason_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            try:
                if not isinstance(data, str):
                    raise TypeError()
                reason_type_2_type_1 = ComputeServerDaemonsReasonType2Type1(data)

                return reason_type_2_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            try:
                if not isinstance(data, str):
                    raise TypeError()
                reason_type_3_type_1 = ComputeServerDaemonsReasonType3Type1(data)

                return reason_type_3_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(
                ComputeServerDaemonsReasonType1
                | ComputeServerDaemonsReasonType2Type1
                | ComputeServerDaemonsReasonType3Type1
                | None,
                data,
            )

        reason = _parse_reason(d.pop("reason"))

        login_user = d.pop("login_user")

        max_daemons = d.pop("max_daemons")

        max_processes = d.pop("max_processes")

        data = []
        _data = d.pop("data")
        for data_item_data in _data:
            data_item = ComputeServerDaemon.from_dict(data_item_data)

            data.append(data_item)

        compute_server_daemons = cls(
            managed=managed,
            reason=reason,
            login_user=login_user,
            max_daemons=max_daemons,
            max_processes=max_processes,
            data=data,
        )

        compute_server_daemons.additional_properties = d
        return compute_server_daemons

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
