from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.media_storage_block_price import MediaStorageBlockPrice


T = TypeVar("T", bound="MediaStorageTerms")


@_attrs_define
class MediaStorageTerms:
    """What this site's organisation gets included for media storage, what it is using, and what more would cost. Present
    on **every** media-offload response, including `configured: false` — the state in which a customer is deciding
    whether to switch a metered feature on is the one state in which the price has to be legible, and a price you can
    only learn by incurring it is not a disclosed price.

    Media offload is **not a separate add-on**. It is an allowance in the plan plus metered overage beyond it.

        Attributes:
            unlimited (bool): `true` when the plan's media storage is uncapped. **Check this before `included_gb`.** The
                estate's UNLIMITED sentinel is `-1`, and it is deliberately never put on this wire: a client rendering the raw
                number would say "included: -1 GB" and quote an overage to somebody who was sold no cap. When this is `true`,
                `included_gb` is `null` and `over_gb` is always `0`.

                ⛔ `unlimited: true` and "this plan does not sell storage" therefore BOTH carry `included_gb: null`, and they are
                opposite facts — everything versus nothing. This flag is the only thing that separates them.
            included_gb (int | None): Gigabytes of media storage the plan includes. `null` and `0` are different answers:
                `null` means this plan does not sell storage at all (**or** that it is uncapped — see `unlimited`), `0` means it
                does and includes none. A screen renders the first as an upsell and the second as a limit; collapsing them tells
                a customer they have used up an allowance nobody ever sold them.
            used_gb (float): Decimal gigabytes currently stored, rounded to three places.
            over_gb (float): Gigabytes beyond the allowance, `0` when inside it, when there is no allowance, and always when
                `unlimited`. Never negative — a negative would be billed as a credit by anything that multiplies it by a rate.
            measured (bool): Whether `used_gb` is an observation rather than a default. `false` means nobody has measured
                this organisation yet, and an unmeasured bucket set looks exactly like an empty one — so a screen must not draw
                the second when it has the first.
            price (MediaStorageBlockPrice | None): What one block beyond the allowance costs, in the currency this customer
                is actually billed in. `null` means **not priced** — no rate is in force, or no FX leg exists for their currency
                — which is not the same as free, and must not be rendered as an amount.
    """

    unlimited: bool
    included_gb: int | None
    used_gb: float
    over_gb: float
    measured: bool
    price: MediaStorageBlockPrice | None
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.media_storage_block_price import MediaStorageBlockPrice  # noqa: PLC0415

        unlimited = self.unlimited

        included_gb: int | None
        included_gb = self.included_gb

        used_gb = self.used_gb

        over_gb = self.over_gb

        measured = self.measured

        price: dict[str, Any] | None
        if isinstance(self.price, MediaStorageBlockPrice):
            price = self.price.to_dict()
        else:
            price = self.price

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "unlimited": unlimited,
                "included_gb": included_gb,
                "used_gb": used_gb,
                "over_gb": over_gb,
                "measured": measured,
                "price": price,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.media_storage_block_price import MediaStorageBlockPrice  # noqa: PLC0415

        d = dict(src_dict)
        unlimited = d.pop("unlimited")

        def _parse_included_gb(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        included_gb = _parse_included_gb(d.pop("included_gb"))

        used_gb = d.pop("used_gb")

        over_gb = d.pop("over_gb")

        measured = d.pop("measured")

        def _parse_price(data: object) -> MediaStorageBlockPrice | None:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                price_type_1 = MediaStorageBlockPrice.from_dict(data)

                return price_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(MediaStorageBlockPrice | None, data)

        price = _parse_price(d.pop("price"))

        media_storage_terms = cls(
            unlimited=unlimited,
            included_gb=included_gb,
            used_gb=used_gb,
            over_gb=over_gb,
            measured=measured,
            price=price,
        )

        media_storage_terms.additional_properties = d
        return media_storage_terms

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
