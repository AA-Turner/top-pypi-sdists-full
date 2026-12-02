from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define

from ..models.buy_panel_licence_request_target_kind import BuyPanelLicenceRequestTargetKind
from ..types import UNSET, Unset

T = TypeVar("T", bound="BuyPanelLicenceRequest")


@_attrs_define
class BuyPanelLicenceRequest:
    """
    Attributes:
        product_code (str):
        currency (str):
        target_kind (BuyPanelLicenceRequestTargetKind | Unset):  Default: BuyPanelLicenceRequestTargetKind.CUSTOMER.
        server_id (None | Unset | UUID): Required when `target_kind` is `ours`.
        bound_ip (None | str | Unset): The machine's IP. ⛔ **Required when `target_kind` is `customer`** and refused
            rather than defaulted: a licence registered against a guessed address is bound to somebody else's server, at our
            expense, and unreleasable by us.
    """

    product_code: str
    currency: str
    target_kind: BuyPanelLicenceRequestTargetKind | Unset = BuyPanelLicenceRequestTargetKind.CUSTOMER
    server_id: None | Unset | UUID = UNSET
    bound_ip: None | str | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        product_code = self.product_code

        currency = self.currency

        target_kind: str | Unset = UNSET
        if not isinstance(self.target_kind, Unset):
            target_kind = self.target_kind.value

        server_id: None | str | Unset
        if isinstance(self.server_id, Unset):
            server_id = UNSET
        elif isinstance(self.server_id, UUID):
            server_id = str(self.server_id)
        else:
            server_id = self.server_id

        bound_ip: None | str | Unset
        if isinstance(self.bound_ip, Unset):
            bound_ip = UNSET
        else:
            bound_ip = self.bound_ip

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "product_code": product_code,
                "currency": currency,
            }
        )
        if target_kind is not UNSET:
            field_dict["target_kind"] = target_kind
        if server_id is not UNSET:
            field_dict["server_id"] = server_id
        if bound_ip is not UNSET:
            field_dict["bound_ip"] = bound_ip

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        product_code = d.pop("product_code")

        currency = d.pop("currency")

        _target_kind = d.pop("target_kind", UNSET)
        target_kind: BuyPanelLicenceRequestTargetKind | Unset
        if isinstance(_target_kind, Unset):
            target_kind = UNSET
        else:
            target_kind = BuyPanelLicenceRequestTargetKind(_target_kind)

        def _parse_server_id(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                server_id_type_1 = UUID(data)

                return server_id_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        server_id = _parse_server_id(d.pop("server_id", UNSET))

        def _parse_bound_ip(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        bound_ip = _parse_bound_ip(d.pop("bound_ip", UNSET))

        buy_panel_licence_request = cls(
            product_code=product_code,
            currency=currency,
            target_kind=target_kind,
            server_id=server_id,
            bound_ip=bound_ip,
        )

        return buy_panel_licence_request
