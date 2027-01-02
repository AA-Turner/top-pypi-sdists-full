from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, BinaryIO, TextIO, TYPE_CHECKING, Generator

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

from ..types import UNSET, Unset






T = TypeVar("T", bound="NavPullRequestCount")



@_attrs_define
class NavPullRequestCount:
    """ The numbers for one group of pull requests. `running`, `queued`,
    `failed`,
    `passed`, `cancelled`, `noChecks` and `awaitingApproval` split `total`:
    each pull request is in exactly one of them, so they add up to it.
    `behindBase` and `inConflict` are not parts of `total`. They are facts
    about the same pull requests, so a client can mark the group that holds
    one. A draft, a hidden pull request and an empty one (behind only) are
    counted nowhere. All ten are always present; `failedRunning` and `queuedStarted` are left
    out when zero.

        Attributes:
            total (int): How many pull requests are in the group.
            running (int): How many of them have CI that is still pending, leaving out the
                ones counted in `queued`.
            queued (int): How many of them have pending CI that only waits for a runner
                (`queuedOnly`).
            failed (int): How many of them have failing CI. A pull request whose only
                failure is workflow runs held until someone approves them
                (`awaitingWorkflowApproval`) is counted in `total` and not here,
                as nothing failed; one with a job that really failed beside a
                held run still counts.
            passed (int): How many of them have CI that succeeded.
            cancelled (int): How many of them have CI whose only non-passing runs were
                cancelled. Not counted as `failed`: nothing broke.
            no_checks (int): How many of them have no checks (CI `none`). Not counted as
                running: nothing is pending, so there is nothing to wait for
                that the pull request itself can show.
            awaiting_approval (int): How many of them failed only because workflow runs wait for
                someone to approve them (`awaitingWorkflowApproval`). Nothing
                failed, so they are not in `failed`.
            behind_base (int): How many of them are behind their base branch with something left
                to merge (`outOfDate`), are not in conflict with it and have CI
                that is not failing. Any kind of pull request counts, on every
                page. A conflicting one is in `inConflict` only. Not a part of
                `total`: it is the sum of the pull requests' `navBehind`.
            in_conflict (int): How many of them are in conflict with their base branch, whatever
                their CI. Not a part of `total`: it is the sum of the pull requests'
                `navConflict`.
            queued_started (int | Unset): How many of the `queued` ones have a check already passed.
                Not a part of `total`. Left out when there are none.
            failed_running (int | Unset): How many of the `failed` ones still have a check running or waiting.
                Not a part of `total`. Left out when there are none.
     """

    total: int
    running: int
    queued: int
    failed: int
    passed: int
    cancelled: int
    no_checks: int
    awaiting_approval: int
    behind_base: int
    in_conflict: int
    queued_started: int | Unset = UNSET
    failed_running: int | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)





    def to_dict(self) -> dict[str, Any]:
        total = self.total

        running = self.running

        queued = self.queued

        failed = self.failed

        passed = self.passed

        cancelled = self.cancelled

        no_checks = self.no_checks

        awaiting_approval = self.awaiting_approval

        behind_base = self.behind_base

        in_conflict = self.in_conflict

        queued_started = self.queued_started

        failed_running = self.failed_running


        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({
            "total": total,
            "running": running,
            "queued": queued,
            "failed": failed,
            "passed": passed,
            "cancelled": cancelled,
            "noChecks": no_checks,
            "awaitingApproval": awaiting_approval,
            "behindBase": behind_base,
            "inConflict": in_conflict,
        })
        if queued_started is not UNSET:
            field_dict["queuedStarted"] = queued_started
        if failed_running is not UNSET:
            field_dict["failedRunning"] = failed_running

        return field_dict



    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        total = d.pop("total")

        running = d.pop("running")

        queued = d.pop("queued")

        failed = d.pop("failed")

        passed = d.pop("passed")

        cancelled = d.pop("cancelled")

        no_checks = d.pop("noChecks")

        awaiting_approval = d.pop("awaitingApproval")

        behind_base = d.pop("behindBase")

        in_conflict = d.pop("inConflict")

        queued_started = d.pop("queuedStarted", UNSET)

        failed_running = d.pop("failedRunning", UNSET)

        nav_pull_request_count = cls(
            total=total,
            running=running,
            queued=queued,
            failed=failed,
            passed=passed,
            cancelled=cancelled,
            no_checks=no_checks,
            awaiting_approval=awaiting_approval,
            behind_base=behind_base,
            in_conflict=in_conflict,
            queued_started=queued_started,
            failed_running=failed_running,
        )


        nav_pull_request_count.additional_properties = d
        return nav_pull_request_count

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
