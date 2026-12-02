from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define

T = TypeVar("T", bound="ComputeServerSnapshot")


@_attrs_define
class ComputeServerSnapshot:
    """One on-demand image of a machine's disk.

    ⛔ Distinct from `ComputeServerBackups`, which is the provider's automatic schedule. A snapshot is the customer's own
    act — taken before an upgrade, kept until deleted, and **billed for storage while it exists**. Conflating the two is
    how a customer ends up paying for something they believe is included.

        Attributes:
            id (str): The provider's identifier for the image.
            description (str): What the customer called it, or `""`.
            created_at (str): When it was taken, ISO-8601 as the provider states it, or `""`.
            size_gb (float | None): Billable size. `null` while the provider is still measuring it — which it is for the
                first seconds after creation. ⛔ "Not measured yet" and "takes no space" are different claims and the second is
                about the customer's bill.
            ready (bool): `false` while the provider is still writing it. ⛔ A restore offered on an unfinished snapshot
                restores an incomplete disk, and the provider will start it.
            price_minor (int | None): What **we** charge per month to keep this snapshot, in integer minor units of
                `price_currency`.

                ⛔ `null` exactly while `size_gb` is `null`: the provider has not finished measuring the image, so there is
                nothing to price and any figure would be invented. Render "still measuring", never `0.00` — the second is a
                claim about the customer's bill.
            price_currency (str): ISO-4217 code for `price_minor`, or `""` exactly when that is `null`.
    """

    id: str
    description: str
    created_at: str
    size_gb: float | None
    ready: bool
    price_minor: int | None
    price_currency: str

    def to_dict(self) -> dict[str, Any]:
        id = self.id

        description = self.description

        created_at = self.created_at

        size_gb: float | None
        size_gb = self.size_gb

        ready = self.ready

        price_minor: int | None
        price_minor = self.price_minor

        price_currency = self.price_currency

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "id": id,
                "description": description,
                "created_at": created_at,
                "size_gb": size_gb,
                "ready": ready,
                "price_minor": price_minor,
                "price_currency": price_currency,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = d.pop("id")

        description = d.pop("description")

        created_at = d.pop("created_at")

        def _parse_size_gb(data: object) -> float | None:
            if data is None:
                return data
            return cast(float | None, data)

        size_gb = _parse_size_gb(d.pop("size_gb"))

        ready = d.pop("ready")

        def _parse_price_minor(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        price_minor = _parse_price_minor(d.pop("price_minor"))

        price_currency = d.pop("price_currency")

        compute_server_snapshot = cls(
            id=id,
            description=description,
            created_at=created_at,
            size_gb=size_gb,
            ready=ready,
            price_minor=price_minor,
            price_currency=price_currency,
        )

        return compute_server_snapshot
