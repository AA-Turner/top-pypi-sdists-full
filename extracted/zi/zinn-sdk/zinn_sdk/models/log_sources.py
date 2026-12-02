from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.log_sources_data import LogSourcesData
    from ..models.log_sources_limits import LogSourcesLimits


T = TypeVar("T", bound="LogSources")


@_attrs_define
class LogSources:
    """
    Attributes:
        data (LogSourcesData): Selectable label name to the values Loki currently holds for it.
        levels (list[str]):
        limits (LogSourcesLimits): The server's hard bounds, published so the console can refuse an out-of-range request
            before making it rather than after.
    """

    data: LogSourcesData
    levels: list[str]
    limits: LogSourcesLimits
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        data = self.data.to_dict()

        levels = self.levels

        limits = self.limits.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "data": data,
                "levels": levels,
                "limits": limits,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.log_sources_data import LogSourcesData  # noqa: PLC0415
        from ..models.log_sources_limits import LogSourcesLimits  # noqa: PLC0415

        d = dict(src_dict)
        data = LogSourcesData.from_dict(d.pop("data"))

        levels = cast(list[str], d.pop("levels"))

        limits = LogSourcesLimits.from_dict(d.pop("limits"))

        log_sources = cls(
            data=data,
            levels=levels,
            limits=limits,
        )

        log_sources.additional_properties = d
        return log_sources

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
