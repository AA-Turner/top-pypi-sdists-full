from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.site_domain_pointing_move_records_item import SiteDomainPointingMoveRecordsItem


T = TypeVar("T", bound="SiteDomainPointingMove")


@_attrs_define
class SiteDomainPointingMove:
    """Present when a partner moved (or is moving) the site in: who holds the zone, the records pointing at us, proxied or
    not, the SSL mode and the certificate state.

        Attributes:
            id (UUID | Unset):
            status (str | Unset):
            step (str | Unset):
            dns_case (str | Unset):
            dns_holder (str | Unset):
            proxied (bool | None | Unset):
            ssl_mode (None | str | Unset):
            ssl_mode_after_live (None | str | Unset):
            records (list[SiteDomainPointingMoveRecordsItem] | Unset):
            tls_state (str | Unset):
            live_at (datetime.datetime | None | Unset):
    """

    id: UUID | Unset = UNSET
    status: str | Unset = UNSET
    step: str | Unset = UNSET
    dns_case: str | Unset = UNSET
    dns_holder: str | Unset = UNSET
    proxied: bool | None | Unset = UNSET
    ssl_mode: None | str | Unset = UNSET
    ssl_mode_after_live: None | str | Unset = UNSET
    records: list[SiteDomainPointingMoveRecordsItem] | Unset = UNSET
    tls_state: str | Unset = UNSET
    live_at: datetime.datetime | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id: str | Unset = UNSET
        if not isinstance(self.id, Unset):
            id = str(self.id)

        status = self.status

        step = self.step

        dns_case = self.dns_case

        dns_holder = self.dns_holder

        proxied: bool | None | Unset
        if isinstance(self.proxied, Unset):
            proxied = UNSET
        else:
            proxied = self.proxied

        ssl_mode: None | str | Unset
        if isinstance(self.ssl_mode, Unset):
            ssl_mode = UNSET
        else:
            ssl_mode = self.ssl_mode

        ssl_mode_after_live: None | str | Unset
        if isinstance(self.ssl_mode_after_live, Unset):
            ssl_mode_after_live = UNSET
        else:
            ssl_mode_after_live = self.ssl_mode_after_live

        records: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.records, Unset):
            records = []
            for records_item_data in self.records:
                records_item = records_item_data.to_dict()
                records.append(records_item)

        tls_state = self.tls_state

        live_at: None | str | Unset
        if isinstance(self.live_at, Unset):
            live_at = UNSET
        elif isinstance(self.live_at, datetime.datetime):
            live_at = self.live_at.isoformat()
        else:
            live_at = self.live_at

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if id is not UNSET:
            field_dict["id"] = id
        if status is not UNSET:
            field_dict["status"] = status
        if step is not UNSET:
            field_dict["step"] = step
        if dns_case is not UNSET:
            field_dict["dns_case"] = dns_case
        if dns_holder is not UNSET:
            field_dict["dns_holder"] = dns_holder
        if proxied is not UNSET:
            field_dict["proxied"] = proxied
        if ssl_mode is not UNSET:
            field_dict["ssl_mode"] = ssl_mode
        if ssl_mode_after_live is not UNSET:
            field_dict["ssl_mode_after_live"] = ssl_mode_after_live
        if records is not UNSET:
            field_dict["records"] = records
        if tls_state is not UNSET:
            field_dict["tls_state"] = tls_state
        if live_at is not UNSET:
            field_dict["live_at"] = live_at

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.site_domain_pointing_move_records_item import SiteDomainPointingMoveRecordsItem  # noqa: PLC0415

        d = dict(src_dict)
        _id = d.pop("id", UNSET)
        id: UUID | Unset
        if isinstance(_id, Unset):
            id = UNSET
        else:
            id = UUID(_id)

        status = d.pop("status", UNSET)

        step = d.pop("step", UNSET)

        dns_case = d.pop("dns_case", UNSET)

        dns_holder = d.pop("dns_holder", UNSET)

        def _parse_proxied(data: object) -> bool | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(bool | None | Unset, data)

        proxied = _parse_proxied(d.pop("proxied", UNSET))

        def _parse_ssl_mode(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        ssl_mode = _parse_ssl_mode(d.pop("ssl_mode", UNSET))

        def _parse_ssl_mode_after_live(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        ssl_mode_after_live = _parse_ssl_mode_after_live(d.pop("ssl_mode_after_live", UNSET))

        _records = d.pop("records", UNSET)
        records: list[SiteDomainPointingMoveRecordsItem] | Unset = UNSET
        if _records is not UNSET:
            records = []
            for records_item_data in _records:
                records_item = SiteDomainPointingMoveRecordsItem.from_dict(records_item_data)

                records.append(records_item)

        tls_state = d.pop("tls_state", UNSET)

        def _parse_live_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                live_at_type_0 = datetime.datetime.fromisoformat(data)

                return live_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        live_at = _parse_live_at(d.pop("live_at", UNSET))

        site_domain_pointing_move = cls(
            id=id,
            status=status,
            step=step,
            dns_case=dns_case,
            dns_holder=dns_holder,
            proxied=proxied,
            ssl_mode=ssl_mode,
            ssl_mode_after_live=ssl_mode_after_live,
            records=records,
            tls_state=tls_state,
            live_at=live_at,
        )

        site_domain_pointing_move.additional_properties = d
        return site_domain_pointing_move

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
