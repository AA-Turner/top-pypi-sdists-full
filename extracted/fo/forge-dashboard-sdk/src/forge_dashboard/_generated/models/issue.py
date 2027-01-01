from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, BinaryIO, TextIO, TYPE_CHECKING, Generator

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

from ..models.forge import Forge
from ..types import UNSET, Unset
from typing import cast
import datetime

if TYPE_CHECKING:
  from ..models.blocked_by import BlockedBy
  from ..models.label import Label
  from ..models.linked_pull_request import LinkedPullRequest
  from ..models.milestone import Milestone
  from ..models.shipped_release import ShippedRelease
  from ..models.sub_issue_progress import SubIssueProgress





T = TypeVar("T", bound="Issue")



@_attrs_define
class Issue:
    """ 
        Attributes:
            forge (Forge):
            repo (str):
            number (int):
            title (str):
            url (str): The real issue URL on its own forge.
            linked_pull_requests (list[LinkedPullRequest]): The open pull requests that will close the issue when they
                merge,
                the other side of a pull request's `closesIssues`, ordered by
                repository and number. Always present, and empty when there are
                none. The server joins the pull requests it already holds, so it
                costs the forge no request. It counts every open pull request the
                user could see, including a draft and one they hid, but not one in
                a repository whose pull requests they ignore. A pull request that
                merged or closed is gone from the list on the next refresh.
            mentioned_by_pull_requests (list[LinkedPullRequest]): The open pull requests that mention the issue without
                closing it,
                the other side of a pull request's `mentionsIssues`, ordered by
                repository and number and with the same entry as
                `linkedPullRequests`. A pull request that closes or references the
                issue is only in that list. Always present, and empty when there
                are none. The pull requests counted are the same as in
                `linkedPullRequests`.
            referenced_by_pull_requests (list[LinkedPullRequest]): The open pull requests that reference the issue without
                closing it
                (`Refs #5`, `Related to #5`, `See #5`, `Part of #5`), the other side of a pull
                request's `refsIssues`, ordered by repository and number and with
                the same entry as `linkedPullRequests`. A pull request that closes
                the issue is only in `linkedPullRequests`. Always present, and
                empty when there are none. The pull requests counted are the same
                as in `linkedPullRequests`.
            shipped_in (list[ShippedRelease]): The releases whose notes name this issue, oldest first, so the
                first is the one that shipped it and the rest are backports. Always
                present, and empty when no release names it yet. Read from the
                releases the server already holds, never from a forge read of its
                own.
            housekeeping (bool): True for an issue a bot keeps open and rewrites, Renovate's
                "Dependency Dashboard", which is not work for a person. The
                server decides, so every client lists and counts the same
                issues. It stays in `issues`, and `openIssueCount` leaves it out,
                unless the user's `hideDependencyDashboard` setting is on: then
                the server leaves it out of `issues` as well.
            author (str):
            author_avatar_url (str): The forge's own avatar URL for whoever filed the issue, passed through unchanged. The
                page loads it through GET /api/v1/images. Empty when the forge supplies none, such as a deleted account.
            author_url (str): The author's profile page on the forge, built by the server from the forge's own web address.
                Empty when there is nothing to link to, such as a deleted account.
            labels (list[Label]):
            milestone (Milestone | None): The milestone the issue is in, or null when it is in none. It comes
                with the issue list, so it costs the forge no request per issue.
            created_at (datetime.datetime):
            updated_at (datetime.datetime):
            author_is_bot (bool | Unset): Present and true when a bot wrote it. The forge says so, or its login is one the
                server knows as a bot, a Renovate account named in Settings included.
            author_is_me (bool | Unset): Whether the signed-in user wrote it, by the connected GitHub login or else the
                username saved in Settings for its forge. Absent when neither is known, so a client must not read it as false.
            first_contribution (bool | Unset): Present and true when the forge says this is the author's first contribution
                to the repository. Forgejo reports nothing, so it is never present there.
            comment_count (int | Unset): How many comments the issue has. Absent where the forge doesn't say (on Forgejo,
                until its comments are read; see `lastCommentAt`), so a client must not read it as zero.
            last_comment_by (str | Unset): The login of whoever wrote the issue's newest comment. Absent when it has no
                comment, when the commenter's account is deleted, and on Forgejo while its comments are unread (see
                `lastCommentAt`).
            last_comment_at (datetime.datetime | Unset): When the newest comment on the issue was written (RFC 3339). Absent
                when it has no comment, and on Forgejo while its comments are unread (see `lastCommentAt`). On GitHub it comes
                with the issue list, so it costs no request per issue. On Forgejo it costs one read per issue, within the
                refresh's budget of 10 across a repository's pull requests and issues.
            last_comment_is_me (bool | Unset): Whether the signed-in user wrote the newest comment, compared like
                authorIsMe. Absent when there is no comment or neither login is known, so a client must not read it as false.
            due_on (datetime.date | Unset): The issue's due date as a calendar date, left out when it has none.
                Only a forge with due dates on issues sends it (Forgejo today);
                a milestone's due date is `milestone.dueOn`, never this. It is
                the date the forge holds, so show it as it is and don't convert it
                to another timezone. It comes with the issue list, so it costs the
                forge no request per issue.
            sub_issues (SubIssueProgress | Unset): How many of an issue's sub-issues are closed. Left out for an issue
                with none, and for a forge without sub-issues (Forgejo). It comes with
                the issue list, so it costs the forge no request per issue.
            blocked_by (BlockedBy | Unset): What still blocks an issue. Left out for an issue nothing open blocks,
                and in a repository with dependencies turned off. A blocker that is
                closed doesn't count. On GitHub it comes with the issue list. Forgejo
                takes a read per issue, kept while an issue without dependencies is
                unchanged.
     """

    forge: Forge
    repo: str
    number: int
    title: str
    url: str
    linked_pull_requests: list[LinkedPullRequest]
    mentioned_by_pull_requests: list[LinkedPullRequest]
    referenced_by_pull_requests: list[LinkedPullRequest]
    shipped_in: list[ShippedRelease]
    housekeeping: bool
    author: str
    author_avatar_url: str
    author_url: str
    labels: list[Label]
    milestone: Milestone | None
    created_at: datetime.datetime
    updated_at: datetime.datetime
    author_is_bot: bool | Unset = UNSET
    author_is_me: bool | Unset = UNSET
    first_contribution: bool | Unset = UNSET
    comment_count: int | Unset = UNSET
    last_comment_by: str | Unset = UNSET
    last_comment_at: datetime.datetime | Unset = UNSET
    last_comment_is_me: bool | Unset = UNSET
    due_on: datetime.date | Unset = UNSET
    sub_issues: SubIssueProgress | Unset = UNSET
    blocked_by: BlockedBy | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)





    def to_dict(self) -> dict[str, Any]:
        from ..models.blocked_by import BlockedBy # noqa: PLC0415
        from ..models.label import Label # noqa: PLC0415
        from ..models.linked_pull_request import LinkedPullRequest # noqa: PLC0415
        from ..models.milestone import Milestone # noqa: PLC0415
        from ..models.shipped_release import ShippedRelease # noqa: PLC0415
        from ..models.sub_issue_progress import SubIssueProgress # noqa: PLC0415
        forge = self.forge.value

        repo = self.repo

        number = self.number

        title = self.title

        url = self.url

        linked_pull_requests = []
        for linked_pull_requests_item_data in self.linked_pull_requests:
            linked_pull_requests_item = linked_pull_requests_item_data.to_dict()
            linked_pull_requests.append(linked_pull_requests_item)



        mentioned_by_pull_requests = []
        for mentioned_by_pull_requests_item_data in self.mentioned_by_pull_requests:
            mentioned_by_pull_requests_item = mentioned_by_pull_requests_item_data.to_dict()
            mentioned_by_pull_requests.append(mentioned_by_pull_requests_item)



        referenced_by_pull_requests = []
        for referenced_by_pull_requests_item_data in self.referenced_by_pull_requests:
            referenced_by_pull_requests_item = referenced_by_pull_requests_item_data.to_dict()
            referenced_by_pull_requests.append(referenced_by_pull_requests_item)



        shipped_in = []
        for shipped_in_item_data in self.shipped_in:
            shipped_in_item = shipped_in_item_data.to_dict()
            shipped_in.append(shipped_in_item)



        housekeeping = self.housekeeping

        author = self.author

        author_avatar_url = self.author_avatar_url

        author_url = self.author_url

        labels = []
        for labels_item_data in self.labels:
            labels_item = labels_item_data.to_dict()
            labels.append(labels_item)



        milestone: dict[str, Any] | None
        if isinstance(self.milestone, Milestone):
            milestone = self.milestone.to_dict()
        else:
            milestone = self.milestone

        created_at = self.created_at.isoformat()

        updated_at = self.updated_at.isoformat()

        author_is_bot = self.author_is_bot

        author_is_me = self.author_is_me

        first_contribution = self.first_contribution

        comment_count = self.comment_count

        last_comment_by = self.last_comment_by

        last_comment_at: str | Unset = UNSET
        if not isinstance(self.last_comment_at, Unset):
            last_comment_at = self.last_comment_at.isoformat()

        last_comment_is_me = self.last_comment_is_me

        due_on: str | Unset = UNSET
        if not isinstance(self.due_on, Unset):
            due_on = self.due_on.isoformat()

        sub_issues: dict[str, Any] | Unset = UNSET
        if not isinstance(self.sub_issues, Unset):
            sub_issues = self.sub_issues.to_dict()

        blocked_by: dict[str, Any] | Unset = UNSET
        if not isinstance(self.blocked_by, Unset):
            blocked_by = self.blocked_by.to_dict()


        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({
            "forge": forge,
            "repo": repo,
            "number": number,
            "title": title,
            "url": url,
            "linkedPullRequests": linked_pull_requests,
            "mentionedByPullRequests": mentioned_by_pull_requests,
            "referencedByPullRequests": referenced_by_pull_requests,
            "shippedIn": shipped_in,
            "housekeeping": housekeeping,
            "author": author,
            "authorAvatarUrl": author_avatar_url,
            "authorUrl": author_url,
            "labels": labels,
            "milestone": milestone,
            "createdAt": created_at,
            "updatedAt": updated_at,
        })
        if author_is_bot is not UNSET:
            field_dict["authorIsBot"] = author_is_bot
        if author_is_me is not UNSET:
            field_dict["authorIsMe"] = author_is_me
        if first_contribution is not UNSET:
            field_dict["firstContribution"] = first_contribution
        if comment_count is not UNSET:
            field_dict["commentCount"] = comment_count
        if last_comment_by is not UNSET:
            field_dict["lastCommentBy"] = last_comment_by
        if last_comment_at is not UNSET:
            field_dict["lastCommentAt"] = last_comment_at
        if last_comment_is_me is not UNSET:
            field_dict["lastCommentIsMe"] = last_comment_is_me
        if due_on is not UNSET:
            field_dict["dueOn"] = due_on
        if sub_issues is not UNSET:
            field_dict["subIssues"] = sub_issues
        if blocked_by is not UNSET:
            field_dict["blockedBy"] = blocked_by

        return field_dict



    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.blocked_by import BlockedBy # noqa: PLC0415
        from ..models.label import Label # noqa: PLC0415
        from ..models.linked_pull_request import LinkedPullRequest # noqa: PLC0415
        from ..models.milestone import Milestone # noqa: PLC0415
        from ..models.shipped_release import ShippedRelease # noqa: PLC0415
        from ..models.sub_issue_progress import SubIssueProgress # noqa: PLC0415
        d = dict(src_dict)
        forge = Forge(d.pop("forge"))




        repo = d.pop("repo")

        number = d.pop("number")

        title = d.pop("title")

        url = d.pop("url")

        linked_pull_requests = []
        _linked_pull_requests = d.pop("linkedPullRequests")
        for linked_pull_requests_item_data in (_linked_pull_requests):
            linked_pull_requests_item = LinkedPullRequest.from_dict(linked_pull_requests_item_data)



            linked_pull_requests.append(linked_pull_requests_item)


        mentioned_by_pull_requests = []
        _mentioned_by_pull_requests = d.pop("mentionedByPullRequests")
        for mentioned_by_pull_requests_item_data in (_mentioned_by_pull_requests):
            mentioned_by_pull_requests_item = LinkedPullRequest.from_dict(mentioned_by_pull_requests_item_data)



            mentioned_by_pull_requests.append(mentioned_by_pull_requests_item)


        referenced_by_pull_requests = []
        _referenced_by_pull_requests = d.pop("referencedByPullRequests")
        for referenced_by_pull_requests_item_data in (_referenced_by_pull_requests):
            referenced_by_pull_requests_item = LinkedPullRequest.from_dict(referenced_by_pull_requests_item_data)



            referenced_by_pull_requests.append(referenced_by_pull_requests_item)


        shipped_in = []
        _shipped_in = d.pop("shippedIn")
        for shipped_in_item_data in (_shipped_in):
            shipped_in_item = ShippedRelease.from_dict(shipped_in_item_data)



            shipped_in.append(shipped_in_item)


        housekeeping = d.pop("housekeeping")

        author = d.pop("author")

        author_avatar_url = d.pop("authorAvatarUrl")

        author_url = d.pop("authorUrl")

        labels = []
        _labels = d.pop("labels")
        for labels_item_data in (_labels):
            labels_item = Label.from_dict(labels_item_data)



            labels.append(labels_item)


        def _parse_milestone(data: object) -> Milestone | None:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                milestone_type_0 = Milestone.from_dict(data)



                return milestone_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(Milestone | None, data)

        milestone = _parse_milestone(d.pop("milestone"))


        created_at = datetime.datetime.fromisoformat(d.pop("createdAt"))




        updated_at = datetime.datetime.fromisoformat(d.pop("updatedAt"))




        author_is_bot = d.pop("authorIsBot", UNSET)

        author_is_me = d.pop("authorIsMe", UNSET)

        first_contribution = d.pop("firstContribution", UNSET)

        comment_count = d.pop("commentCount", UNSET)

        last_comment_by = d.pop("lastCommentBy", UNSET)

        _last_comment_at = d.pop("lastCommentAt", UNSET)
        last_comment_at: datetime.datetime | Unset
        if isinstance(_last_comment_at,  Unset):
            last_comment_at = UNSET
        else:
            last_comment_at = datetime.datetime.fromisoformat(_last_comment_at)




        last_comment_is_me = d.pop("lastCommentIsMe", UNSET)

        _due_on = d.pop("dueOn", UNSET)
        due_on: datetime.date | Unset
        if isinstance(_due_on,  Unset):
            due_on = UNSET
        else:
            due_on = datetime.date.fromisoformat(_due_on)




        _sub_issues = d.pop("subIssues", UNSET)
        sub_issues: SubIssueProgress | Unset
        if isinstance(_sub_issues,  Unset):
            sub_issues = UNSET
        else:
            sub_issues = SubIssueProgress.from_dict(_sub_issues)




        _blocked_by = d.pop("blockedBy", UNSET)
        blocked_by: BlockedBy | Unset
        if isinstance(_blocked_by,  Unset):
            blocked_by = UNSET
        else:
            blocked_by = BlockedBy.from_dict(_blocked_by)




        issue = cls(
            forge=forge,
            repo=repo,
            number=number,
            title=title,
            url=url,
            linked_pull_requests=linked_pull_requests,
            mentioned_by_pull_requests=mentioned_by_pull_requests,
            referenced_by_pull_requests=referenced_by_pull_requests,
            shipped_in=shipped_in,
            housekeeping=housekeeping,
            author=author,
            author_avatar_url=author_avatar_url,
            author_url=author_url,
            labels=labels,
            milestone=milestone,
            created_at=created_at,
            updated_at=updated_at,
            author_is_bot=author_is_bot,
            author_is_me=author_is_me,
            first_contribution=first_contribution,
            comment_count=comment_count,
            last_comment_by=last_comment_by,
            last_comment_at=last_comment_at,
            last_comment_is_me=last_comment_is_me,
            due_on=due_on,
            sub_issues=sub_issues,
            blocked_by=blocked_by,
        )


        issue.additional_properties = d
        return issue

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
