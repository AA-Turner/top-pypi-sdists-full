from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="AdminPluginGuardBoxesItem")


@_attrs_define
class AdminPluginGuardBoxesItem:
    """
    Attributes:
        worker (str):
        last_fast_ok_at (datetime.datetime | None | Unset):
        last_full_ok_at (datetime.datetime | None | Unset):
        last_run_at (datetime.datetime | None | Unset):
        last_run_ok (bool | None | Unset):
        last_error (str | Unset):
        accounts (int | Unset):
        roots (int | Unset):
    """

    worker: str
    last_fast_ok_at: datetime.datetime | None | Unset = UNSET
    last_full_ok_at: datetime.datetime | None | Unset = UNSET
    last_run_at: datetime.datetime | None | Unset = UNSET
    last_run_ok: bool | None | Unset = UNSET
    last_error: str | Unset = UNSET
    accounts: int | Unset = UNSET
    roots: int | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        worker = self.worker

        last_fast_ok_at: None | str | Unset
        if isinstance(self.last_fast_ok_at, Unset):
            last_fast_ok_at = UNSET
        elif isinstance(self.last_fast_ok_at, datetime.datetime):
            last_fast_ok_at = self.last_fast_ok_at.isoformat()
        else:
            last_fast_ok_at = self.last_fast_ok_at

        last_full_ok_at: None | str | Unset
        if isinstance(self.last_full_ok_at, Unset):
            last_full_ok_at = UNSET
        elif isinstance(self.last_full_ok_at, datetime.datetime):
            last_full_ok_at = self.last_full_ok_at.isoformat()
        else:
            last_full_ok_at = self.last_full_ok_at

        last_run_at: None | str | Unset
        if isinstance(self.last_run_at, Unset):
            last_run_at = UNSET
        elif isinstance(self.last_run_at, datetime.datetime):
            last_run_at = self.last_run_at.isoformat()
        else:
            last_run_at = self.last_run_at

        last_run_ok: bool | None | Unset
        if isinstance(self.last_run_ok, Unset):
            last_run_ok = UNSET
        else:
            last_run_ok = self.last_run_ok

        last_error = self.last_error

        accounts = self.accounts

        roots = self.roots

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "worker": worker,
            }
        )
        if last_fast_ok_at is not UNSET:
            field_dict["last_fast_ok_at"] = last_fast_ok_at
        if last_full_ok_at is not UNSET:
            field_dict["last_full_ok_at"] = last_full_ok_at
        if last_run_at is not UNSET:
            field_dict["last_run_at"] = last_run_at
        if last_run_ok is not UNSET:
            field_dict["last_run_ok"] = last_run_ok
        if last_error is not UNSET:
            field_dict["last_error"] = last_error
        if accounts is not UNSET:
            field_dict["accounts"] = accounts
        if roots is not UNSET:
            field_dict["roots"] = roots

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        worker = d.pop("worker")

        def _parse_last_fast_ok_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                last_fast_ok_at_type_0 = datetime.datetime.fromisoformat(data)

                return last_fast_ok_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        last_fast_ok_at = _parse_last_fast_ok_at(d.pop("last_fast_ok_at", UNSET))

        def _parse_last_full_ok_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                last_full_ok_at_type_0 = datetime.datetime.fromisoformat(data)

                return last_full_ok_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        last_full_ok_at = _parse_last_full_ok_at(d.pop("last_full_ok_at", UNSET))

        def _parse_last_run_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                last_run_at_type_0 = datetime.datetime.fromisoformat(data)

                return last_run_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        last_run_at = _parse_last_run_at(d.pop("last_run_at", UNSET))

        def _parse_last_run_ok(data: object) -> bool | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(bool | None | Unset, data)

        last_run_ok = _parse_last_run_ok(d.pop("last_run_ok", UNSET))

        last_error = d.pop("last_error", UNSET)

        accounts = d.pop("accounts", UNSET)

        roots = d.pop("roots", UNSET)

        admin_plugin_guard_boxes_item = cls(
            worker=worker,
            last_fast_ok_at=last_fast_ok_at,
            last_full_ok_at=last_full_ok_at,
            last_run_at=last_run_at,
            last_run_ok=last_run_ok,
            last_error=last_error,
            accounts=accounts,
            roots=roots,
        )

        admin_plugin_guard_boxes_item.additional_properties = d
        return admin_plugin_guard_boxes_item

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
