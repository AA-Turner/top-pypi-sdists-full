from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.seo_directory_pack_state import SeoDirectoryPackState
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.seo_directory_pack_directories_item import SeoDirectoryPackDirectoriesItem


T = TypeVar("T", bound="SeoDirectoryPack")


@_attrs_define
class SeoDirectoryPack:
    """
    Attributes:
        id (UUID):
        code (str):
        size (int):
        adult (bool):
        state (SeoDirectoryPackState):
        proven (int): Listings proven so far (the final count once closed).
        paid_minor (int):
        currency (str):
        credited_minor (int): Zinn® credit returned for the unproven share at close.
        directories (list[SeoDirectoryPackDirectoriesItem]):
        brand_id (None | Unset | UUID):
        started_at (datetime.datetime | None | Unset):
        due_at (datetime.datetime | None | Unset):
        closed_at (datetime.datetime | None | Unset):
    """

    id: UUID
    code: str
    size: int
    adult: bool
    state: SeoDirectoryPackState
    proven: int
    paid_minor: int
    currency: str
    credited_minor: int
    directories: list[SeoDirectoryPackDirectoriesItem]
    brand_id: None | Unset | UUID = UNSET
    started_at: datetime.datetime | None | Unset = UNSET
    due_at: datetime.datetime | None | Unset = UNSET
    closed_at: datetime.datetime | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        code = self.code

        size = self.size

        adult = self.adult

        state = self.state.value

        proven = self.proven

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

        started_at: None | str | Unset
        if isinstance(self.started_at, Unset):
            started_at = UNSET
        elif isinstance(self.started_at, datetime.datetime):
            started_at = self.started_at.isoformat()
        else:
            started_at = self.started_at

        due_at: None | str | Unset
        if isinstance(self.due_at, Unset):
            due_at = UNSET
        elif isinstance(self.due_at, datetime.datetime):
            due_at = self.due_at.isoformat()
        else:
            due_at = self.due_at

        closed_at: None | str | Unset
        if isinstance(self.closed_at, Unset):
            closed_at = UNSET
        elif isinstance(self.closed_at, datetime.datetime):
            closed_at = self.closed_at.isoformat()
        else:
            closed_at = self.closed_at

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "code": code,
                "size": size,
                "adult": adult,
                "state": state,
                "proven": proven,
                "paid_minor": paid_minor,
                "currency": currency,
                "credited_minor": credited_minor,
                "directories": directories,
            }
        )
        if brand_id is not UNSET:
            field_dict["brand_id"] = brand_id
        if started_at is not UNSET:
            field_dict["started_at"] = started_at
        if due_at is not UNSET:
            field_dict["due_at"] = due_at
        if closed_at is not UNSET:
            field_dict["closed_at"] = closed_at

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.seo_directory_pack_directories_item import SeoDirectoryPackDirectoriesItem  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        code = d.pop("code")

        size = d.pop("size")

        adult = d.pop("adult")

        state = SeoDirectoryPackState(d.pop("state"))

        proven = d.pop("proven")

        paid_minor = d.pop("paid_minor")

        currency = d.pop("currency")

        credited_minor = d.pop("credited_minor")

        directories = []
        _directories = d.pop("directories")
        for directories_item_data in _directories:
            directories_item = SeoDirectoryPackDirectoriesItem.from_dict(directories_item_data)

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

        def _parse_started_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                started_at_type_0 = datetime.datetime.fromisoformat(data)

                return started_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        started_at = _parse_started_at(d.pop("started_at", UNSET))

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

        def _parse_closed_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                closed_at_type_0 = datetime.datetime.fromisoformat(data)

                return closed_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        closed_at = _parse_closed_at(d.pop("closed_at", UNSET))

        seo_directory_pack = cls(
            id=id,
            code=code,
            size=size,
            adult=adult,
            state=state,
            proven=proven,
            paid_minor=paid_minor,
            currency=currency,
            credited_minor=credited_minor,
            directories=directories,
            brand_id=brand_id,
            started_at=started_at,
            due_at=due_at,
            closed_at=closed_at,
        )

        seo_directory_pack.additional_properties = d
        return seo_directory_pack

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
