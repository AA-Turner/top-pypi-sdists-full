from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define

if TYPE_CHECKING:
    from ..models.cdn_swap import CdnSwap


T = TypeVar("T", bound="GetSiteCdnSwapResponse200")


@_attrs_define
class GetSiteCdnSwapResponse200:
    """
    Attributes:
        data (CdnSwap | None):
    """

    data: CdnSwap | None

    def to_dict(self) -> dict[str, Any]:
        from ..models.cdn_swap import CdnSwap  # noqa: PLC0415

        data: dict[str, Any] | None
        if isinstance(self.data, CdnSwap):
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
        from ..models.cdn_swap import CdnSwap  # noqa: PLC0415

        d = dict(src_dict)

        def _parse_data(data: object) -> CdnSwap | None:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                data_type_0 = CdnSwap.from_dict(data)

                return data_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(CdnSwap | None, data)

        data = _parse_data(d.pop("data"))

        get_site_cdn_swap_response_200 = cls(
            data=data,
        )

        return get_site_cdn_swap_response_200
