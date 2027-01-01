from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, BinaryIO, TextIO, TYPE_CHECKING, Generator

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

from ..types import UNSET, Unset
from typing import cast
import datetime

if TYPE_CHECKING:
  from ..models.notice import Notice





T = TypeVar("T", bound="PullRequestStatus")



@_attrs_define
class PullRequestStatus:
    """ Why a pull request is waiting on something or can't be merged, in one
    place for a client to show. Same fields as
    `AllowedAction.blocked`, plus `action`.

        Attributes:
            code (str): The same codes as `AllowedAction.blocked.code`. The server may
                learn more, so a client should show `message` for a code it
                doesn't know. Declared with `x-extensible-enum`.
            message (str): Plain words, safe to show a person.
            since (datetime.datetime | Unset): Set only with `forge_unreachable`, and says when the rows on show were read.
            next_ (str | Unset): What unlocks it or what to do about it, when there is something.
            reason (str | Unset): The same values as `AllowedAction.blocked.reason`.
            action (str | Unset): The `allowedActions[].action` that clears this status, set only
                when `code` is `behind`: `update_branch`, or the bot's own rebase
                on a Dependabot or Renovate pull request. A client draws that
                action's button inside the status line and nowhere else on the
                row. Absent when no action clears it (a conflict, a check still
                running, a draft) and when the rebase is already requested, so
                it is not offered. When set it is the entry marked
                `primary`. The reverse doesn't hold: a behind bot pull request
                that waits on checks has a primary rebase and no `action` here.
            notice (Notice | Unset): A reason as a row shows it in a box: a title of a few words and one
                short line. A sentence that would name the forge says "the forge", and
                the page puts the forge's label in its place.
     """

    code: str
    message: str
    since: datetime.datetime | Unset = UNSET
    next_: str | Unset = UNSET
    reason: str | Unset = UNSET
    action: str | Unset = UNSET
    notice: Notice | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)





    def to_dict(self) -> dict[str, Any]:
        from ..models.notice import Notice # noqa: PLC0415
        code = self.code

        message = self.message

        since: str | Unset = UNSET
        if not isinstance(self.since, Unset):
            since = self.since.isoformat()

        next_ = self.next_

        reason = self.reason

        action = self.action

        notice: dict[str, Any] | Unset = UNSET
        if not isinstance(self.notice, Unset):
            notice = self.notice.to_dict()


        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({
            "code": code,
            "message": message,
        })
        if since is not UNSET:
            field_dict["since"] = since
        if next_ is not UNSET:
            field_dict["next"] = next_
        if reason is not UNSET:
            field_dict["reason"] = reason
        if action is not UNSET:
            field_dict["action"] = action
        if notice is not UNSET:
            field_dict["notice"] = notice

        return field_dict



    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.notice import Notice # noqa: PLC0415
        d = dict(src_dict)
        code = d.pop("code")

        message = d.pop("message")

        _since = d.pop("since", UNSET)
        since: datetime.datetime | Unset
        if isinstance(_since,  Unset):
            since = UNSET
        else:
            since = datetime.datetime.fromisoformat(_since)




        next_ = d.pop("next", UNSET)

        reason = d.pop("reason", UNSET)

        action = d.pop("action", UNSET)

        _notice = d.pop("notice", UNSET)
        notice: Notice | Unset
        if isinstance(_notice,  Unset):
            notice = UNSET
        else:
            notice = Notice.from_dict(_notice)




        pull_request_status = cls(
            code=code,
            message=message,
            since=since,
            next_=next_,
            reason=reason,
            action=action,
            notice=notice,
        )


        pull_request_status.additional_properties = d
        return pull_request_status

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
