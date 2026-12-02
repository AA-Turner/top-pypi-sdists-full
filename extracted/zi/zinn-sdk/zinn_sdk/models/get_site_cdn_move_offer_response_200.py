from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define

if TYPE_CHECKING:
    from ..models.cdn_move_offer import CdnMoveOffer


T = TypeVar("T", bound="GetSiteCdnMoveOfferResponse200")


@_attrs_define
class GetSiteCdnMoveOfferResponse200:
    """
    Attributes:
        data (CdnMoveOffer | None):
    """

    data: CdnMoveOffer | None

    def to_dict(self) -> dict[str, Any]:
        from ..models.cdn_move_offer import CdnMoveOffer  # noqa: PLC0415

        data: dict[str, Any] | None
        if isinstance(self.data, CdnMoveOffer):
            data = self.data.to_dict()
        else:
            data = self.data

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "data": data,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.cdn_move_offer import CdnMoveOffer  # noqa: PLC0415

        d = dict(src_dict)

        def _parse_data(data: object) -> CdnMoveOffer | None:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                data_type_0 = CdnMoveOffer.from_dict(data)

                return data_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(CdnMoveOffer | None, data)

        data = _parse_data(d.pop("data"))

        get_site_cdn_move_offer_response_200 = cls(
            data=data,
        )

        return get_site_cdn_move_offer_response_200
