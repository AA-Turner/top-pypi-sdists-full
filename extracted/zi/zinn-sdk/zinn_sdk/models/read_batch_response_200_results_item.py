from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.read_batch_response_200_results_item_headers import ReadBatchResponse200ResultsItemHeaders


T = TypeVar("T", bound="ReadBatchResponse200ResultsItem")


@_attrs_define
class ReadBatchResponse200ResultsItem:
    """
    Attributes:
        url (str): The entry as it was requested.
        status (int): The HTTP status the direct call would have returned.
        headers (ReadBatchResponse200ResultsItemHeaders): The entry's own response headers that a client reads.
        body (str): The entry's response body as text (JSON for these reads), empty when it had none.
    """

    url: str
    status: int
    headers: ReadBatchResponse200ResultsItemHeaders
    body: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        url = self.url

        status = self.status

        headers = self.headers.to_dict()

        body = self.body

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "url": url,
                "status": status,
                "headers": headers,
                "body": body,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.read_batch_response_200_results_item_headers import ReadBatchResponse200ResultsItemHeaders  # noqa: PLC0415

        d = dict(src_dict)
        url = d.pop("url")

        status = d.pop("status")

        headers = ReadBatchResponse200ResultsItemHeaders.from_dict(d.pop("headers"))

        body = d.pop("body")

        read_batch_response_200_results_item = cls(
            url=url,
            status=status,
            headers=headers,
            body=body,
        )

        read_batch_response_200_results_item.additional_properties = d
        return read_batch_response_200_results_item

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
