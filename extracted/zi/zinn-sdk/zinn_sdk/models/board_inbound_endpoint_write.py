from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.board_inbound_endpoint_write_signature_scheme import BoardInboundEndpointWriteSignatureScheme
from ..models.board_inbound_endpoint_write_status import BoardInboundEndpointWriteStatus
from ..types import UNSET, Unset

T = TypeVar("T", bound="BoardInboundEndpointWrite")


@_attrs_define
class BoardInboundEndpointWrite:
    """
    Attributes:
        name (str):
        signature_scheme (BoardInboundEndpointWriteSignatureScheme | Unset): `zinn` verifies `X-Zinn-Signature` over
            `"<timestamp>.<body>"`; `github` verifies GitHub's own `X-Hub-Signature-256` over the body. One route, one rate
            limiter, one log, whichever the sender speaks.
        status (BoardInboundEndpointWriteStatus | Unset):
    """

    name: str
    signature_scheme: BoardInboundEndpointWriteSignatureScheme | Unset = UNSET
    status: BoardInboundEndpointWriteStatus | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        name = self.name

        signature_scheme: str | Unset = UNSET
        if not isinstance(self.signature_scheme, Unset):
            signature_scheme = self.signature_scheme.value

        status: str | Unset = UNSET
        if not isinstance(self.status, Unset):
            status = self.status.value

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "name": name,
            }
        )
        if signature_scheme is not UNSET:
            field_dict["signature_scheme"] = signature_scheme
        if status is not UNSET:
            field_dict["status"] = status

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        name = d.pop("name")

        _signature_scheme = d.pop("signature_scheme", UNSET)
        signature_scheme: BoardInboundEndpointWriteSignatureScheme | Unset
        if isinstance(_signature_scheme, Unset):
            signature_scheme = UNSET
        else:
            signature_scheme = BoardInboundEndpointWriteSignatureScheme(_signature_scheme)

        _status = d.pop("status", UNSET)
        status: BoardInboundEndpointWriteStatus | Unset
        if isinstance(_status, Unset):
            status = UNSET
        else:
            status = BoardInboundEndpointWriteStatus(_status)

        board_inbound_endpoint_write = cls(
            name=name,
            signature_scheme=signature_scheme,
            status=status,
        )

        board_inbound_endpoint_write.additional_properties = d
        return board_inbound_endpoint_write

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
