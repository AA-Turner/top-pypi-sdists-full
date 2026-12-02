from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.admin_watched_account import AdminWatchedAccount


T = TypeVar("T", bound="AdminWatchedAccountEnvelope")


@_attrs_define
class AdminWatchedAccountEnvelope:
    """
    Attributes:
        data (AdminWatchedAccount | None):
    """

    data: AdminWatchedAccount | None
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.admin_watched_account import AdminWatchedAccount  # noqa: PLC0415

        data: dict[str, Any] | None
        if isinstance(self.data, AdminWatchedAccount):
            data = self.data.to_dict()
        else:
            data = self.data

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "data": data,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.admin_watched_account import AdminWatchedAccount  # noqa: PLC0415

        d = dict(src_dict)

        def _parse_data(data: object) -> AdminWatchedAccount | None:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                data_type_1 = AdminWatchedAccount.from_dict(data)

                return data_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(AdminWatchedAccount | None, data)

        data = _parse_data(d.pop("data"))

        admin_watched_account_envelope = cls(
            data=data,
        )

        admin_watched_account_envelope.additional_properties = d
        return admin_watched_account_envelope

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
