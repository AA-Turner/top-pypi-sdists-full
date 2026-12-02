from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.vector_query_request_filter import VectorQueryRequestFilter


T = TypeVar("T", bound="VectorQueryRequest")


@_attrs_define
class VectorQueryRequest:
    """
    Attributes:
        values (list[float]): The query vector — exactly `dimension` values.
        top_k (int | Unset):  Default: 10.
        filter_ (VectorQueryRequestFilter | Unset): Restrict the search to vectors whose metadata contains these keys
            and values. Containment, not equality of the whole object, so a filter naming one key matches a vector carrying
            that key among others.
    """

    values: list[float]
    top_k: int | Unset = 10
    filter_: VectorQueryRequestFilter | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        values = self.values

        top_k = self.top_k

        filter_: dict[str, Any] | Unset = UNSET
        if not isinstance(self.filter_, Unset):
            filter_ = self.filter_.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "values": values,
            }
        )
        if top_k is not UNSET:
            field_dict["top_k"] = top_k
        if filter_ is not UNSET:
            field_dict["filter"] = filter_

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.vector_query_request_filter import VectorQueryRequestFilter  # noqa: PLC0415

        d = dict(src_dict)
        values = cast(list[float], d.pop("values"))

        top_k = d.pop("top_k", UNSET)

        _filter_ = d.pop("filter", UNSET)
        filter_: VectorQueryRequestFilter | Unset
        if isinstance(_filter_, Unset):
            filter_ = UNSET
        else:
            filter_ = VectorQueryRequestFilter.from_dict(_filter_)

        vector_query_request = cls(
            values=values,
            top_k=top_k,
            filter_=filter_,
        )

        vector_query_request.additional_properties = d
        return vector_query_request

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
