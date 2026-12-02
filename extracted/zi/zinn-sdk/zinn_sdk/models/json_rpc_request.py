from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.json_rpc_request_jsonrpc import JsonRpcRequestJsonrpc
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.json_rpc_request_params import JsonRpcRequestParams


T = TypeVar("T", bound="JsonRpcRequest")


@_attrs_define
class JsonRpcRequest:
    """A JSON-RPC 2.0 request (or notification, when `id` is omitted).

    Attributes:
        jsonrpc (JsonRpcRequestJsonrpc):
        method (str):  Example: tools/call.
        id (int | str | Unset): Request id (string or number); omit for a notification.
        params (JsonRpcRequestParams | Unset):
    """

    jsonrpc: JsonRpcRequestJsonrpc
    method: str
    id: int | str | Unset = UNSET
    params: JsonRpcRequestParams | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        jsonrpc = self.jsonrpc.value

        method = self.method

        id: int | str | Unset
        if isinstance(self.id, Unset):
            id = UNSET
        else:
            id = self.id

        params: dict[str, Any] | Unset = UNSET
        if not isinstance(self.params, Unset):
            params = self.params.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "jsonrpc": jsonrpc,
                "method": method,
            }
        )
        if id is not UNSET:
            field_dict["id"] = id
        if params is not UNSET:
            field_dict["params"] = params

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.json_rpc_request_params import JsonRpcRequestParams  # noqa: PLC0415

        d = dict(src_dict)
        jsonrpc = JsonRpcRequestJsonrpc(d.pop("jsonrpc"))

        method = d.pop("method")

        def _parse_id(data: object) -> int | str | Unset:
            if isinstance(data, Unset):
                return data
            return cast(int | str | Unset, data)

        id = _parse_id(d.pop("id", UNSET))

        _params = d.pop("params", UNSET)
        params: JsonRpcRequestParams | Unset
        if isinstance(_params, Unset):
            params = UNSET
        else:
            params = JsonRpcRequestParams.from_dict(_params)

        json_rpc_request = cls(
            jsonrpc=jsonrpc,
            method=method,
            id=id,
            params=params,
        )

        json_rpc_request.additional_properties = d
        return json_rpc_request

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
