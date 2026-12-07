from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.compute_server_logs_reason_type_1 import ComputeServerLogsReasonType1
from ..models.compute_server_logs_reason_type_2_type_1 import ComputeServerLogsReasonType2Type1
from ..models.compute_server_logs_reason_type_3_type_1 import ComputeServerLogsReasonType3Type1
from ..models.compute_server_logs_source import ComputeServerLogsSource
from ..models.compute_server_logs_sources_item import ComputeServerLogsSourcesItem

T = TypeVar("T", bound="ComputeServerLogs")


@_attrs_define
class ComputeServerLogs:
    """The newest lines of one of a server's own logs (read live).

    Attributes:
        managed (bool): True when the platform runs this server as a site host.
        source (ComputeServerLogsSource): The log these lines came from.
        sources (list[ComputeServerLogsSourcesItem]): Every log the card offers, in its order.
        lines (list[str]): The log's newest lines, oldest first; empty when unread or nothing was logged.
        reason (ComputeServerLogsReasonType1 | ComputeServerLogsReasonType2Type1 | ComputeServerLogsReasonType3Type1 |
            None): `null` on a reading (then an empty `lines` means nothing was logged); otherwise why nothing was read.
    """

    managed: bool
    source: ComputeServerLogsSource
    sources: list[ComputeServerLogsSourcesItem]
    lines: list[str]
    reason: ComputeServerLogsReasonType1 | ComputeServerLogsReasonType2Type1 | ComputeServerLogsReasonType3Type1 | None
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        managed = self.managed

        source = self.source.value

        sources = []
        for sources_item_data in self.sources:
            sources_item = sources_item_data.value
            sources.append(sources_item)

        lines = self.lines

        reason: None | str
        if isinstance(self.reason, ComputeServerLogsReasonType1):
            reason = self.reason.value
        elif isinstance(self.reason, ComputeServerLogsReasonType2Type1):
            reason = self.reason.value
        elif isinstance(self.reason, ComputeServerLogsReasonType3Type1):
            reason = self.reason.value
        else:
            reason = self.reason

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "managed": managed,
                "source": source,
                "sources": sources,
                "lines": lines,
                "reason": reason,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        managed = d.pop("managed")

        source = ComputeServerLogsSource(d.pop("source"))

        sources = []
        _sources = d.pop("sources")
        for sources_item_data in _sources:
            sources_item = ComputeServerLogsSourcesItem(sources_item_data)

            sources.append(sources_item)

        lines = cast(list[str], d.pop("lines"))

        def _parse_reason(
            data: object,
        ) -> (
            ComputeServerLogsReasonType1 | ComputeServerLogsReasonType2Type1 | ComputeServerLogsReasonType3Type1 | None
        ):
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                reason_type_1 = ComputeServerLogsReasonType1(data)

                return reason_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            try:
                if not isinstance(data, str):
                    raise TypeError()
                reason_type_2_type_1 = ComputeServerLogsReasonType2Type1(data)

                return reason_type_2_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            try:
                if not isinstance(data, str):
                    raise TypeError()
                reason_type_3_type_1 = ComputeServerLogsReasonType3Type1(data)

                return reason_type_3_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(
                ComputeServerLogsReasonType1
                | ComputeServerLogsReasonType2Type1
                | ComputeServerLogsReasonType3Type1
                | None,
                data,
            )

        reason = _parse_reason(d.pop("reason"))

        compute_server_logs = cls(
            managed=managed,
            source=source,
            sources=sources,
            lines=lines,
            reason=reason,
        )

        compute_server_logs.additional_properties = d
        return compute_server_logs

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
