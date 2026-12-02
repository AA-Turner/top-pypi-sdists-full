from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.platform_status import PlatformStatus


T = TypeVar("T", bound="GetPlatformStatusResponse200")


@_attrs_define
class GetPlatformStatusResponse200:
    """
    Attributes:
        data (PlatformStatus): Is anything wrong right now. The same content the alert e-mails carry, without waiting
            for one to arrive.

            `verdict: unknown` is a first-class answer and OUTRANKS the counts. If Alertmanager could not be read, or the
            always-firing `Watchdog` heartbeat is absent, then an empty alert list proves nothing - it means the thing that
            reports problems is itself broken. A screen that rendered that as green would be the false-green this platform
            has shipped repeatedly.
    """

    data: PlatformStatus
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        data = self.data.to_dict()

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
        from ..models.platform_status import PlatformStatus  # noqa: PLC0415

        d = dict(src_dict)
        data = PlatformStatus.from_dict(d.pop("data"))

        get_platform_status_response_200 = cls(
            data=data,
        )

        get_platform_status_response_200.additional_properties = d
        return get_platform_status_response_200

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
