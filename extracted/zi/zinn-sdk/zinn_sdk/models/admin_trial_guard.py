from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.admin_trial_guard_key_source import AdminTrialGuardKeySource
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.admin_trial_guard_counts import AdminTrialGuardCounts
    from ..models.admin_trial_guard_rule import AdminTrialGuardRule


T = TypeVar("T", bound="AdminTrialGuard")


@_attrs_define
class AdminTrialGuard:
    """
    Attributes:
        enabled (bool):
        proof_org_ids (list[UUID]):
        key_source (AdminTrialGuardKeySource):
        counts (AdminTrialGuardCounts):
        rules (list[AdminTrialGuardRule]):
        updated_by (str | Unset):
        updated_at (datetime.datetime | None | Unset):
    """

    enabled: bool
    proof_org_ids: list[UUID]
    key_source: AdminTrialGuardKeySource
    counts: AdminTrialGuardCounts
    rules: list[AdminTrialGuardRule]
    updated_by: str | Unset = UNSET
    updated_at: datetime.datetime | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        enabled = self.enabled

        proof_org_ids = []
        for proof_org_ids_item_data in self.proof_org_ids:
            proof_org_ids_item = str(proof_org_ids_item_data)
            proof_org_ids.append(proof_org_ids_item)

        key_source = self.key_source.value

        counts = self.counts.to_dict()

        rules = []
        for rules_item_data in self.rules:
            rules_item = rules_item_data.to_dict()
            rules.append(rules_item)

        updated_by = self.updated_by

        updated_at: None | str | Unset
        if isinstance(self.updated_at, Unset):
            updated_at = UNSET
        elif isinstance(self.updated_at, datetime.datetime):
            updated_at = self.updated_at.isoformat()
        else:
            updated_at = self.updated_at

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "enabled": enabled,
                "proof_org_ids": proof_org_ids,
                "key_source": key_source,
                "counts": counts,
                "rules": rules,
            }
        )
        if updated_by is not UNSET:
            field_dict["updated_by"] = updated_by
        if updated_at is not UNSET:
            field_dict["updated_at"] = updated_at

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.admin_trial_guard_counts import AdminTrialGuardCounts  # noqa: PLC0415
        from ..models.admin_trial_guard_rule import AdminTrialGuardRule  # noqa: PLC0415

        d = dict(src_dict)
        enabled = d.pop("enabled")

        proof_org_ids = []
        _proof_org_ids = d.pop("proof_org_ids")
        for proof_org_ids_item_data in _proof_org_ids:
            proof_org_ids_item = UUID(proof_org_ids_item_data)

            proof_org_ids.append(proof_org_ids_item)

        key_source = AdminTrialGuardKeySource(d.pop("key_source"))

        counts = AdminTrialGuardCounts.from_dict(d.pop("counts"))

        rules = []
        _rules = d.pop("rules")
        for rules_item_data in _rules:
            rules_item = AdminTrialGuardRule.from_dict(rules_item_data)

            rules.append(rules_item)

        updated_by = d.pop("updated_by", UNSET)

        def _parse_updated_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                updated_at_type_0 = datetime.datetime.fromisoformat(data)

                return updated_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        updated_at = _parse_updated_at(d.pop("updated_at", UNSET))

        admin_trial_guard = cls(
            enabled=enabled,
            proof_org_ids=proof_org_ids,
            key_source=key_source,
            counts=counts,
            rules=rules,
            updated_by=updated_by,
            updated_at=updated_at,
        )

        admin_trial_guard.additional_properties = d
        return admin_trial_guard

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
