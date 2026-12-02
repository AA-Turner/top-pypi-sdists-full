from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="SeoClientWalletReceipt")


@_attrs_define
class SeoClientWalletReceipt:
    """
    Attributes:
        paid_on (str):
        engagement_id (UUID):
        client (str):
        month_no (int):
        currency (str):
        amount_minor (int | None | Unset):
        network (str | Unset):
        tx_reference (str | Unset):
        marked_by (str | Unset):
        flag (str | Unset):
    """

    paid_on: str
    engagement_id: UUID
    client: str
    month_no: int
    currency: str
    amount_minor: int | None | Unset = UNSET
    network: str | Unset = UNSET
    tx_reference: str | Unset = UNSET
    marked_by: str | Unset = UNSET
    flag: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        paid_on = self.paid_on

        engagement_id = str(self.engagement_id)

        client = self.client

        month_no = self.month_no

        currency = self.currency

        amount_minor: int | None | Unset
        if isinstance(self.amount_minor, Unset):
            amount_minor = UNSET
        else:
            amount_minor = self.amount_minor

        network = self.network

        tx_reference = self.tx_reference

        marked_by = self.marked_by

        flag = self.flag

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "paid_on": paid_on,
                "engagement_id": engagement_id,
                "client": client,
                "month_no": month_no,
                "currency": currency,
            }
        )
        if amount_minor is not UNSET:
            field_dict["amount_minor"] = amount_minor
        if network is not UNSET:
            field_dict["network"] = network
        if tx_reference is not UNSET:
            field_dict["tx_reference"] = tx_reference
        if marked_by is not UNSET:
            field_dict["marked_by"] = marked_by
        if flag is not UNSET:
            field_dict["flag"] = flag

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        paid_on = d.pop("paid_on")

        engagement_id = UUID(d.pop("engagement_id"))

        client = d.pop("client")

        month_no = d.pop("month_no")

        currency = d.pop("currency")

        def _parse_amount_minor(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        amount_minor = _parse_amount_minor(d.pop("amount_minor", UNSET))

        network = d.pop("network", UNSET)

        tx_reference = d.pop("tx_reference", UNSET)

        marked_by = d.pop("marked_by", UNSET)

        flag = d.pop("flag", UNSET)

        seo_client_wallet_receipt = cls(
            paid_on=paid_on,
            engagement_id=engagement_id,
            client=client,
            month_no=month_no,
            currency=currency,
            amount_minor=amount_minor,
            network=network,
            tx_reference=tx_reference,
            marked_by=marked_by,
            flag=flag,
        )

        seo_client_wallet_receipt.additional_properties = d
        return seo_client_wallet_receipt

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
