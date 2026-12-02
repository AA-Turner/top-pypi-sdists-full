from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.admin_trial_guard_org_envelope_data_history_fingerprint_kinds_item import (
    AdminTrialGuardOrgEnvelopeDataHistoryFingerprintKindsItem,
)
from ..types import UNSET, Unset

T = TypeVar("T", bound="AdminTrialGuardOrgEnvelopeDataHistory")


@_attrs_define
class AdminTrialGuardOrgEnvelopeDataHistory:
    """
    Attributes:
        had_trial_at (datetime.datetime | None | Unset):
        paid_at (datetime.datetime | None | Unset):
        internal (bool | Unset):
        swept_at (datetime.datetime | None | Unset):
        fingerprint_kinds (list[AdminTrialGuardOrgEnvelopeDataHistoryFingerprintKindsItem] | Unset):
    """

    had_trial_at: datetime.datetime | None | Unset = UNSET
    paid_at: datetime.datetime | None | Unset = UNSET
    internal: bool | Unset = UNSET
    swept_at: datetime.datetime | None | Unset = UNSET
    fingerprint_kinds: list[AdminTrialGuardOrgEnvelopeDataHistoryFingerprintKindsItem] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        had_trial_at: None | str | Unset
        if isinstance(self.had_trial_at, Unset):
            had_trial_at = UNSET
        elif isinstance(self.had_trial_at, datetime.datetime):
            had_trial_at = self.had_trial_at.isoformat()
        else:
            had_trial_at = self.had_trial_at

        paid_at: None | str | Unset
        if isinstance(self.paid_at, Unset):
            paid_at = UNSET
        elif isinstance(self.paid_at, datetime.datetime):
            paid_at = self.paid_at.isoformat()
        else:
            paid_at = self.paid_at

        internal = self.internal

        swept_at: None | str | Unset
        if isinstance(self.swept_at, Unset):
            swept_at = UNSET
        elif isinstance(self.swept_at, datetime.datetime):
            swept_at = self.swept_at.isoformat()
        else:
            swept_at = self.swept_at

        fingerprint_kinds: list[str] | Unset = UNSET
        if not isinstance(self.fingerprint_kinds, Unset):
            fingerprint_kinds = []
            for fingerprint_kinds_item_data in self.fingerprint_kinds:
                fingerprint_kinds_item = fingerprint_kinds_item_data.value
                fingerprint_kinds.append(fingerprint_kinds_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if had_trial_at is not UNSET:
            field_dict["had_trial_at"] = had_trial_at
        if paid_at is not UNSET:
            field_dict["paid_at"] = paid_at
        if internal is not UNSET:
            field_dict["internal"] = internal
        if swept_at is not UNSET:
            field_dict["swept_at"] = swept_at
        if fingerprint_kinds is not UNSET:
            field_dict["fingerprint_kinds"] = fingerprint_kinds

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)

        def _parse_had_trial_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                had_trial_at_type_0 = datetime.datetime.fromisoformat(data)

                return had_trial_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        had_trial_at = _parse_had_trial_at(d.pop("had_trial_at", UNSET))

        def _parse_paid_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                paid_at_type_0 = datetime.datetime.fromisoformat(data)

                return paid_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        paid_at = _parse_paid_at(d.pop("paid_at", UNSET))

        internal = d.pop("internal", UNSET)

        def _parse_swept_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                swept_at_type_0 = datetime.datetime.fromisoformat(data)

                return swept_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        swept_at = _parse_swept_at(d.pop("swept_at", UNSET))

        _fingerprint_kinds = d.pop("fingerprint_kinds", UNSET)
        fingerprint_kinds: list[AdminTrialGuardOrgEnvelopeDataHistoryFingerprintKindsItem] | Unset = UNSET
        if _fingerprint_kinds is not UNSET:
            fingerprint_kinds = []
            for fingerprint_kinds_item_data in _fingerprint_kinds:
                fingerprint_kinds_item = AdminTrialGuardOrgEnvelopeDataHistoryFingerprintKindsItem(
                    fingerprint_kinds_item_data
                )

                fingerprint_kinds.append(fingerprint_kinds_item)

        admin_trial_guard_org_envelope_data_history = cls(
            had_trial_at=had_trial_at,
            paid_at=paid_at,
            internal=internal,
            swept_at=swept_at,
            fingerprint_kinds=fingerprint_kinds,
        )

        admin_trial_guard_org_envelope_data_history.additional_properties = d
        return admin_trial_guard_org_envelope_data_history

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
