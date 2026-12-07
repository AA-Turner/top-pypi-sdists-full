from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.page_meta import PageMeta
    from ..models.registrar_free_transfer_offer import RegistrarFreeTransferOffer
    from ..models.tld_price import TldPrice


T = TypeVar("T", bound="TldPricingTable")


@_attrs_define
class TldPricingTable:
    """
    Attributes:
        data (list[TldPrice]):
        page (PageMeta):
        free_transfer (None | RegistrarFreeTransferOffer): The free transfer-in offer as it stands for the selected
            organization (names still free, the ceiling credited); `null` when no offer is live.
    """

    data: list[TldPrice]
    page: PageMeta
    free_transfer: None | RegistrarFreeTransferOffer
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.registrar_free_transfer_offer import RegistrarFreeTransferOffer  # noqa: PLC0415

        data = []
        for data_item_data in self.data:
            data_item = data_item_data.to_dict()
            data.append(data_item)

        page = self.page.to_dict()

        free_transfer: dict[str, Any] | None
        if isinstance(self.free_transfer, RegistrarFreeTransferOffer):
            free_transfer = self.free_transfer.to_dict()
        else:
            free_transfer = self.free_transfer

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "data": data,
                "page": page,
                "free_transfer": free_transfer,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.page_meta import PageMeta  # noqa: PLC0415
        from ..models.registrar_free_transfer_offer import RegistrarFreeTransferOffer  # noqa: PLC0415
        from ..models.tld_price import TldPrice  # noqa: PLC0415

        d = dict(src_dict)
        data = []
        _data = d.pop("data")
        for data_item_data in _data:
            data_item = TldPrice.from_dict(data_item_data)

            data.append(data_item)

        page = PageMeta.from_dict(d.pop("page"))

        def _parse_free_transfer(data: object) -> None | RegistrarFreeTransferOffer:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                free_transfer_type_1 = RegistrarFreeTransferOffer.from_dict(data)

                return free_transfer_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | RegistrarFreeTransferOffer, data)

        free_transfer = _parse_free_transfer(d.pop("free_transfer"))

        tld_pricing_table = cls(
            data=data,
            page=page,
            free_transfer=free_transfer,
        )

        tld_pricing_table.additional_properties = d
        return tld_pricing_table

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
