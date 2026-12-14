from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.list_managed_database_read_copies_response_200_copies_item import (
        ListManagedDatabaseReadCopiesResponse200CopiesItem,
    )
    from ..models.list_managed_database_read_copies_response_200_refusal_params import (
        ListManagedDatabaseReadCopiesResponse200RefusalParams,
    )


T = TypeVar("T", bound="ListManagedDatabaseReadCopiesResponse200")


@_attrs_define
class ListManagedDatabaseReadCopiesResponse200:
    """
    Attributes:
        read_host (None | str):
        read_port (int | None):
        lag_seconds (float | None):
        limit (int):
        can_add (bool):
        refusal (None | str):
        refusal_key (None | str): The refusal's catalogue key, so a client prints it in the reader's language.
        refusal_params (ListManagedDatabaseReadCopiesResponse200RefusalParams):
        copies (list[ListManagedDatabaseReadCopiesResponse200CopiesItem]):
    """

    read_host: None | str
    read_port: int | None
    lag_seconds: float | None
    limit: int
    can_add: bool
    refusal: None | str
    refusal_key: None | str
    refusal_params: ListManagedDatabaseReadCopiesResponse200RefusalParams
    copies: list[ListManagedDatabaseReadCopiesResponse200CopiesItem]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        read_host: None | str
        read_host = self.read_host

        read_port: int | None
        read_port = self.read_port

        lag_seconds: float | None
        lag_seconds = self.lag_seconds

        limit = self.limit

        can_add = self.can_add

        refusal: None | str
        refusal = self.refusal

        refusal_key: None | str
        refusal_key = self.refusal_key

        refusal_params = self.refusal_params.to_dict()

        copies = []
        for copies_item_data in self.copies:
            copies_item = copies_item_data.to_dict()
            copies.append(copies_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "read_host": read_host,
                "read_port": read_port,
                "lag_seconds": lag_seconds,
                "limit": limit,
                "can_add": can_add,
                "refusal": refusal,
                "refusal_key": refusal_key,
                "refusal_params": refusal_params,
                "copies": copies,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.list_managed_database_read_copies_response_200_copies_item import (
            ListManagedDatabaseReadCopiesResponse200CopiesItem,  # noqa: PLC0415
        )
        from ..models.list_managed_database_read_copies_response_200_refusal_params import (
            ListManagedDatabaseReadCopiesResponse200RefusalParams,  # noqa: PLC0415
        )

        d = dict(src_dict)

        def _parse_read_host(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        read_host = _parse_read_host(d.pop("read_host"))

        def _parse_read_port(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        read_port = _parse_read_port(d.pop("read_port"))

        def _parse_lag_seconds(data: object) -> float | None:
            if data is None:
                return data
            return cast(float | None, data)

        lag_seconds = _parse_lag_seconds(d.pop("lag_seconds"))

        limit = d.pop("limit")

        can_add = d.pop("can_add")

        def _parse_refusal(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        refusal = _parse_refusal(d.pop("refusal"))

        def _parse_refusal_key(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        refusal_key = _parse_refusal_key(d.pop("refusal_key"))

        refusal_params = ListManagedDatabaseReadCopiesResponse200RefusalParams.from_dict(d.pop("refusal_params"))

        copies = []
        _copies = d.pop("copies")
        for copies_item_data in _copies:
            copies_item = ListManagedDatabaseReadCopiesResponse200CopiesItem.from_dict(copies_item_data)

            copies.append(copies_item)

        list_managed_database_read_copies_response_200 = cls(
            read_host=read_host,
            read_port=read_port,
            lag_seconds=lag_seconds,
            limit=limit,
            can_add=can_add,
            refusal=refusal,
            refusal_key=refusal_key,
            refusal_params=refusal_params,
            copies=copies,
        )

        list_managed_database_read_copies_response_200.additional_properties = d
        return list_managed_database_read_copies_response_200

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
