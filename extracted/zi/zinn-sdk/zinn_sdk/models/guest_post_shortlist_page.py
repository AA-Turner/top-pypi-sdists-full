from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.guest_post_site import GuestPostSite


T = TypeVar("T", bound="GuestPostShortlistPage")


@_attrs_define
class GuestPostShortlistPage:
    """
    Attributes:
        id (str):
        name (str):
        data (list[GuestPostSite]):
        total (int):
        unavailable (int):
        page (int):
        per_page (int):
        revealed (bool):
        site_count (int | Unset):
        shared (bool | Unset):
        share_token (None | str | Unset):
        created_at (datetime.datetime | Unset):
        updated_at (datetime.datetime | Unset):
    """

    id: str
    name: str
    data: list[GuestPostSite]
    total: int
    unavailable: int
    page: int
    per_page: int
    revealed: bool
    site_count: int | Unset = UNSET
    shared: bool | Unset = UNSET
    share_token: None | str | Unset = UNSET
    created_at: datetime.datetime | Unset = UNSET
    updated_at: datetime.datetime | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = self.id

        name = self.name

        data = []
        for data_item_data in self.data:
            data_item = data_item_data.to_dict()
            data.append(data_item)

        total = self.total

        unavailable = self.unavailable

        page = self.page

        per_page = self.per_page

        revealed = self.revealed

        site_count = self.site_count

        shared = self.shared

        share_token: None | str | Unset
        if isinstance(self.share_token, Unset):
            share_token = UNSET
        else:
            share_token = self.share_token

        created_at: str | Unset = UNSET
        if not isinstance(self.created_at, Unset):
            created_at = self.created_at.isoformat()

        updated_at: str | Unset = UNSET
        if not isinstance(self.updated_at, Unset):
            updated_at = self.updated_at.isoformat()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "name": name,
                "data": data,
                "total": total,
                "unavailable": unavailable,
                "page": page,
                "per_page": per_page,
                "revealed": revealed,
            }
        )
        if site_count is not UNSET:
            field_dict["site_count"] = site_count
        if shared is not UNSET:
            field_dict["shared"] = shared
        if share_token is not UNSET:
            field_dict["share_token"] = share_token
        if created_at is not UNSET:
            field_dict["created_at"] = created_at
        if updated_at is not UNSET:
            field_dict["updated_at"] = updated_at

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.guest_post_site import GuestPostSite  # noqa: PLC0415

        d = dict(src_dict)
        id = d.pop("id")

        name = d.pop("name")

        data = []
        _data = d.pop("data")
        for data_item_data in _data:
            data_item = GuestPostSite.from_dict(data_item_data)

            data.append(data_item)

        total = d.pop("total")

        unavailable = d.pop("unavailable")

        page = d.pop("page")

        per_page = d.pop("per_page")

        revealed = d.pop("revealed")

        site_count = d.pop("site_count", UNSET)

        shared = d.pop("shared", UNSET)

        def _parse_share_token(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        share_token = _parse_share_token(d.pop("share_token", UNSET))

        _created_at = d.pop("created_at", UNSET)
        created_at: datetime.datetime | Unset
        if isinstance(_created_at, Unset):
            created_at = UNSET
        else:
            created_at = datetime.datetime.fromisoformat(_created_at)

        _updated_at = d.pop("updated_at", UNSET)
        updated_at: datetime.datetime | Unset
        if isinstance(_updated_at, Unset):
            updated_at = UNSET
        else:
            updated_at = datetime.datetime.fromisoformat(_updated_at)

        guest_post_shortlist_page = cls(
            id=id,
            name=name,
            data=data,
            total=total,
            unavailable=unavailable,
            page=page,
            per_page=per_page,
            revealed=revealed,
            site_count=site_count,
            shared=shared,
            share_token=share_token,
            created_at=created_at,
            updated_at=updated_at,
        )

        guest_post_shortlist_page.additional_properties = d
        return guest_post_shortlist_page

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
