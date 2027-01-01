from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, BinaryIO, TextIO, TYPE_CHECKING, Generator

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

from ..models.issue_details_kind import IssueDetailsKind
from ..models.issue_details_state import IssueDetailsState
from ..types import UNSET, Unset
from typing import cast
import datetime

if TYPE_CHECKING:
  from ..models.details_body import DetailsBody
  from ..models.details_comment import DetailsComment
  from ..models.details_stale import DetailsStale
  from ..models.issue_link import IssueLink
  from ..models.issue_pull_request import IssuePullRequest
  from ..models.item_reference import ItemReference
  from ..models.shipped_release import ShippedRelease
  from ..models.sub_issue_progress import SubIssueProgress





T = TypeVar("T", bound="IssueDetails")



@_attrs_define
class IssueDetails:
    """ What the issue dialog shows.

        Attributes:
            kind (IssueDetailsKind): What the number turned out to be. A forge shares one number space
                between issues and pull requests, so a bare number in a description
                can name either, and this endpoint answers for both. The
                client decides which dialog to open; a pull request's `state` is
                `closed` once it is merged as well as when it is closed unmerged.
            state (IssueDetailsState): Whether the forge has the issue open or closed right now. The
                dialog draws its status from this, so an issue closed or reopened
                while the dialog is open shows the change.
            close_reason_supported (bool): Whether closing this issue can record a `reason` (`completed` or
                `not_planned`, see `POST /api/v1/issues/close`). False when the
                forge has no such thing, and always false when `kind` is
                `pullRequest`.
            shipped_in (list[ShippedRelease]): The releases whose notes name this item, oldest first, so the
                first is the one that shipped it and the rest are backports. A
                reference is a `#NUMBER`, an `owner/repo#NUMBER` or a link to it
                on the same forge. Always present, and empty when no release names
                it yet. Read from the releases the server already holds, never from
                a forge read of its own.
            description (DetailsBody): A pull request's description, or the release notes of a release pull request.
            comments (list[DetailsComment]): The conversation, oldest first, at most the first 50.
            comment_count (int): How many comments the forge has on the issue.
            comments_truncated (bool): True when `commentCount` is more than the comments returned.
            references (list[ItemReference]): The items related to this one, incoming first and then outgoing.
                An empty array means nothing is related. A closed or merged item
                has them as well as an open one: the board's own pills list open
                pull requests only.

                The `incoming` entries are the items that refer to this one, as
                the forge's own timeline records them, newest first, at most the
                first 50.

                The `outgoing` entries are the items this one's own title and
                description refer to, in the order the text names them (closing
                ones first, then references, then mentions), at most 20. The
                forge records only what refers to an item, so the text is read
                the way the board reads a pull request's and each named item is
                looked up for its title and state. An item that can't be read
                (missing, no access) is left out, and a lookup that fails leaves
                the outgoing entries out without failing the read. A closing
                keyword counts as `closes` only in a pull request, and the base
                branch isn't checked; in an issue it is a `mentions`.
            read_at (datetime.datetime | Unset): When the forge was last read for this content. On a `stale` answer
                this is the earlier read being shown, not now.
            stale (DetailsStale | Unset): Set on a details answer when the forge couldn't be read just now and
                the content is the last read, kept from before. The same for every
                forge. A client shows the content with a "may be out of date" notice
                built from this, and drops the notice when a later read succeeds.
            current (bool | Unset): Set only on a `cached=true` answer, when the server can vouch that
                nothing shown has changed since the read: no comment, review, label,
                edit or state delivery named this item since the read began or in
                the few seconds before it, the read is under a minute old (a
                reaction sends no event) and the repository's webhook sends those
                events: the last refresh found it, switched on and subscribed to
                them, when the read began and since. A hook since seen broken, or
                created or repaired by the dashboard, withdraws earlier reads. A
                client may then skip the live read. Absent means read live. Always
                absent on Forgejo and after a restart.
            partial (bool | Unset): Set only on a `cached=true` answer that nothing was read for, built
                from the description a GitHub webhook delivery stated. The
                description (and the state of an issue) are the forge's own words as
                of that delivery. Comments, reactions, references and the review
                comment count were not read, so the lists are empty and the counts
                are zero, and that is not a claim about the forge. `current` is
                never set with it: the client reads live for the rest. Absent on any
                answer from a read, and where no delivery was held (after a restart,
                or on a forge that sends no such events). Also absent when the
                comments were served from the ones held from deliveries. Their ids,
                count, author and text were proven against full reads, and the
                reactions, references and review comment count are left for the
                live read. `partial` absent does not
                mean a full read was made: read `current` to tell.
            pull_request (IssuePullRequest | Unset): Present only when `kind` is `pullRequest`: what the header of a pull
                request needs when the board has no row for it, because it is closed,
                merged or in a repository the board doesn't track. The dialog words it.
            time_spent_seconds (int | Unset): The time logged on a Forgejo issue, added up, in seconds. Forgejo
                gives a token that can't write issues only its own entries, so the
                total is then its own time. Left out for a GitHub issue, which has no
                time tracking, for a pull request, on a repository with time tracking
                off, where no time is logged, where the entries go past 10 pages or
                couldn't be read, and on a `partial` answer.
            sub_issue_progress (SubIssueProgress | Unset): How many of an issue's sub-issues are closed. Left out for an
                issue
                with none, and for a forge without sub-issues (Forgejo). It comes with
                the issue list, so it costs the forge no request per issue.
            sub_issues (list[IssueLink] | Unset): The issue's sub-issues, open and closed, at most the first 50. Left
                out for an issue with none, for a pull request, and on a forge
                without sub-issues (Forgejo). `subIssueProgress` counts all of
                them, so a client says when the list is shorter.
            blockers (list[IssueLink] | Unset): The open issues blocking this one, at most the first 50. A closed
                blocker blocks nothing and is left out. Left out when nothing open
                blocks the issue, for a pull request, and in a repository with
                dependencies turned off. On Forgejo, a blocker the token may not see
                is left out.
     """

    kind: IssueDetailsKind
    state: IssueDetailsState
    close_reason_supported: bool
    shipped_in: list[ShippedRelease]
    description: DetailsBody
    comments: list[DetailsComment]
    comment_count: int
    comments_truncated: bool
    references: list[ItemReference]
    read_at: datetime.datetime | Unset = UNSET
    stale: DetailsStale | Unset = UNSET
    current: bool | Unset = UNSET
    partial: bool | Unset = UNSET
    pull_request: IssuePullRequest | Unset = UNSET
    time_spent_seconds: int | Unset = UNSET
    sub_issue_progress: SubIssueProgress | Unset = UNSET
    sub_issues: list[IssueLink] | Unset = UNSET
    blockers: list[IssueLink] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)





    def to_dict(self) -> dict[str, Any]:
        from ..models.details_body import DetailsBody # noqa: PLC0415
        from ..models.details_comment import DetailsComment # noqa: PLC0415
        from ..models.details_stale import DetailsStale # noqa: PLC0415
        from ..models.issue_link import IssueLink # noqa: PLC0415
        from ..models.issue_pull_request import IssuePullRequest # noqa: PLC0415
        from ..models.item_reference import ItemReference # noqa: PLC0415
        from ..models.shipped_release import ShippedRelease # noqa: PLC0415
        from ..models.sub_issue_progress import SubIssueProgress # noqa: PLC0415
        kind = self.kind.value

        state = self.state.value

        close_reason_supported = self.close_reason_supported

        shipped_in = []
        for shipped_in_item_data in self.shipped_in:
            shipped_in_item = shipped_in_item_data.to_dict()
            shipped_in.append(shipped_in_item)



        description = self.description.to_dict()

        comments = []
        for comments_item_data in self.comments:
            comments_item = comments_item_data.to_dict()
            comments.append(comments_item)



        comment_count = self.comment_count

        comments_truncated = self.comments_truncated

        references = []
        for references_item_data in self.references:
            references_item = references_item_data.to_dict()
            references.append(references_item)



        read_at: str | Unset = UNSET
        if not isinstance(self.read_at, Unset):
            read_at = self.read_at.isoformat()

        stale: dict[str, Any] | Unset = UNSET
        if not isinstance(self.stale, Unset):
            stale = self.stale.to_dict()

        current = self.current

        partial = self.partial

        pull_request: dict[str, Any] | Unset = UNSET
        if not isinstance(self.pull_request, Unset):
            pull_request = self.pull_request.to_dict()

        time_spent_seconds = self.time_spent_seconds

        sub_issue_progress: dict[str, Any] | Unset = UNSET
        if not isinstance(self.sub_issue_progress, Unset):
            sub_issue_progress = self.sub_issue_progress.to_dict()

        sub_issues: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.sub_issues, Unset):
            sub_issues = []
            for sub_issues_item_data in self.sub_issues:
                sub_issues_item = sub_issues_item_data.to_dict()
                sub_issues.append(sub_issues_item)



        blockers: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.blockers, Unset):
            blockers = []
            for blockers_item_data in self.blockers:
                blockers_item = blockers_item_data.to_dict()
                blockers.append(blockers_item)




        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({
            "kind": kind,
            "state": state,
            "closeReasonSupported": close_reason_supported,
            "shippedIn": shipped_in,
            "description": description,
            "comments": comments,
            "commentCount": comment_count,
            "commentsTruncated": comments_truncated,
            "references": references,
        })
        if read_at is not UNSET:
            field_dict["readAt"] = read_at
        if stale is not UNSET:
            field_dict["stale"] = stale
        if current is not UNSET:
            field_dict["current"] = current
        if partial is not UNSET:
            field_dict["partial"] = partial
        if pull_request is not UNSET:
            field_dict["pullRequest"] = pull_request
        if time_spent_seconds is not UNSET:
            field_dict["timeSpentSeconds"] = time_spent_seconds
        if sub_issue_progress is not UNSET:
            field_dict["subIssueProgress"] = sub_issue_progress
        if sub_issues is not UNSET:
            field_dict["subIssues"] = sub_issues
        if blockers is not UNSET:
            field_dict["blockers"] = blockers

        return field_dict



    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.details_body import DetailsBody # noqa: PLC0415
        from ..models.details_comment import DetailsComment # noqa: PLC0415
        from ..models.details_stale import DetailsStale # noqa: PLC0415
        from ..models.issue_link import IssueLink # noqa: PLC0415
        from ..models.issue_pull_request import IssuePullRequest # noqa: PLC0415
        from ..models.item_reference import ItemReference # noqa: PLC0415
        from ..models.shipped_release import ShippedRelease # noqa: PLC0415
        from ..models.sub_issue_progress import SubIssueProgress # noqa: PLC0415
        d = dict(src_dict)
        kind = IssueDetailsKind(d.pop("kind"))




        state = IssueDetailsState(d.pop("state"))




        close_reason_supported = d.pop("closeReasonSupported")

        shipped_in = []
        _shipped_in = d.pop("shippedIn")
        for shipped_in_item_data in (_shipped_in):
            shipped_in_item = ShippedRelease.from_dict(shipped_in_item_data)



            shipped_in.append(shipped_in_item)


        description = DetailsBody.from_dict(d.pop("description"))




        comments = []
        _comments = d.pop("comments")
        for comments_item_data in (_comments):
            comments_item = DetailsComment.from_dict(comments_item_data)



            comments.append(comments_item)


        comment_count = d.pop("commentCount")

        comments_truncated = d.pop("commentsTruncated")

        references = []
        _references = d.pop("references")
        for references_item_data in (_references):
            references_item = ItemReference.from_dict(references_item_data)



            references.append(references_item)


        _read_at = d.pop("readAt", UNSET)
        read_at: datetime.datetime | Unset
        if isinstance(_read_at,  Unset):
            read_at = UNSET
        else:
            read_at = datetime.datetime.fromisoformat(_read_at)




        _stale = d.pop("stale", UNSET)
        stale: DetailsStale | Unset
        if isinstance(_stale,  Unset):
            stale = UNSET
        else:
            stale = DetailsStale.from_dict(_stale)




        current = d.pop("current", UNSET)

        partial = d.pop("partial", UNSET)

        _pull_request = d.pop("pullRequest", UNSET)
        pull_request: IssuePullRequest | Unset
        if isinstance(_pull_request,  Unset):
            pull_request = UNSET
        else:
            pull_request = IssuePullRequest.from_dict(_pull_request)




        time_spent_seconds = d.pop("timeSpentSeconds", UNSET)

        _sub_issue_progress = d.pop("subIssueProgress", UNSET)
        sub_issue_progress: SubIssueProgress | Unset
        if isinstance(_sub_issue_progress,  Unset):
            sub_issue_progress = UNSET
        else:
            sub_issue_progress = SubIssueProgress.from_dict(_sub_issue_progress)




        _sub_issues = d.pop("subIssues", UNSET)
        sub_issues: list[IssueLink] | Unset = UNSET
        if _sub_issues is not UNSET:
            sub_issues = []
            for sub_issues_item_data in _sub_issues:
                sub_issues_item = IssueLink.from_dict(sub_issues_item_data)



                sub_issues.append(sub_issues_item)


        _blockers = d.pop("blockers", UNSET)
        blockers: list[IssueLink] | Unset = UNSET
        if _blockers is not UNSET:
            blockers = []
            for blockers_item_data in _blockers:
                blockers_item = IssueLink.from_dict(blockers_item_data)



                blockers.append(blockers_item)


        issue_details = cls(
            kind=kind,
            state=state,
            close_reason_supported=close_reason_supported,
            shipped_in=shipped_in,
            description=description,
            comments=comments,
            comment_count=comment_count,
            comments_truncated=comments_truncated,
            references=references,
            read_at=read_at,
            stale=stale,
            current=current,
            partial=partial,
            pull_request=pull_request,
            time_spent_seconds=time_spent_seconds,
            sub_issue_progress=sub_issue_progress,
            sub_issues=sub_issues,
            blockers=blockers,
        )


        issue_details.additional_properties = d
        return issue_details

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
