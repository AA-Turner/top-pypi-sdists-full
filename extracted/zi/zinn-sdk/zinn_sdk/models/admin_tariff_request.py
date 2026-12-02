from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.admin_tariff_request_interval import AdminTariffRequestInterval
from ..types import UNSET, Unset

T = TypeVar("T", bound="AdminTariffRequest")


@_attrs_define
class AdminTariffRequest:
    """Assign a plan with a free period. Pass either `free_days` (fixed window) or `free_indefinite` (never bills), not
    both; neither bills immediately.

        Attributes:
            plan_code (str): The plan to assign (e.g. `pbn_25`).
            interval (AdminTariffRequestInterval | Unset):  Default: AdminTariffRequestInterval.MONTHLY.
            free_days (int | None | Unset): A fixed free window in days (then it bills). Omit for none.
            free_indefinite (bool | Unset): Comp indefinitely — never bills. Mutually exclusive with `free_days`. Default:
                False.
            reason (str | Unset):
            override_over_limit (bool | Unset): Apply the plan even though the account is already over one of its limits
                (#1674). Omit (or `false`) for the normal rules — an over-limit account is then refused with `409
                PLAN_DOWNGRADE_BLOCKED`. Setting it `true` is a staff decision that is recorded: the breaches measured at the
                time are written to the `billing.tariff.assign` audit row with the flag, so the override can be answered for
                later. It is not a retry flag and it does not widen any permission. Default: False.
            replaces_subscription_id (None | Unset | UUID): The org's live plan subscription this tariff REPLACES (ADR 0036,
                owner ruling 2026-09-28). Omitted, the tariff is ADDED beside every plan the org already holds and cancels
                nothing — an org may hold any number of plans. Named, exactly that subscription is cancelled in the same
                transaction, its sites move to the new one, and only then does the downgrade guard (`override_over_limit`)
                apply. It must be a live plan of this org on the same product line, or the request is refused `422` with
                `replaces_not_found` / `replaces_other_line`.
    """

    plan_code: str
    interval: AdminTariffRequestInterval | Unset = AdminTariffRequestInterval.MONTHLY
    free_days: int | None | Unset = UNSET
    free_indefinite: bool | Unset = False
    reason: str | Unset = UNSET
    override_over_limit: bool | Unset = False
    replaces_subscription_id: None | Unset | UUID = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        plan_code = self.plan_code

        interval: str | Unset = UNSET
        if not isinstance(self.interval, Unset):
            interval = self.interval.value

        free_days: int | None | Unset
        if isinstance(self.free_days, Unset):
            free_days = UNSET
        else:
            free_days = self.free_days

        free_indefinite = self.free_indefinite

        reason = self.reason

        override_over_limit = self.override_over_limit

        replaces_subscription_id: None | str | Unset
        if isinstance(self.replaces_subscription_id, Unset):
            replaces_subscription_id = UNSET
        elif isinstance(self.replaces_subscription_id, UUID):
            replaces_subscription_id = str(self.replaces_subscription_id)
        else:
            replaces_subscription_id = self.replaces_subscription_id

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "plan_code": plan_code,
            }
        )
        if interval is not UNSET:
            field_dict["interval"] = interval
        if free_days is not UNSET:
            field_dict["free_days"] = free_days
        if free_indefinite is not UNSET:
            field_dict["free_indefinite"] = free_indefinite
        if reason is not UNSET:
            field_dict["reason"] = reason
        if override_over_limit is not UNSET:
            field_dict["override_over_limit"] = override_over_limit
        if replaces_subscription_id is not UNSET:
            field_dict["replaces_subscription_id"] = replaces_subscription_id

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        plan_code = d.pop("plan_code")

        _interval = d.pop("interval", UNSET)
        interval: AdminTariffRequestInterval | Unset
        if isinstance(_interval, Unset):
            interval = UNSET
        else:
            interval = AdminTariffRequestInterval(_interval)

        def _parse_free_days(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        free_days = _parse_free_days(d.pop("free_days", UNSET))

        free_indefinite = d.pop("free_indefinite", UNSET)

        reason = d.pop("reason", UNSET)

        override_over_limit = d.pop("override_over_limit", UNSET)

        def _parse_replaces_subscription_id(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                replaces_subscription_id_type_0 = UUID(data)

                return replaces_subscription_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        replaces_subscription_id = _parse_replaces_subscription_id(d.pop("replaces_subscription_id", UNSET))

        admin_tariff_request = cls(
            plan_code=plan_code,
            interval=interval,
            free_days=free_days,
            free_indefinite=free_indefinite,
            reason=reason,
            override_over_limit=override_over_limit,
            replaces_subscription_id=replaces_subscription_id,
        )

        admin_tariff_request.additional_properties = d
        return admin_tariff_request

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
