from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, BinaryIO, TextIO, TYPE_CHECKING, Generator

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

from ..types import UNSET, Unset
from typing import cast
import datetime






T = TypeVar("T", bound="ActionError")



@_attrs_define
class ActionError:
    """ The structured result of a refused pull request action (Merge, Close, Update branch, Enable auto-merge, Dependabot
    and Renovate rebase). `code` and `message` are what a client should act on and show.

        Attributes:
            error (str): The same string every Error carries. With `code: unknown` or
                `forge_refused` it
                is the same plain words as `message`, since the raw text
                (internal prefixes, API paths, URLs) goes to the server log.
                With any other code it is the forge's own text, for logs.
            code (str): One of the values above today, and the server may learn more.
                A client should treat a code it doesn't know like `unknown`
                and show `message`, not fail to decode. Declared with
                `x-extensible-enum` so adding a value is a minor SDK release.

                Why the action was refused, from a re-read of the pull
                request's real state. `already_merged` and `already_closed`
                mean the dashboard's row was stale: the pull request has
                nothing left to merge.

                `run_too_large` belongs to Rerun failed checks on Forgejo: a run
                has more jobs than the dashboard can list, so it can't tell which
                failed, and the run isn't one it may rerun as a whole. Asking again
                gives the same answer; rerun it on the forge.

                `forge_refused` means no other code fits and `message` is the
                forge's own sentence, so it can be shown as what the forge said.
                With `unknown` the sentence is this server's.

                `unsupported` belongs to the dependency-bot actions: the bot has
                no such action (Renovate has no recreate) or doesn't run on that
                forge (Dependabot on Forgejo). Nothing was sent to the forge.

                `not_reopenable` belongs to Reopen: the pull request is still
                closed and the forge won't reopen it, usually because its
                branch was deleted or rewritten after the close.

                `forge_error` means the forge failed on its own side (a 5xx):
                nothing is wrong with the request, so asking again may work.
                `upstreamStatus` and `requestId` then say what the forge
                answered with, for tracing a report. Update branch is tried a
                second time by the server before this is answered.

                `not_rate_limited` belongs to queueing an action: the forge
                isn't rate limited, so act directly. `not_open` is only an
                outcome of a queued action: the pull request was gone from the
                board when the reset came, merged or closed.

                Three codes belong to a few actions each: `already_up_to_date`
                (Update branch: nothing to bring in; Merge or Enable auto-merge
                on an empty pull request: nothing to merge; Merge on Forgejo when
                the change is already on the base: close the pull request),
                `auto_merge_not_allowed` (Enable auto-merge: the repo or pull
                request doesn't allow it) and `ready_to_merge` (Enable
                auto-merge: already clean, use Merge).
            message (str): A short reason in plain words, safe to show a person, always.
                With `code: forge_refused` it is the forge's own sentence. With
                `code: unknown` it is one of this server's sentences, for example
                that the forge didn't answer (including a 502, 503 or 504), that the
                sign-in expired, that a repository, run or job wasn't found, that
                there is nothing to rerun, that the branch changed while updating,
                or that the forge refused and gave no reason. It never holds an
                internal prefix, an API path, a URL or JSON.
            resets_at (datetime.datetime | Unset): Only with `rate_limited`, when the forge said so. When the budget comes
                back. On Forgejo it comes from the `Retry-After` header, in seconds or as a date.
            upstream_status (int | Unset): Only with `forge_error`. The HTTP status the forge answered with.
            request_id (str | Unset): Only with `forge_error`, and only when the forge sent one (GitHub's `X-GitHub-Request-
                Id`). What the forge's support asks for.
            merged_by (str | Unset): Only with `already_merged`, and only when the forge said. The login of whoever merged
                the pull request, from the same re-read that answered the code.
            merged_at (datetime.datetime | Unset): Only with `already_merged`, and only when the forge said. When the pull
                request was merged. Either of `mergedBy` and `mergedAt` can come without the other, and `message` names neither.
     """

    error: str
    code: str
    message: str
    resets_at: datetime.datetime | Unset = UNSET
    upstream_status: int | Unset = UNSET
    request_id: str | Unset = UNSET
    merged_by: str | Unset = UNSET
    merged_at: datetime.datetime | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)





    def to_dict(self) -> dict[str, Any]:
        error = self.error

        code = self.code

        message = self.message

        resets_at: str | Unset = UNSET
        if not isinstance(self.resets_at, Unset):
            resets_at = self.resets_at.isoformat()

        upstream_status = self.upstream_status

        request_id = self.request_id

        merged_by = self.merged_by

        merged_at: str | Unset = UNSET
        if not isinstance(self.merged_at, Unset):
            merged_at = self.merged_at.isoformat()


        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({
            "error": error,
            "code": code,
            "message": message,
        })
        if resets_at is not UNSET:
            field_dict["resetsAt"] = resets_at
        if upstream_status is not UNSET:
            field_dict["upstreamStatus"] = upstream_status
        if request_id is not UNSET:
            field_dict["requestId"] = request_id
        if merged_by is not UNSET:
            field_dict["mergedBy"] = merged_by
        if merged_at is not UNSET:
            field_dict["mergedAt"] = merged_at

        return field_dict



    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        error = d.pop("error")

        code = d.pop("code")

        message = d.pop("message")

        _resets_at = d.pop("resetsAt", UNSET)
        resets_at: datetime.datetime | Unset
        if isinstance(_resets_at,  Unset):
            resets_at = UNSET
        else:
            resets_at = datetime.datetime.fromisoformat(_resets_at)




        upstream_status = d.pop("upstreamStatus", UNSET)

        request_id = d.pop("requestId", UNSET)

        merged_by = d.pop("mergedBy", UNSET)

        _merged_at = d.pop("mergedAt", UNSET)
        merged_at: datetime.datetime | Unset
        if isinstance(_merged_at,  Unset):
            merged_at = UNSET
        else:
            merged_at = datetime.datetime.fromisoformat(_merged_at)




        action_error = cls(
            error=error,
            code=code,
            message=message,
            resets_at=resets_at,
            upstream_status=upstream_status,
            request_id=request_id,
            merged_by=merged_by,
            merged_at=merged_at,
        )


        action_error.additional_properties = d
        return action_error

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
