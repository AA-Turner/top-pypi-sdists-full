from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define

from ..models.reseller_gateway_connect_mode import ResellerGatewayConnectMode
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.reseller_gateway_connect_values import ResellerGatewayConnectValues


T = TypeVar("T", bound="ResellerGatewayConnect")


@_attrs_define
class ResellerGatewayConnect:
    """
    Attributes:
        values (ResellerGatewayConnectValues): `{settings_key: value}` for the fields the gateway declares. Written to
            Vault, never to a database row, a log line, an audit entry or an error message (CLAUDE.md §2.4).
        mode (ResellerGatewayConnectMode | Unset):
        validate_only (bool | Unset): Check the credentials and return the result without storing.
    """

    values: ResellerGatewayConnectValues
    mode: ResellerGatewayConnectMode | Unset = UNSET
    validate_only: bool | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        values = self.values.to_dict()

        mode: str | Unset = UNSET
        if not isinstance(self.mode, Unset):
            mode = self.mode.value

        validate_only = self.validate_only

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "values": values,
            }
        )
        if mode is not UNSET:
            field_dict["mode"] = mode
        if validate_only is not UNSET:
            field_dict["validate_only"] = validate_only

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.reseller_gateway_connect_values import ResellerGatewayConnectValues  # noqa: PLC0415

        d = dict(src_dict)
        values = ResellerGatewayConnectValues.from_dict(d.pop("values"))

        _mode = d.pop("mode", UNSET)
        mode: ResellerGatewayConnectMode | Unset
        if isinstance(_mode, Unset):
            mode = UNSET
        else:
            mode = ResellerGatewayConnectMode(_mode)

        validate_only = d.pop("validate_only", UNSET)

        reseller_gateway_connect = cls(
            values=values,
            mode=mode,
            validate_only=validate_only,
        )

        return reseller_gateway_connect
