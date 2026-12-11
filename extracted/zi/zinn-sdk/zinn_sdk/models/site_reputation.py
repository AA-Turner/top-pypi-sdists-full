from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.site_reputation_state import SiteReputationState

if TYPE_CHECKING:
    from ..models.site_reputation_listed_on_item import SiteReputationListedOnItem


T = TypeVar("T", bound="SiteReputation")


@_attrs_define
class SiteReputation:
    """
    Attributes:
        site_id (UUID):
        host (str):
        state (SiteReputationState):
        listed_on (list[SiteReputationListedOnItem]):
        listed_since (datetime.datetime | None):
        delist_requested_at (datetime.datetime | None):
        last_checked_at (datetime.datetime | None):
    """

    site_id: UUID
    host: str
    state: SiteReputationState
    listed_on: list[SiteReputationListedOnItem]
    listed_since: datetime.datetime | None
    delist_requested_at: datetime.datetime | None
    last_checked_at: datetime.datetime | None
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        site_id = str(self.site_id)

        host = self.host

        state = self.state.value

        listed_on = []
        for listed_on_item_data in self.listed_on:
            listed_on_item = listed_on_item_data.to_dict()
            listed_on.append(listed_on_item)

        listed_since: None | str
        if isinstance(self.listed_since, datetime.datetime):
            listed_since = self.listed_since.isoformat()
        else:
            listed_since = self.listed_since

        delist_requested_at: None | str
        if isinstance(self.delist_requested_at, datetime.datetime):
            delist_requested_at = self.delist_requested_at.isoformat()
        else:
            delist_requested_at = self.delist_requested_at

        last_checked_at: None | str
        if isinstance(self.last_checked_at, datetime.datetime):
            last_checked_at = self.last_checked_at.isoformat()
        else:
            last_checked_at = self.last_checked_at

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "site_id": site_id,
                "host": host,
                "state": state,
                "listed_on": listed_on,
                "listed_since": listed_since,
                "delist_requested_at": delist_requested_at,
                "last_checked_at": last_checked_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.site_reputation_listed_on_item import SiteReputationListedOnItem  # noqa: PLC0415

        d = dict(src_dict)
        site_id = UUID(d.pop("site_id"))

        host = d.pop("host")

        state = SiteReputationState(d.pop("state"))

        listed_on = []
        _listed_on = d.pop("listed_on")
        for listed_on_item_data in _listed_on:
            listed_on_item = SiteReputationListedOnItem.from_dict(listed_on_item_data)

            listed_on.append(listed_on_item)

        def _parse_listed_since(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                listed_since_type_0 = datetime.datetime.fromisoformat(data)

                return listed_since_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        listed_since = _parse_listed_since(d.pop("listed_since"))

        def _parse_delist_requested_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                delist_requested_at_type_0 = datetime.datetime.fromisoformat(data)

                return delist_requested_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        delist_requested_at = _parse_delist_requested_at(d.pop("delist_requested_at"))

        def _parse_last_checked_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                last_checked_at_type_0 = datetime.datetime.fromisoformat(data)

                return last_checked_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        last_checked_at = _parse_last_checked_at(d.pop("last_checked_at"))

        site_reputation = cls(
            site_id=site_id,
            host=host,
            state=state,
            listed_on=listed_on,
            listed_since=listed_since,
            delist_requested_at=delist_requested_at,
            last_checked_at=last_checked_at,
        )

        site_reputation.additional_properties = d
        return site_reputation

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
