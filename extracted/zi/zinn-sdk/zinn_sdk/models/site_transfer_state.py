from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define

if TYPE_CHECKING:
    from ..models.site_transfer import SiteTransfer


T = TypeVar("T", bound="SiteTransferState")


@_attrs_define
class SiteTransferState:
    """A site's transfer state as its owner sees it: the most recent offer in any state, or `null` when the site has never
    been offered.

        Attributes:
            offer (None | SiteTransfer):
    """

    offer: None | SiteTransfer

    def to_dict(self) -> dict[str, Any]:
        from ..models.site_transfer import SiteTransfer  # noqa: PLC0415

        offer: dict[str, Any] | None
        if isinstance(self.offer, SiteTransfer):
            offer = self.offer.to_dict()
        else:
            offer = self.offer

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "offer": offer,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.site_transfer import SiteTransfer  # noqa: PLC0415

        d = dict(src_dict)

        def _parse_offer(data: object) -> None | SiteTransfer:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                offer_type_0 = SiteTransfer.from_dict(data)

                return offer_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | SiteTransfer, data)

        offer = _parse_offer(d.pop("offer"))

        site_transfer_state = cls(
            offer=offer,
        )

        return site_transfer_state
