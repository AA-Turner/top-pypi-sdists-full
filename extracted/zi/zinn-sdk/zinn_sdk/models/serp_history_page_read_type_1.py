from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.serp_history_page_read_type_1_snapshots_item import SerpHistoryPageReadType1SnapshotsItem


T = TypeVar("T", bound="SerpHistoryPageReadType1")


@_attrs_define
class SerpHistoryPageReadType1:
    """
    Attributes:
        keyword_key (str):
        phrase (str):
        period (str): YYYY-MM the read was made in.
        location_code (int):
        language_code (str):
        read_at (datetime.datetime):
        charged_micros (int):
        snapshots (list[SerpHistoryPageReadType1SnapshotsItem]): Oldest first.
    """

    keyword_key: str
    phrase: str
    period: str
    location_code: int
    language_code: str
    read_at: datetime.datetime
    charged_micros: int
    snapshots: list[SerpHistoryPageReadType1SnapshotsItem]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        keyword_key = self.keyword_key

        phrase = self.phrase

        period = self.period

        location_code = self.location_code

        language_code = self.language_code

        read_at = self.read_at.isoformat()

        charged_micros = self.charged_micros

        snapshots = []
        for snapshots_item_data in self.snapshots:
            snapshots_item = snapshots_item_data.to_dict()
            snapshots.append(snapshots_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "keyword_key": keyword_key,
                "phrase": phrase,
                "period": period,
                "location_code": location_code,
                "language_code": language_code,
                "read_at": read_at,
                "charged_micros": charged_micros,
                "snapshots": snapshots,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.serp_history_page_read_type_1_snapshots_item import SerpHistoryPageReadType1SnapshotsItem  # noqa: PLC0415

        d = dict(src_dict)
        keyword_key = d.pop("keyword_key")

        phrase = d.pop("phrase")

        period = d.pop("period")

        location_code = d.pop("location_code")

        language_code = d.pop("language_code")

        read_at = datetime.datetime.fromisoformat(d.pop("read_at"))

        charged_micros = d.pop("charged_micros")

        snapshots = []
        _snapshots = d.pop("snapshots")
        for snapshots_item_data in _snapshots:
            snapshots_item = SerpHistoryPageReadType1SnapshotsItem.from_dict(snapshots_item_data)

            snapshots.append(snapshots_item)

        serp_history_page_read_type_1 = cls(
            keyword_key=keyword_key,
            phrase=phrase,
            period=period,
            location_code=location_code,
            language_code=language_code,
            read_at=read_at,
            charged_micros=charged_micros,
            snapshots=snapshots,
        )

        serp_history_page_read_type_1.additional_properties = d
        return serp_history_page_read_type_1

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
