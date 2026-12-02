from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define

from ..models.admin_panel_licence_state import AdminPanelLicenceState
from ..models.admin_panel_licence_target_kind import AdminPanelLicenceTargetKind

T = TypeVar("T", bound="AdminPanelLicence")


@_attrs_define
class AdminPanelLicence:
    """One customer's licence as staff see it. ⛔ Carries `org_id`, which the customer-facing `PanelLicence` deliberately
    does not — this surface is tenant-crossing by design and the org is the only way to route a case to an account.

        Attributes:
            id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
                0190f1a2-3b4c-7d8e-9f01-234567890abc.
            org_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
                0190f1a2-3b4c-7d8e-9f01-234567890abc.
            product_code (str):
            state (AdminPanelLicenceState):
            target_kind (AdminPanelLicenceTargetKind):
            server_id (None | UUID):
            bound_ip (None | str):
            key_number (str): The panel-facing key number. ⛔ An identifier, not a secret — the activation code is never
                returned by this API and lives in Vault.
            price_minor (int):
            currency (str):
            message (str):
            created_at (datetime.datetime):
            activated_at (datetime.datetime | None):
    """

    id: UUID
    org_id: UUID
    product_code: str
    state: AdminPanelLicenceState
    target_kind: AdminPanelLicenceTargetKind
    server_id: None | UUID
    bound_ip: None | str
    key_number: str
    price_minor: int
    currency: str
    message: str
    created_at: datetime.datetime
    activated_at: datetime.datetime | None

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        org_id = str(self.org_id)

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

        created_at = self.created_at.isoformat()

        activated_at: None | str
        if isinstance(self.activated_at, datetime.datetime):
            activated_at = self.activated_at.isoformat()
        else:
            activated_at = self.activated_at

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "id": id,
                "org_id": org_id,
                "product_code": product_code,
                "state": state,
                "target_kind": target_kind,
                "server_id": server_id,
                "bound_ip": bound_ip,
                "key_number": key_number,
                "price_minor": price_minor,
                "currency": currency,
                "message": message,
                "created_at": created_at,
                "activated_at": activated_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        org_id = UUID(d.pop("org_id"))

        product_code = d.pop("product_code")

        state = AdminPanelLicenceState(d.pop("state"))

        target_kind = AdminPanelLicenceTargetKind(d.pop("target_kind"))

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

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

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

        admin_panel_licence = cls(
            id=id,
            org_id=org_id,
            product_code=product_code,
            state=state,
            target_kind=target_kind,
            server_id=server_id,
            bound_ip=bound_ip,
            key_number=key_number,
            price_minor=price_minor,
            currency=currency,
            message=message,
            created_at=created_at,
            activated_at=activated_at,
        )

        return admin_panel_licence
