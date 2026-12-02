from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define

if TYPE_CHECKING:
    from ..models.word_press_refresh_result import WordPressRefreshResult


T = TypeVar("T", bound="RefreshWordPressSitesResponse202")


@_attrs_define
class RefreshWordPressSitesResponse202:
    """
    Attributes:
        job_id (str): The background job's id; empty when no requested site was in scope (nothing to collect).
        data (list[WordPressRefreshResult]):
    """

    job_id: str
    data: list[WordPressRefreshResult]

    def to_dict(self) -> dict[str, Any]:
        job_id = self.job_id

        data = []
        for data_item_data in self.data:
            data_item = data_item_data.to_dict()
            data.append(data_item)

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "job_id": job_id,
                "data": data,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.word_press_refresh_result import WordPressRefreshResult  # noqa: PLC0415

        d = dict(src_dict)
        job_id = d.pop("job_id")

        data = []
        _data = d.pop("data")
        for data_item_data in _data:
            data_item = WordPressRefreshResult.from_dict(data_item_data)

            data.append(data_item)

        refresh_word_press_sites_response_202 = cls(
            job_id=job_id,
            data=data,
        )

        return refresh_word_press_sites_response_202
