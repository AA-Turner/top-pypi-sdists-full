from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define

from ..models.panel_licence_state import PanelLicenceState
from ..models.panel_licence_target_kind import PanelLicenceTargetKind

T = TypeVar("T", bound="PanelLicence")


@_attrs_define
class PanelLicence:
    """One control-panel licence bought for one machine.

    Attributes:
        id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        product_code (str): The `PanelProduct.code` this licence is for.
        state (PanelLicenceState): ⛔ `suspended` is **not** a synonym for released. The charge has stopped and the
            record has not: the licence returns automatically when the account is back in good standing, with no ticket and
            no re-ordering.

            ⛔ `pending` is still BILLING. The supplier charges from the moment the purchase returns, so a row stuck pending
            because our own activation step failed is the most expensive kind to treat as free — it is exactly the orphan
            nobody looks for.
        target_kind (PanelLicenceTargetKind): Whose machine this licence runs on. ⛔ Stored rather than derived from
            whether `server_id` is set: *"did we build this machine"* and *"whose problem is it when the disk fills"* are
            different questions, and support scope must not silently follow a foreign key.
        server_id (None | UUID): Our machine, when there is one. Null for a customer-owned server.
        bound_ip (None | str): The address the licence is registered against at the supplier. ⛔ This is what releasing
            needs — by teardown the machine may be gone, and a licence we cannot release bills monthly for ever.
        key_number (str): The panel-facing key number (`PLSK.01234567`) — an identifier, not a secret. ⛔ The activation
            code itself is never returned by this API; it lives in Vault.
        price_minor (int): What the customer is charged per month, in minor units, frozen at purchase. A copy rather
            than a join, so an operator repricing the catalogue cannot move an existing customer's bill.
        currency (str):
        message (str): Why it failed or was suspended, in a sentence the customer reads.
        activated_at (datetime.datetime | None):
    """

    id: UUID
    product_code: str
    state: PanelLicenceState
    target_kind: PanelLicenceTargetKind
    server_id: None | UUID
    bound_ip: None | str
    key_number: str
    price_minor: int
    currency: str
    message: str
    activated_at: datetime.datetime | None

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        product_code = self.product_code

        state = self.state.value

        target_kind = self.target_kind.value

        server_id: None | str
        if isinstance(self.server_id, UUID):
            server_id = str(self.server_id)
        else:
            server_id = self.server_id

        bound_ip: None | str
        bound_ip = self.bound_ip

        key_number = self.key_number

        price_minor = self.price_minor

        currency = self.currency

        message = self.message

        activated_at: None | str
        if isinstance(self.activated_at, datetime.datetime):
            activated_at = self.activated_at.isoformat()
        else:
            activated_at = self.activated_at

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "id": id,
                "product_code": product_code,
                "state": state,
                "target_kind": target_kind,
                "server_id": server_id,
                "bound_ip": bound_ip,
                "key_number": key_number,
                "price_minor": price_minor,
                "currency": currency,
                "message": message,
                "activated_at": activated_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        product_code = d.pop("product_code")

        state = PanelLicenceState(d.pop("state"))

        target_kind = PanelLicenceTargetKind(d.pop("target_kind"))

        def _parse_server_id(data: object) -> None | UUID:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                server_id_type_1 = UUID(data)

                return server_id_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | UUID, data)

        server_id = _parse_server_id(d.pop("server_id"))

        def _parse_bound_ip(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        bound_ip = _parse_bound_ip(d.pop("bound_ip"))

        key_number = d.pop("key_number")

        price_minor = d.pop("price_minor")

        currency = d.pop("currency")

        message = d.pop("message")

        def _parse_activated_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                activated_at_type_0 = datetime.datetime.fromisoformat(data)

                return activated_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        activated_at = _parse_activated_at(d.pop("activated_at"))

        panel_licence = cls(
            id=id,
            product_code=product_code,
            state=state,
            target_kind=target_kind,
            server_id=server_id,
            bound_ip=bound_ip,
            key_number=key_number,
            price_minor=price_minor,
            currency=currency,
            message=message,
            activated_at=activated_at,
        )

        return panel_licence
