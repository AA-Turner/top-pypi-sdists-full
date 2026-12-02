from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.bulk_upsert_listings_body_listing_type import BulkUpsertListingsBodyListingType
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.bulk_upsert_listings_body_rows_item import BulkUpsertListingsBodyRowsItem


T = TypeVar("T", bound="BulkUpsertListingsBody")


@_attrs_define
class BulkUpsertListingsBody:
    """
    Attributes:
        rows (list[BulkUpsertListingsBodyRowsItem]):
        listing_type (BulkUpsertListingsBodyListingType | Unset):  Default:
            BulkUpsertListingsBodyListingType.GUEST_POST.
        first_line (int | Unset): The CSV line of the first row, so reported lines match the file.
    """

    rows: list[BulkUpsertListingsBodyRowsItem]
    listing_type: BulkUpsertListingsBodyListingType | Unset = BulkUpsertListingsBodyListingType.GUEST_POST
    first_line: int | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        rows = []
        for rows_item_data in self.rows:
            rows_item = rows_item_data.to_dict()
            rows.append(rows_item)

        listing_type: str | Unset = UNSET
        if not isinstance(self.listing_type, Unset):
            listing_type = self.listing_type.value

        first_line = self.first_line

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "rows": rows,
            }
        )
        if listing_type is not UNSET:
            field_dict["listing_type"] = listing_type
        if first_line is not UNSET:
            field_dict["first_line"] = first_line

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.bulk_upsert_listings_body_rows_item import BulkUpsertListingsBodyRowsItem  # noqa: PLC0415

        d = dict(src_dict)
        rows = []
        _rows = d.pop("rows")
        for rows_item_data in _rows:
            rows_item = BulkUpsertListingsBodyRowsItem.from_dict(rows_item_data)

            rows.append(rows_item)

        _listing_type = d.pop("listing_type", UNSET)
        listing_type: BulkUpsertListingsBodyListingType | Unset
        if isinstance(_listing_type, Unset):
            listing_type = UNSET
        else:
            listing_type = BulkUpsertListingsBodyListingType(_listing_type)

        first_line = d.pop("first_line", UNSET)

        bulk_upsert_listings_body = cls(
            rows=rows,
            listing_type=listing_type,
            first_line=first_line,
        )

        bulk_upsert_listings_body.additional_properties = d
        return bulk_upsert_listings_body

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
