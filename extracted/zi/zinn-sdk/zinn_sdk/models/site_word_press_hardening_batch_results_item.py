from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

from ..models.site_word_press_hardening_batch_results_item_result import SiteWordPressHardeningBatchResultsItemResult
from ..types import UNSET, Unset

T = TypeVar("T", bound="SiteWordPressHardeningBatchResultsItem")


@_attrs_define
class SiteWordPressHardeningBatchResultsItem:
    """
    Attributes:
        key (str): The measure.
        result (SiteWordPressHardeningBatchResultsItemResult): `applied` = written and confirmed; `already` = in place,
            nothing written; `failed` = not applied, `detail` says why.
        detail (str | Unset): Why it failed, in the customer's sentence.
    """

    key: str
    result: SiteWordPressHardeningBatchResultsItemResult
    detail: str | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        key = self.key

        result = self.result.value

        detail = self.detail

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "key": key,
                "result": result,
            }
        )
        if detail is not UNSET:
            field_dict["detail"] = detail

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        key = d.pop("key")

        result = SiteWordPressHardeningBatchResultsItemResult(d.pop("result"))

        detail = d.pop("detail", UNSET)

        site_word_press_hardening_batch_results_item = cls(
            key=key,
            result=result,
            detail=detail,
        )

        return site_word_press_hardening_batch_results_item
