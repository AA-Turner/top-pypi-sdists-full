from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.log_line import LogLine
    from ..models.log_page_window import LogPageWindow


T = TypeVar("T", bound="LogPage")


@_attrs_define
class LogPage:
    """
    Attributes:
        data (list[LogLine]):
        query (str): The LogQL the engine composed. Returned so an operator can see exactly what was asked - and never
            accepted as input.
        truncated (bool): True when Loki returned exactly the requested number of rows, so there are probably more.
            Reported rather than hidden: "1,000 lines" and "the first 1,000 of many" are different answers and only one is
            safe to conclude from.
        window (LogPageWindow):
        grafana_url (str | Unset): A deep link into Grafana Explore for the same query and window - the escape hatch for
            anyone who wants the full query language, which this console deliberately never exposes.
    """

    data: list[LogLine]
    query: str
    truncated: bool
    window: LogPageWindow
    grafana_url: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        data = []
        for data_item_data in self.data:
            data_item = data_item_data.to_dict()
            data.append(data_item)

        query = self.query

        truncated = self.truncated

        window = self.window.to_dict()

        grafana_url = self.grafana_url

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "data": data,
                "query": query,
                "truncated": truncated,
                "window": window,
            }
        )
        if grafana_url is not UNSET:
            field_dict["grafana_url"] = grafana_url

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.log_line import LogLine  # noqa: PLC0415
        from ..models.log_page_window import LogPageWindow  # noqa: PLC0415

        d = dict(src_dict)
        data = []
        _data = d.pop("data")
        for data_item_data in _data:
            data_item = LogLine.from_dict(data_item_data)

            data.append(data_item)

        query = d.pop("query")

        truncated = d.pop("truncated")

        window = LogPageWindow.from_dict(d.pop("window"))

        grafana_url = d.pop("grafana_url", UNSET)

        log_page = cls(
            data=data,
            query=query,
            truncated=truncated,
            window=window,
            grafana_url=grafana_url,
        )

        log_page.additional_properties = d
        return log_page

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
