from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.site_standby_copy_not_included_reason import SiteStandbyCopyNotIncludedReason
from ..models.site_standby_copy_state import SiteStandbyCopyState

T = TypeVar("T", bound="SiteStandbyCopySwitchBack")


@_attrs_define
class SiteStandbyCopySwitchBack:
    """
    Attributes:
        site_id (UUID):
        included (bool): Whether the site keeps a standby copy.
        not_included_reason (SiteStandbyCopyNotIncludedReason):
        state (SiteStandbyCopyState): none until the first copy is taken.
        pages (int): Pages in the last copy.
        last_captured_at (datetime.datetime | None):
        serving (bool): True while visitors see the copy.
        serving_since (datetime.datetime | None):
        origin_ok_since (datetime.datetime | None):
        switch_back_queued (bool):
    """

    site_id: UUID
    included: bool
    not_included_reason: SiteStandbyCopyNotIncludedReason
    state: SiteStandbyCopyState
    pages: int
    last_captured_at: datetime.datetime | None
    serving: bool
    serving_since: datetime.datetime | None
    origin_ok_since: datetime.datetime | None
    switch_back_queued: bool
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        site_id = str(self.site_id)

        included = self.included

        not_included_reason = self.not_included_reason.value

        state = self.state.value

        pages = self.pages

        last_captured_at: None | str
        if isinstance(self.last_captured_at, datetime.datetime):
            last_captured_at = self.last_captured_at.isoformat()
        else:
            last_captured_at = self.last_captured_at

        serving = self.serving

        serving_since: None | str
        if isinstance(self.serving_since, datetime.datetime):
            serving_since = self.serving_since.isoformat()
        else:
            serving_since = self.serving_since

        origin_ok_since: None | str
        if isinstance(self.origin_ok_since, datetime.datetime):
            origin_ok_since = self.origin_ok_since.isoformat()
        else:
            origin_ok_since = self.origin_ok_since

        switch_back_queued = self.switch_back_queued

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "site_id": site_id,
                "included": included,
                "not_included_reason": not_included_reason,
                "state": state,
                "pages": pages,
                "last_captured_at": last_captured_at,
                "serving": serving,
                "serving_since": serving_since,
                "origin_ok_since": origin_ok_since,
                "switch_back_queued": switch_back_queued,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        site_id = UUID(d.pop("site_id"))

        included = d.pop("included")

        not_included_reason = SiteStandbyCopyNotIncludedReason(d.pop("not_included_reason"))

        state = SiteStandbyCopyState(d.pop("state"))

        pages = d.pop("pages")

        def _parse_last_captured_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                last_captured_at_type_0 = datetime.datetime.fromisoformat(data)

                return last_captured_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        last_captured_at = _parse_last_captured_at(d.pop("last_captured_at"))

        serving = d.pop("serving")

        def _parse_serving_since(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                serving_since_type_0 = datetime.datetime.fromisoformat(data)

                return serving_since_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        serving_since = _parse_serving_since(d.pop("serving_since"))

        def _parse_origin_ok_since(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                origin_ok_since_type_0 = datetime.datetime.fromisoformat(data)

                return origin_ok_since_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        origin_ok_since = _parse_origin_ok_since(d.pop("origin_ok_since"))

        switch_back_queued = d.pop("switch_back_queued")

        site_standby_copy_switch_back = cls(
            site_id=site_id,
            included=included,
            not_included_reason=not_included_reason,
            state=state,
            pages=pages,
            last_captured_at=last_captured_at,
            serving=serving,
            serving_since=serving_since,
            origin_ok_since=origin_ok_since,
            switch_back_queued=switch_back_queued,
        )

        site_standby_copy_switch_back.additional_properties = d
        return site_standby_copy_switch_back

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
