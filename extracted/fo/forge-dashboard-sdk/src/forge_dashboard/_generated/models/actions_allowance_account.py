from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, BinaryIO, TextIO, TYPE_CHECKING, Generator

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

from ..models.actions_allowance_account_plan_reason import ActionsAllowanceAccountPlanReason
from ..models.actions_allowance_account_status import ActionsAllowanceAccountStatus
from ..types import UNSET, Unset






T = TypeVar("T", bound="ActionsAllowanceAccount")



@_attrs_define
class ActionsAllowanceAccount:
    """ 
        Attributes:
            account (str):
            status (ActionsAllowanceAccountStatus): `ok` has every figure. `plan_unknown` has what was used and no
                allowance, for the reason in `planReason`. `not_allowed`: the
                App or the installation lacks the permission, or GitHub refused.
                `older_billing`: GitHub has no usage report for the account, as
                for one not on the enhanced billing platform. `no_answer`: GitHub
                could not be asked. `personal_account`: a person's account that
                isn't the linked GitHub account, or whose link needs signing in
                again.
            plan_reason (ActionsAllowanceAccountPlanReason | Unset): Why the plan is unknown, only with `plan_unknown`.
            approval_needed (bool | Unset): Only with `not_allowed`, and only for the linked account: the App
                asks for the account permission Plan and GitHub refused the read
                all the same. The person has to authorize the App again, by linking
                the account again. GitHub sends no email about it.
            plan (str | Unset): GitHub's name of the plan, only with `ok`.
            included_usd (float | Unset):
            used_usd (float | Unset):
            remaining_usd (float | Unset):
            used_minutes (float | Unset): The month's compute minutes on the same repositories, paid ones included.
     """

    account: str
    status: ActionsAllowanceAccountStatus
    plan_reason: ActionsAllowanceAccountPlanReason | Unset = UNSET
    approval_needed: bool | Unset = UNSET
    plan: str | Unset = UNSET
    included_usd: float | Unset = UNSET
    used_usd: float | Unset = UNSET
    remaining_usd: float | Unset = UNSET
    used_minutes: float | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)





    def to_dict(self) -> dict[str, Any]:
        account = self.account

        status = self.status.value

        plan_reason: str | Unset = UNSET
        if not isinstance(self.plan_reason, Unset):
            plan_reason = self.plan_reason.value


        approval_needed = self.approval_needed

        plan = self.plan

        included_usd = self.included_usd

        used_usd = self.used_usd

        remaining_usd = self.remaining_usd

        used_minutes = self.used_minutes


        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({
            "account": account,
            "status": status,
        })
        if plan_reason is not UNSET:
            field_dict["planReason"] = plan_reason
        if approval_needed is not UNSET:
            field_dict["approvalNeeded"] = approval_needed
        if plan is not UNSET:
            field_dict["plan"] = plan
        if included_usd is not UNSET:
            field_dict["includedUsd"] = included_usd
        if used_usd is not UNSET:
            field_dict["usedUsd"] = used_usd
        if remaining_usd is not UNSET:
            field_dict["remainingUsd"] = remaining_usd
        if used_minutes is not UNSET:
            field_dict["usedMinutes"] = used_minutes

        return field_dict



    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        account = d.pop("account")

        status = ActionsAllowanceAccountStatus(d.pop("status"))




        _plan_reason = d.pop("planReason", UNSET)
        plan_reason: ActionsAllowanceAccountPlanReason | Unset
        if isinstance(_plan_reason,  Unset):
            plan_reason = UNSET
        else:
            plan_reason = ActionsAllowanceAccountPlanReason(_plan_reason)




        approval_needed = d.pop("approvalNeeded", UNSET)

        plan = d.pop("plan", UNSET)

        included_usd = d.pop("includedUsd", UNSET)

        used_usd = d.pop("usedUsd", UNSET)

        remaining_usd = d.pop("remainingUsd", UNSET)

        used_minutes = d.pop("usedMinutes", UNSET)

        actions_allowance_account = cls(
            account=account,
            status=status,
            plan_reason=plan_reason,
            approval_needed=approval_needed,
            plan=plan,
            included_usd=included_usd,
            used_usd=used_usd,
            remaining_usd=remaining_usd,
            used_minutes=used_minutes,
        )


        actions_allowance_account.additional_properties = d
        return actions_allowance_account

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
