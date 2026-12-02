from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

from ..models.submit_store_form_response_202_result import SubmitStoreFormResponse202Result

T = TypeVar("T", bound="SubmitStoreFormResponse202")


@_attrs_define
class SubmitStoreFormResponse202:
    """
    Attributes:
        result (SubmitStoreFormResponse202Result):
    """

    result: SubmitStoreFormResponse202Result

    def to_dict(self) -> dict[str, Any]:
        result = self.result.value

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "result": result,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        result = SubmitStoreFormResponse202Result(d.pop("result"))

        submit_store_form_response_202 = cls(
            result=result,
        )

        return submit_store_form_response_202
