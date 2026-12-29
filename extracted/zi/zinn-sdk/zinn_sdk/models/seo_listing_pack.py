from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.seo_listing_pack_state import SeoListingPackState
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.seo_listing_pack_directories_item import SeoListingPackDirectoriesItem


T = TypeVar("T", bound="SeoListingPack")


@_attrs_define
class SeoListingPack:
    """
    Attributes:
        id (UUID):
        code (str):
        name (str):
        state (SeoListingPackState):
        live (int): Listings whose page we have seen live.
        total (int): Listings this order still had to buy.
        followed_up (bool): Past the due date with listings still missing.
        paid_minor (int):
        currency (str):
        credited_minor (int):
        directories (list[SeoListingPackDirectoriesItem]):
        brand_id (None | Unset | UUID):
        due_at (datetime.datetime | None | Unset):
    """

    id: UUID
    code: str
    name: str
    state: SeoListingPackState
    live: int
    total: int
    followed_up: bool
    paid_minor: int
    currency: str
    credited_minor: int
    directories: list[SeoListingPackDirectoriesItem]
    brand_id: None | Unset | UUID = UNSET
    due_at: datetime.datetime | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        code = self.code

        name = self.name

        state = self.state.value

        live = self.live

        total = self.total

        followed_up = self.followed_up

        paid_minor = self.paid_minor

        currency = self.currency

        credited_minor = self.credited_minor

        directories = []
        for directories_item_data in self.directories:
            directories_item = directories_item_data.to_dict()
            directories.append(directories_item)

        brand_id: None | str | Unset
        if isinstance(self.brand_id, Unset):
            brand_id = UNSET
        elif isinstance(self.brand_id, UUID):
            brand_id = str(self.brand_id)
        else:
            brand_id = self.brand_id

        due_at: None | str | Unset
        if isinstance(self.due_at, Unset):
            due_at = UNSET
        elif isinstance(self.due_at, datetime.datetime):
            due_at = self.due_at.isoformat()
        else:
            due_at = self.due_at

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "code": code,
                "name": name,
                "state": state,
                "live": live,
                "total": total,
                "followed_up": followed_up,
                "paid_minor": paid_minor,
                "currency": currency,
                "credited_minor": credited_minor,
                "directories": directories,
            }
        )
        if brand_id is not UNSET:
            field_dict["brand_id"] = brand_id
        if due_at is not UNSET:
            field_dict["due_at"] = due_at

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.seo_listing_pack_directories_item import SeoListingPackDirectoriesItem  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        code = d.pop("code")

        name = d.pop("name")

        state = SeoListingPackState(d.pop("state"))

        live = d.pop("live")

        total = d.pop("total")

        followed_up = d.pop("followed_up")

        paid_minor = d.pop("paid_minor")

        currency = d.pop("currency")

        credited_minor = d.pop("credited_minor")

        directories = []
        _directories = d.pop("directories")
        for directories_item_data in _directories:
            directories_item = SeoListingPackDirectoriesItem.from_dict(directories_item_data)

            directories.append(directories_item)

        def _parse_brand_id(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                brand_id_type_0 = UUID(data)

                return brand_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        brand_id = _parse_brand_id(d.pop("brand_id", UNSET))

        def _parse_due_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                due_at_type_0 = datetime.datetime.fromisoformat(data)

                return due_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        due_at = _parse_due_at(d.pop("due_at", UNSET))

        seo_listing_pack = cls(
            id=id,
            code=code,
            name=name,
            state=state,
            live=live,
            total=total,
            followed_up=followed_up,
            paid_minor=paid_minor,
            currency=currency,
            credited_minor=credited_minor,
            directories=directories,
            brand_id=brand_id,
            due_at=due_at,
        )

        seo_listing_pack.additional_properties = d
        return seo_listing_pack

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
