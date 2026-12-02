from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.domain_alert_search_paused_reason_type_1 import DomainAlertSearchPausedReasonType1
from ..models.domain_alert_search_paused_reason_type_2_type_1 import DomainAlertSearchPausedReasonType2Type1
from ..models.domain_alert_search_paused_reason_type_3_type_1 import DomainAlertSearchPausedReasonType3Type1

if TYPE_CHECKING:
    from ..models.domain_alert_search_params import DomainAlertSearchParams


T = TypeVar("T", bound="DomainAlertSearch")


@_attrs_define
class DomainAlertSearch:
    """A saved aged-domain search (Q321).

    Attributes:
        id (UUID):
        name (str):
        params (DomainAlertSearchParams): The normalised aged-domain list filters this search matches.
        active (bool):
        paused_reason (DomainAlertSearchPausedReasonType1 | DomainAlertSearchPausedReasonType2Type1 |
            DomainAlertSearchPausedReasonType3Type1 | None): `over_plan` — paused by the daily run because a plan ended;
            resume within the allowance.
        matches_now (int): Domains on sale matching it at its last run.
        new_total (int): New domains announced since it was saved.
        last_run_at (datetime.datetime | None):
        last_sent_at (datetime.datetime | None):
        created_at (datetime.datetime):
    """

    id: UUID
    name: str
    params: DomainAlertSearchParams
    active: bool
    paused_reason: (
        DomainAlertSearchPausedReasonType1
        | DomainAlertSearchPausedReasonType2Type1
        | DomainAlertSearchPausedReasonType3Type1
        | None
    )
    matches_now: int
    new_total: int
    last_run_at: datetime.datetime | None
    last_sent_at: datetime.datetime | None
    created_at: datetime.datetime
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        name = self.name

        params = self.params.to_dict()

        active = self.active

        paused_reason: None | str
        if isinstance(self.paused_reason, DomainAlertSearchPausedReasonType1):
            paused_reason = self.paused_reason.value
        elif isinstance(self.paused_reason, DomainAlertSearchPausedReasonType2Type1):
            paused_reason = self.paused_reason.value
        elif isinstance(self.paused_reason, DomainAlertSearchPausedReasonType3Type1):
            paused_reason = self.paused_reason.value
        else:
            paused_reason = self.paused_reason

        matches_now = self.matches_now

        new_total = self.new_total

        last_run_at: None | str
        if isinstance(self.last_run_at, datetime.datetime):
            last_run_at = self.last_run_at.isoformat()
        else:
            last_run_at = self.last_run_at

        last_sent_at: None | str
        if isinstance(self.last_sent_at, datetime.datetime):
            last_sent_at = self.last_sent_at.isoformat()
        else:
            last_sent_at = self.last_sent_at

        created_at = self.created_at.isoformat()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "name": name,
                "params": params,
                "active": active,
                "paused_reason": paused_reason,
                "matches_now": matches_now,
                "new_total": new_total,
                "last_run_at": last_run_at,
                "last_sent_at": last_sent_at,
                "created_at": created_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.domain_alert_search_params import DomainAlertSearchParams  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        name = d.pop("name")

        params = DomainAlertSearchParams.from_dict(d.pop("params"))

        active = d.pop("active")

        def _parse_paused_reason(
            data: object,
        ) -> (
            DomainAlertSearchPausedReasonType1
            | DomainAlertSearchPausedReasonType2Type1
            | DomainAlertSearchPausedReasonType3Type1
            | None
        ):
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                paused_reason_type_1 = DomainAlertSearchPausedReasonType1(data)

                return paused_reason_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            try:
                if not isinstance(data, str):
                    raise TypeError()
                paused_reason_type_2_type_1 = DomainAlertSearchPausedReasonType2Type1(data)

                return paused_reason_type_2_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            try:
                if not isinstance(data, str):
                    raise TypeError()
                paused_reason_type_3_type_1 = DomainAlertSearchPausedReasonType3Type1(data)

                return paused_reason_type_3_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(
                DomainAlertSearchPausedReasonType1
                | DomainAlertSearchPausedReasonType2Type1
                | DomainAlertSearchPausedReasonType3Type1
                | None,
                data,
            )

        paused_reason = _parse_paused_reason(d.pop("paused_reason"))

        matches_now = d.pop("matches_now")

        new_total = d.pop("new_total")

        def _parse_last_run_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                last_run_at_type_0 = datetime.datetime.fromisoformat(data)

                return last_run_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        last_run_at = _parse_last_run_at(d.pop("last_run_at"))

        def _parse_last_sent_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                last_sent_at_type_0 = datetime.datetime.fromisoformat(data)

                return last_sent_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        last_sent_at = _parse_last_sent_at(d.pop("last_sent_at"))

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        domain_alert_search = cls(
            id=id,
            name=name,
            params=params,
            active=active,
            paused_reason=paused_reason,
            matches_now=matches_now,
            new_total=new_total,
            last_run_at=last_run_at,
            last_sent_at=last_sent_at,
            created_at=created_at,
        )

        domain_alert_search.additional_properties = d
        return domain_alert_search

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
