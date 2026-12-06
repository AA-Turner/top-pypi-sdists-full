from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.compute_server_databases_reason_type_1 import ComputeServerDatabasesReasonType1
from ..models.compute_server_databases_reason_type_2_type_1 import ComputeServerDatabasesReasonType2Type1
from ..models.compute_server_databases_reason_type_3_type_1 import ComputeServerDatabasesReasonType3Type1

if TYPE_CHECKING:
    from ..models.compute_server_database import ComputeServerDatabase


T = TypeVar("T", bound="ComputeServerDatabases")


@_attrs_define
class ComputeServerDatabases:
    """The MariaDB databases on one server, read live.

    Attributes:
        managed (bool): True when the platform runs this server as a site host.
        reason (ComputeServerDatabasesReasonType1 | ComputeServerDatabasesReasonType2Type1 |
            ComputeServerDatabasesReasonType3Type1 | None): Why there is no list, or null when there is one.
        data (list[ComputeServerDatabase]):
    """

    managed: bool
    reason: (
        ComputeServerDatabasesReasonType1
        | ComputeServerDatabasesReasonType2Type1
        | ComputeServerDatabasesReasonType3Type1
        | None
    )
    data: list[ComputeServerDatabase]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        managed = self.managed

        reason: None | str
        if isinstance(self.reason, ComputeServerDatabasesReasonType1):
            reason = self.reason.value
        elif isinstance(self.reason, ComputeServerDatabasesReasonType2Type1):
            reason = self.reason.value
        elif isinstance(self.reason, ComputeServerDatabasesReasonType3Type1):
            reason = self.reason.value
        else:
            reason = self.reason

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
                "data": data,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.compute_server_database import ComputeServerDatabase  # noqa: PLC0415

        d = dict(src_dict)
        managed = d.pop("managed")

        def _parse_reason(
            data: object,
        ) -> (
            ComputeServerDatabasesReasonType1
            | ComputeServerDatabasesReasonType2Type1
            | ComputeServerDatabasesReasonType3Type1
            | None
        ):
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                reason_type_1 = ComputeServerDatabasesReasonType1(data)

                return reason_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            try:
                if not isinstance(data, str):
                    raise TypeError()
                reason_type_2_type_1 = ComputeServerDatabasesReasonType2Type1(data)

                return reason_type_2_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            try:
                if not isinstance(data, str):
                    raise TypeError()
                reason_type_3_type_1 = ComputeServerDatabasesReasonType3Type1(data)

                return reason_type_3_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(
                ComputeServerDatabasesReasonType1
                | ComputeServerDatabasesReasonType2Type1
                | ComputeServerDatabasesReasonType3Type1
                | None,
                data,
            )

        reason = _parse_reason(d.pop("reason"))

        data = []
        _data = d.pop("data")
        for data_item_data in _data:
            data_item = ComputeServerDatabase.from_dict(data_item_data)

            data.append(data_item)

        compute_server_databases = cls(
            managed=managed,
            reason=reason,
            data=data,
        )

        compute_server_databases.additional_properties = d
        return compute_server_databases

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
