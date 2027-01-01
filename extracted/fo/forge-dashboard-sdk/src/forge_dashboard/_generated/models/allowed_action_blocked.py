from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, BinaryIO, TextIO, TYPE_CHECKING, Generator

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

from ..types import UNSET, Unset
from typing import cast
import datetime






T = TypeVar("T", bound="AllowedActionBlocked")



@_attrs_define
class AllowedActionBlocked:
    """ Present when the action is offered but can't be taken yet. Merge
    is blocked rather than hidden while waiting or fixing something can
    unlock it. An empty pull request, which nothing can unlock, has no
    `merge` entry at all: see `status`.
    A request that is already waiting is never listed blocked. While
    Renovate's rebase checkbox in the pull request description is
    ticked, whether from this app or on the forge, `bot_rebase`
    is absent and `cancel_bot_rebase` is listed instead. A
    Renovate rebase asked for through this app with no checkbox
    behind it, and a Dependabot rebase or recreate that is pending,
    list neither request nor cancel: Dependabot has no command to
    withdraw one. The request is offered again once the bot has
    acted or the request has expired.

        Attributes:
            code (str): The same codes as `ActionError.code`. The server may learn
                more, so a client should show `message` for a code it doesn't
                know. Declared with `x-extensible-enum`.

                Two codes say the forge itself would refuse the action, whatever
                the pull request's state. `dependabot_unavailable` is on
                a Dependabot pull request's `bot_rebase` and `bot_recreate` when the forge's
                credential can't send Dependabot commands (a GitHub App with no
                usable linked account), and `rerun_unsupported` is on
                `rerun_checks` when the forge has no rerun route (a Forgejo
                older than version 17). `message` is the reason to show. A row
                names its forge kind, not its host, so either is set only when
                every configured host of the kind refuses. A host whose answer
                isn't known yet (its version unread) sets neither: the action
                stays open and the forge's own refusal answers a click. An action
                already blocked for its own reason keeps that reason.

                `rate_limited` is on an action that spends a budget which is
                used up (see `ForgeHealth.actionLock`).
            message (str): Plain words, safe to show a person.
            next_ (str | Unset): What unlocks it, when something does.
            reason (str | Unset): Set on Merge's block only. A stable name for why, finer than
                `code`, which `blocked_by_protection` shares between several
                reasons. A client picks its help link from this, never from
                `message`. The server may learn more, so a client ignores a
                value it doesn't know. Declared with `x-extensible-enum`.
            since (datetime.datetime | Unset): Only with `forge_unreachable`: when the rows on show were
                read. While the forge can't be asked every action is listed
                blocked with this code, whatever reason the earlier answer
                gave, and `message` is the same sentence a row's pills use.
     """

    code: str
    message: str
    next_: str | Unset = UNSET
    reason: str | Unset = UNSET
    since: datetime.datetime | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)





    def to_dict(self) -> dict[str, Any]:
        code = self.code

        message = self.message

        next_ = self.next_

        reason = self.reason

        since: str | Unset = UNSET
        if not isinstance(self.since, Unset):
            since = self.since.isoformat()


        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({
            "code": code,
            "message": message,
        })
        if next_ is not UNSET:
            field_dict["next"] = next_
        if reason is not UNSET:
            field_dict["reason"] = reason
        if since is not UNSET:
            field_dict["since"] = since

        return field_dict



    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        code = d.pop("code")

        message = d.pop("message")

        next_ = d.pop("next", UNSET)

        reason = d.pop("reason", UNSET)

        _since = d.pop("since", UNSET)
        since: datetime.datetime | Unset
        if isinstance(_since,  Unset):
            since = UNSET
        else:
            since = datetime.datetime.fromisoformat(_since)




        allowed_action_blocked = cls(
            code=code,
            message=message,
            next_=next_,
            reason=reason,
            since=since,
        )


        allowed_action_blocked.additional_properties = d
        return allowed_action_blocked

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
