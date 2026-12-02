from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.reseller_client_status import ResellerClientStatus

if TYPE_CHECKING:
    from ..models.reseller_client_owed_item import ResellerClientOwedItem


T = TypeVar("T", bound="ResellerClient")


@_attrs_define
class ResellerClient:
    """One of your client accounts (P5-159).

    Attributes:
        id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        name (str):
        status (ResellerClientStatus):
        default_currency (str):
        created_at (datetime.datetime):
        site_count (int): Live sites in this client account (deleted sites are not counted).
        plan_code (None | str): The client's current plan; null when it has no package yet.
        plan_name (None | str):
        owed (list[ResellerClientOwedItem]): Unpaid total of the client's due and overdue invoices, one entry per
            currency. Empty when nothing is owed.
    """

    id: UUID
    name: str
    status: ResellerClientStatus
    default_currency: str
    created_at: datetime.datetime
    site_count: int
    plan_code: None | str
    plan_name: None | str
    owed: list[ResellerClientOwedItem]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        name = self.name

        status = self.status.value

        default_currency = self.default_currency

        created_at = self.created_at.isoformat()

        site_count = self.site_count

        plan_code: None | str
        plan_code = self.plan_code

        plan_name: None | str
        plan_name = self.plan_name

        owed = []
        for owed_item_data in self.owed:
            owed_item = owed_item_data.to_dict()
            owed.append(owed_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "name": name,
                "status": status,
                "default_currency": default_currency,
                "created_at": created_at,
                "site_count": site_count,
                "plan_code": plan_code,
                "plan_name": plan_name,
                "owed": owed,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.reseller_client_owed_item import ResellerClientOwedItem  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        name = d.pop("name")

        status = ResellerClientStatus(d.pop("status"))

        default_currency = d.pop("default_currency")

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        site_count = d.pop("site_count")

        def _parse_plan_code(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        plan_code = _parse_plan_code(d.pop("plan_code"))

        def _parse_plan_name(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        plan_name = _parse_plan_name(d.pop("plan_name"))

        owed = []
        _owed = d.pop("owed")
        for owed_item_data in _owed:
            owed_item = ResellerClientOwedItem.from_dict(owed_item_data)

            owed.append(owed_item)

        reseller_client = cls(
            id=id,
            name=name,
            status=status,
            default_currency=default_currency,
            created_at=created_at,
            site_count=site_count,
            plan_code=plan_code,
            plan_name=plan_name,
            owed=owed,
        )

        reseller_client.additional_properties = d
        return reseller_client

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
