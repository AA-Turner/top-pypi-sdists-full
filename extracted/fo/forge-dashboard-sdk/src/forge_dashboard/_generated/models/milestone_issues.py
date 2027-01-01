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
  from ..models.details_stale import DetailsStale
  from ..models.milestone_issue import MilestoneIssue
  from ..models.milestone_issues_milestone import MilestoneIssuesMilestone
  from ..models.milestone_issues_pull_requests import MilestoneIssuesPullRequests





T = TypeVar("T", bound="MilestoneIssues")



@_attrs_define
class MilestoneIssues:
    """ One page of one milestone's issues, with its header.

        Attributes:
            repo (str): The repository's full name, "owner/repo".
            milestone (MilestoneIssuesMilestone): The milestone's header.
            open_count (int): Open issues in the milestone, pull requests not counted.
            closed_count (int | None): Closed issues in the milestone, pull requests not counted. Null
                while `complete` is false: the board holds no closed issue, so the
                count is not known until the forge is read.
            complete (bool): False for the answer to a `cached` read that nothing was kept for,
                built from the open issues the dashboard already holds: it lists
                the open issues of the first page only, `closedCount` is null and
                `nextCursor` is null although more may follow. A client draws it,
                then asks again without `cached` for the forge's read. True for
                every read of the forge, kept or live.
            read_at (datetime.datetime): When the forge was last read for this content. On a `stale` answer
                this is the earlier read being shown, not now.
            items (list[MilestoneIssue]): This page's issues of this repository, newest first by issue
                number, in the `state` asked for.
            pull_requests (MilestoneIssuesPullRequests): Every pull request that an item's `linked` names, once, keyed by
                `<forge>:<owner>/<name>#<number>` of the pull request, for example
                `github:alrayyes/hush-hush#7`: its own repository, not always the
                milestone's. It is the exact key the pull request rows of the
                dashboard feed are identified by (forge, `repo` and `number`
                joined this way, the repository's case as the feed gives it).
                Only open pull requests the dashboard already holds, so it is
                empty when nothing links.
            next_cursor (None | str): The `cursor` that asks for the next page of this repository, or
                null on the last page.
            more_url (None | str): The milestone's issue list on the forge, for the issues this page
                doesn't hold. Null when nothing is cut off.
            current (bool | Unset): Set only on a `cached=true` answer, when the server can vouch that
                nothing has changed since the read: the repository's webhook was
                working when the read began and has been since, and no delivery
                about its issues, pull requests or milestones arrived since the read
                began or in the few seconds before it. It has no age limit. A
                renamed, recoloured or deleted label sends nothing about an issue,
                so it shows at the next live read. A client may then skip the live
                read. Absent means read live. Always absent on Forgejo and after a
                restart.
            stale (DetailsStale | Unset): Set on a details answer when the forge couldn't be read just now and
                the content is the last read, kept from before. The same for every
                forge. A client shows the content with a "may be out of date" notice
                built from this, and drops the notice when a later read succeeds.
     """

    repo: str
    milestone: MilestoneIssuesMilestone
    open_count: int
    closed_count: int | None
    complete: bool
    read_at: datetime.datetime
    items: list[MilestoneIssue]
    pull_requests: MilestoneIssuesPullRequests
    next_cursor: None | str
    more_url: None | str
    current: bool | Unset = UNSET
    stale: DetailsStale | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)





    def to_dict(self) -> dict[str, Any]:
        from ..models.details_stale import DetailsStale # noqa: PLC0415
        from ..models.milestone_issue import MilestoneIssue # noqa: PLC0415
        from ..models.milestone_issues_milestone import MilestoneIssuesMilestone # noqa: PLC0415
        from ..models.milestone_issues_pull_requests import MilestoneIssuesPullRequests # noqa: PLC0415
        repo = self.repo

        milestone = self.milestone.to_dict()

        open_count = self.open_count

        closed_count: int | None
        closed_count = self.closed_count

        complete = self.complete

        read_at = self.read_at.isoformat()

        items = []
        for items_item_data in self.items:
            items_item = items_item_data.to_dict()
            items.append(items_item)



        pull_requests = self.pull_requests.to_dict()

        next_cursor: None | str
        next_cursor = self.next_cursor

        more_url: None | str
        more_url = self.more_url

        current = self.current

        stale: dict[str, Any] | Unset = UNSET
        if not isinstance(self.stale, Unset):
            stale = self.stale.to_dict()


        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({
            "repo": repo,
            "milestone": milestone,
            "openCount": open_count,
            "closedCount": closed_count,
            "complete": complete,
            "readAt": read_at,
            "items": items,
            "pullRequests": pull_requests,
            "nextCursor": next_cursor,
            "moreUrl": more_url,
        })
        if current is not UNSET:
            field_dict["current"] = current
        if stale is not UNSET:
            field_dict["stale"] = stale

        return field_dict



    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.details_stale import DetailsStale # noqa: PLC0415
        from ..models.milestone_issue import MilestoneIssue # noqa: PLC0415
        from ..models.milestone_issues_milestone import MilestoneIssuesMilestone # noqa: PLC0415
        from ..models.milestone_issues_pull_requests import MilestoneIssuesPullRequests # noqa: PLC0415
        d = dict(src_dict)
        repo = d.pop("repo")

        milestone = MilestoneIssuesMilestone.from_dict(d.pop("milestone"))




        open_count = d.pop("openCount")

        def _parse_closed_count(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        closed_count = _parse_closed_count(d.pop("closedCount"))


        complete = d.pop("complete")

        read_at = datetime.datetime.fromisoformat(d.pop("readAt"))




        items = []
        _items = d.pop("items")
        for items_item_data in (_items):
            items_item = MilestoneIssue.from_dict(items_item_data)



            items.append(items_item)


        pull_requests = MilestoneIssuesPullRequests.from_dict(d.pop("pullRequests"))




        def _parse_next_cursor(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        next_cursor = _parse_next_cursor(d.pop("nextCursor"))


        def _parse_more_url(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        more_url = _parse_more_url(d.pop("moreUrl"))


        current = d.pop("current", UNSET)

        _stale = d.pop("stale", UNSET)
        stale: DetailsStale | Unset
        if isinstance(_stale,  Unset):
            stale = UNSET
        else:
            stale = DetailsStale.from_dict(_stale)




        milestone_issues = cls(
            repo=repo,
            milestone=milestone,
            open_count=open_count,
            closed_count=closed_count,
            complete=complete,
            read_at=read_at,
            items=items,
            pull_requests=pull_requests,
            next_cursor=next_cursor,
            more_url=more_url,
            current=current,
            stale=stale,
        )


        milestone_issues.additional_properties = d
        return milestone_issues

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
