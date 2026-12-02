from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.delegated_access_set_sites_item import DelegatedAccessSetSitesItem


T = TypeVar("T", bound="DelegatedAccessSet")


@_attrs_define
class DelegatedAccessSet:
    """
    Attributes:
        email (str):
        sites (list[DelegatedAccessSetSitesItem]): The EXACT sites the person should hold after the call.
        reason (str | Unset): Why this person is being given these sites. Required when the call writes a new grant for
            somebody with no reason on record; otherwise the reason on record is kept.
        expires_at (datetime.datetime | None | Unset): Omitted leaves every end date as it is; null means until revoked,
            for every site.
    """

    email: str
    sites: list[DelegatedAccessSetSitesItem]
    reason: str | Unset = UNSET
    expires_at: datetime.datetime | None | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        email = self.email

        sites = []
        for sites_item_data in self.sites:
            sites_item = sites_item_data.to_dict()
            sites.append(sites_item)

        reason = self.reason

        expires_at: None | str | Unset
        if isinstance(self.expires_at, Unset):
            expires_at = UNSET
        elif isinstance(self.expires_at, datetime.datetime):
            expires_at = self.expires_at.isoformat()
        else:
            expires_at = self.expires_at

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "email": email,
                "sites": sites,
            }
        )
        if reason is not UNSET:
            field_dict["reason"] = reason
        if expires_at is not UNSET:
            field_dict["expires_at"] = expires_at

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.delegated_access_set_sites_item import DelegatedAccessSetSitesItem  # noqa: PLC0415

        d = dict(src_dict)
        email = d.pop("email")

        sites = []
        _sites = d.pop("sites")
        for sites_item_data in _sites:
            sites_item = DelegatedAccessSetSitesItem.from_dict(sites_item_data)

            sites.append(sites_item)

        reason = d.pop("reason", UNSET)

        def _parse_expires_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                expires_at_type_0 = datetime.datetime.fromisoformat(data)

                return expires_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        expires_at = _parse_expires_at(d.pop("expires_at", UNSET))

        delegated_access_set = cls(
            email=email,
            sites=sites,
            reason=reason,
            expires_at=expires_at,
        )

        return delegated_access_set
