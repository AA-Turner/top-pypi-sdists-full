from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define

from ..models.premium_dns_offer_reason import PremiumDnsOfferReason

if TYPE_CHECKING:
    from ..models.extra import Extra


T = TypeVar("T", bound="PremiumDnsOffer")


@_attrs_define
class PremiumDnsOffer:
    """Whether the Premium DNS upsell may be shown for one domain. ⛔ `available: false` with a `reason` is a considered
    suppression, not an error.

        Attributes:
            available (bool): Show the offer.
            extra (Extra | None): The catalogue row for `code`, priced in the caller's currency exactly as `GET /v1/extras`
                would serve it. The Premium DNS rows are not public, so the storefront list never carries them; the card's
                purchase review prices from this row (§2.8: never a number typed in the client). `null` when the offer is not
                available, is already active, or its row is not sellable.
            reason (PremiumDnsOfferReason): Why the offer is hidden, as a CODE for the client to translate. `null` when
                `available` is true, and also when `active` is true — an existing purchase is not a suppression.
            code (None | str): The `Extra.code` to purchase, chosen by the domain's product line.
            active (bool): Already bought for this domain and not refunded. The screen says so rather than offering it again
                — and it is a THIRD state, not `available: false` with a reason: hiding the card would read as "not available to
                you", and showing the offer again would read as "you do not have it".

                The purchase itself names this domain through `ExtraPurchaseCreate.domain_id`. Premium DNS is applied at the
                registrar, per zone, so the unit is the domain and there may be no site anywhere near it.
    """

    available: bool
    extra: Extra | None
    reason: PremiumDnsOfferReason
    code: None | str
    active: bool

    def to_dict(self) -> dict[str, Any]:
        from ..models.extra import Extra  # noqa: PLC0415

        available = self.available

        extra: dict[str, Any] | None
        if isinstance(self.extra, Extra):
            extra = self.extra.to_dict()
        else:
            extra = self.extra

        reason = self.reason.value

        code: None | str
        code = self.code

        active = self.active

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "available": available,
                "extra": extra,
                "reason": reason,
                "code": code,
                "active": active,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.extra import Extra  # noqa: PLC0415

        d = dict(src_dict)
        available = d.pop("available")

        def _parse_extra(data: object) -> Extra | None:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                extra_type_1 = Extra.from_dict(data)

                return extra_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(Extra | None, data)

        extra = _parse_extra(d.pop("extra"))

        reason = PremiumDnsOfferReason(d.pop("reason"))

        def _parse_code(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        code = _parse_code(d.pop("code"))

        active = d.pop("active")

        premium_dns_offer = cls(
            available=available,
            extra=extra,
            reason=reason,
            code=code,
            active=active,
        )

        return premium_dns_offer
