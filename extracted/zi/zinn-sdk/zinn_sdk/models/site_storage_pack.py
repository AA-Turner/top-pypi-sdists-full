from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define

if TYPE_CHECKING:
    from ..models.site_storage_refusal import SiteStorageRefusal


T = TypeVar("T", bound="SiteStoragePack")


@_attrs_define
class SiteStoragePack:
    """One extra storage pack this site holds.

    Attributes:
        purchase_id (UUID):
        code (str):
        gb (int):
        inodes (int):
        renews_on (datetime.date | None):
        ends_on (datetime.date | None): The last day it counts, once its renewal was stopped.
        removable (bool):
        removal_refusal (None | SiteStorageRefusal):
    """

    purchase_id: UUID
    code: str
    gb: int
    inodes: int
    renews_on: datetime.date | None
    ends_on: datetime.date | None
    removable: bool
    removal_refusal: None | SiteStorageRefusal

    def to_dict(self) -> dict[str, Any]:
        from ..models.site_storage_refusal import SiteStorageRefusal  # noqa: PLC0415

        purchase_id = str(self.purchase_id)

        code = self.code

        gb = self.gb

        inodes = self.inodes

        renews_on: None | str
        if isinstance(self.renews_on, datetime.date):
            renews_on = self.renews_on.isoformat()
        else:
            renews_on = self.renews_on

        ends_on: None | str
        if isinstance(self.ends_on, datetime.date):
            ends_on = self.ends_on.isoformat()
        else:
            ends_on = self.ends_on

        removable = self.removable

        removal_refusal: dict[str, Any] | None
        if isinstance(self.removal_refusal, SiteStorageRefusal):
            removal_refusal = self.removal_refusal.to_dict()
        else:
            removal_refusal = self.removal_refusal

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "purchase_id": purchase_id,
                "code": code,
                "gb": gb,
                "inodes": inodes,
                "renews_on": renews_on,
                "ends_on": ends_on,
                "removable": removable,
                "removal_refusal": removal_refusal,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.site_storage_refusal import SiteStorageRefusal  # noqa: PLC0415

        d = dict(src_dict)
        purchase_id = UUID(d.pop("purchase_id"))

        code = d.pop("code")

        gb = d.pop("gb")

        inodes = d.pop("inodes")

        def _parse_renews_on(data: object) -> datetime.date | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                renews_on_type_0 = datetime.date.fromisoformat(data)

                return renews_on_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.date | None, data)

        renews_on = _parse_renews_on(d.pop("renews_on"))

        def _parse_ends_on(data: object) -> datetime.date | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                ends_on_type_0 = datetime.date.fromisoformat(data)

                return ends_on_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.date | None, data)

        ends_on = _parse_ends_on(d.pop("ends_on"))

        removable = d.pop("removable")

        def _parse_removal_refusal(data: object) -> None | SiteStorageRefusal:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                removal_refusal_type_1 = SiteStorageRefusal.from_dict(data)

                return removal_refusal_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | SiteStorageRefusal, data)

        removal_refusal = _parse_removal_refusal(d.pop("removal_refusal"))

        site_storage_pack = cls(
            purchase_id=purchase_id,
            code=code,
            gb=gb,
            inodes=inodes,
            renews_on=renews_on,
            ends_on=ends_on,
            removable=removable,
            removal_refusal=removal_refusal,
        )

        return site_storage_pack
