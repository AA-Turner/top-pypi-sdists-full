from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define

from ..models.offer_tone import OfferTone
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.offer_limit_detail_type_0 import OfferLimitDetailType0
    from ..models.offer_price_from_type_0 import OfferPriceFromType0


T = TypeVar("T", bound="Offer")


@_attrs_define
class Offer:
    """One upsell as the dashboard renders it. Copy is already in the reader's language, and `cta_url` is already resolved
    against their own account.

        Attributes:
            key (str): Stable identity, e.g. `cdn`. The client keys its per-viewer dismissals and its rotation position on
                this, so it must not change when the copy does. Example: cdn.
            tone (OfferTone): ⛔ A tone, never a colour. The operator picks *what kind of thing this is* and the design
                system decides how it looks in light and in dark — the only way the contrast can be right in both. An operator-
                chosen hex is picked against whichever theme they had open and is unreadable in the other, and no gate can see
                it. `warning` is reserved for a real constraint (a limit they are up against), never used to make an ordinary
                offer louder. Example: info.
            icon (str): A ZDS icon name. Empty renders the card with no icon, not a gap. Example: globe.
            title (str):  Example: Your plan does not include the CDN.
            body (str): Supporting line. May be empty — a one-line offer is legitimate.
            cta_label (str):  Example: See plans with the CDN.
            cta_url (str): Where the button goes. Either an in-app path starting with a single `/` or an absolute `https://`
                URL — validated on write **and re-checked on read**, so a row that predates the validator, or arrived from a
                fixture, still cannot reach an `href`. A limit or missing-feature offer lands on the screen where the purchase
                completes (P1-121), never on the Billing index or a bare `/checkout`. Example: /billing/plan.
            limit_detail (None | OfferLimitDetailType0 | Unset): The allowance a near-limit offer is about, with its
                numbers, so the card can say which one is nearly full ("Team member seats: 9 of 10 used"). Present only on an
                offer whose signal is `near_plan_limit`; null on every other offer. `allowance` is the entitlement code the
                dashboard labels.
            price_from (None | OfferPriceFromType0 | Unset): The live cheapest monthly price of the product line (or CDN
                Enterprise rung) a product-line offer sells, read from the catalogue at request time, in the reader's billing
                currency when the catalogue prices it there, else USD. Integer minor units (never a float). Null on every other
                offer. A line that is off sale earns no offer at all, so a card never shows a price for something not sold.
    """

    key: str
    tone: OfferTone
    icon: str
    title: str
    body: str
    cta_label: str
    cta_url: str
    limit_detail: None | OfferLimitDetailType0 | Unset = UNSET
    price_from: None | OfferPriceFromType0 | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        from ..models.offer_limit_detail_type_0 import OfferLimitDetailType0  # noqa: PLC0415
        from ..models.offer_price_from_type_0 import OfferPriceFromType0  # noqa: PLC0415

        key = self.key

        tone = self.tone.value

        icon = self.icon

        title = self.title

        body = self.body

        cta_label = self.cta_label

        cta_url = self.cta_url

        limit_detail: dict[str, Any] | None | Unset
        if isinstance(self.limit_detail, Unset):
            limit_detail = UNSET
        elif isinstance(self.limit_detail, OfferLimitDetailType0):
            limit_detail = self.limit_detail.to_dict()
        else:
            limit_detail = self.limit_detail

        price_from: dict[str, Any] | None | Unset
        if isinstance(self.price_from, Unset):
            price_from = UNSET
        elif isinstance(self.price_from, OfferPriceFromType0):
            price_from = self.price_from.to_dict()
        else:
            price_from = self.price_from

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "key": key,
                "tone": tone,
                "icon": icon,
                "title": title,
                "body": body,
                "cta_label": cta_label,
                "cta_url": cta_url,
            }
        )
        if limit_detail is not UNSET:
            field_dict["limit_detail"] = limit_detail
        if price_from is not UNSET:
            field_dict["price_from"] = price_from

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.offer_limit_detail_type_0 import OfferLimitDetailType0  # noqa: PLC0415
        from ..models.offer_price_from_type_0 import OfferPriceFromType0  # noqa: PLC0415

        d = dict(src_dict)
        key = d.pop("key")

        tone = OfferTone(d.pop("tone"))

        icon = d.pop("icon")

        title = d.pop("title")

        body = d.pop("body")

        cta_label = d.pop("cta_label")

        cta_url = d.pop("cta_url")

        def _parse_limit_detail(data: object) -> None | OfferLimitDetailType0 | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                limit_detail_type_0 = OfferLimitDetailType0.from_dict(data)

                return limit_detail_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | OfferLimitDetailType0 | Unset, data)

        limit_detail = _parse_limit_detail(d.pop("limit_detail", UNSET))

        def _parse_price_from(data: object) -> None | OfferPriceFromType0 | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                price_from_type_0 = OfferPriceFromType0.from_dict(data)

                return price_from_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | OfferPriceFromType0 | Unset, data)

        price_from = _parse_price_from(d.pop("price_from", UNSET))

        offer = cls(
            key=key,
            tone=tone,
            icon=icon,
            title=title,
            body=body,
            cta_label=cta_label,
            cta_url=cta_url,
            limit_detail=limit_detail,
            price_from=price_from,
        )

        return offer
