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
  from ..models.details_body import DetailsBody
  from ..models.details_comment import DetailsComment
  from ..models.details_stale import DetailsStale
  from ..models.shipped_release import ShippedRelease





T = TypeVar("T", bound="PullRequestDetails")



@_attrs_define
class PullRequestDetails:
    """ What the pull request dialog shows.

        Attributes:
            description (DetailsBody): A pull request's description, or the release notes of a release pull request.
            comments (list[DetailsComment]): The conversation, oldest first, at most the first 50.
            comment_count (int): How many comments the forge has on the pull request.
            comments_truncated (bool): True when `commentCount` is more than the comments returned.
            review_comment_count (int): How many review comments the pull request has, the ones on a line
                of code, replies included. Only the number: the comments
                themselves are not in `comments`, and `commentCount` leaves them
                out too. A client says how many there are and links to the forge.
                It counts what the row's `reviewComments` counts, but the two can
                differ. On GitHub the row reads the first 30 review threads and
                this reads the first 100, so the row can report fewer with nothing
                new written. A Forgejo draft's row reports 0. This is also read
                live, so it can be newer than the row.
            review_comments_truncated (bool): True when the forge has more review threads than were counted, so
                `reviewCommentCount` is a lower bound. GitHub only, past the first
                100 threads; always false on Forgejo, where every review is read.
            release_notes (DetailsBody | None): For a release pull request, the release notes it will publish (a
                release-please pull request's description is its changelog). Null
                for any other pull request, and for a release pull request this
                app can't identify. Never an empty string.
            shipped_in (list[ShippedRelease]): The releases whose notes name this pull request, oldest first, so the
                first is the one that shipped it and the rest are backports. A
                reference is a `#NUMBER`, an `owner/repo#NUMBER` or a link to it
                on the same forge. Always present, and empty when no release names
                it yet. Read from the releases the server already holds, never from
                a forge read of its own.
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
     """

    description: DetailsBody
    comments: list[DetailsComment]
    comment_count: int
    comments_truncated: bool
    review_comment_count: int
    review_comments_truncated: bool
    release_notes: DetailsBody | None
    shipped_in: list[ShippedRelease]
    read_at: datetime.datetime | Unset = UNSET
    stale: DetailsStale | Unset = UNSET
    current: bool | Unset = UNSET
    partial: bool | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)





    def to_dict(self) -> dict[str, Any]:
        from ..models.details_body import DetailsBody # noqa: PLC0415
        from ..models.details_comment import DetailsComment # noqa: PLC0415
        from ..models.details_stale import DetailsStale # noqa: PLC0415
        from ..models.shipped_release import ShippedRelease # noqa: PLC0415
        description = self.description.to_dict()

        comments = []
        for comments_item_data in self.comments:
            comments_item = comments_item_data.to_dict()
            comments.append(comments_item)



        comment_count = self.comment_count

        comments_truncated = self.comments_truncated

        review_comment_count = self.review_comment_count

        review_comments_truncated = self.review_comments_truncated

        release_notes: dict[str, Any] | None
        if isinstance(self.release_notes, DetailsBody):
            release_notes = self.release_notes.to_dict()
        else:
            release_notes = self.release_notes

        shipped_in = []
        for shipped_in_item_data in self.shipped_in:
            shipped_in_item = shipped_in_item_data.to_dict()
            shipped_in.append(shipped_in_item)



        read_at: str | Unset = UNSET
        if not isinstance(self.read_at, Unset):
            read_at = self.read_at.isoformat()

        stale: dict[str, Any] | Unset = UNSET
        if not isinstance(self.stale, Unset):
            stale = self.stale.to_dict()

        current = self.current

        partial = self.partial


        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({
            "description": description,
            "comments": comments,
            "commentCount": comment_count,
            "commentsTruncated": comments_truncated,
            "reviewCommentCount": review_comment_count,
            "reviewCommentsTruncated": review_comments_truncated,
            "releaseNotes": release_notes,
            "shippedIn": shipped_in,
        })
        if read_at is not UNSET:
            field_dict["readAt"] = read_at
        if stale is not UNSET:
            field_dict["stale"] = stale
        if current is not UNSET:
            field_dict["current"] = current
        if partial is not UNSET:
            field_dict["partial"] = partial

        return field_dict



    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.details_body import DetailsBody # noqa: PLC0415
        from ..models.details_comment import DetailsComment # noqa: PLC0415
        from ..models.details_stale import DetailsStale # noqa: PLC0415
        from ..models.shipped_release import ShippedRelease # noqa: PLC0415
        d = dict(src_dict)
        description = DetailsBody.from_dict(d.pop("description"))




        comments = []
        _comments = d.pop("comments")
        for comments_item_data in (_comments):
            comments_item = DetailsComment.from_dict(comments_item_data)



            comments.append(comments_item)


        comment_count = d.pop("commentCount")

        comments_truncated = d.pop("commentsTruncated")

        review_comment_count = d.pop("reviewCommentCount")

        review_comments_truncated = d.pop("reviewCommentsTruncated")

        def _parse_release_notes(data: object) -> DetailsBody | None:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                release_notes_type_1 = DetailsBody.from_dict(data)



                return release_notes_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(DetailsBody | None, data)

        release_notes = _parse_release_notes(d.pop("releaseNotes"))


        shipped_in = []
        _shipped_in = d.pop("shippedIn")
        for shipped_in_item_data in (_shipped_in):
            shipped_in_item = ShippedRelease.from_dict(shipped_in_item_data)



            shipped_in.append(shipped_in_item)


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

        pull_request_details = cls(
            description=description,
            comments=comments,
            comment_count=comment_count,
            comments_truncated=comments_truncated,
            review_comment_count=review_comment_count,
            review_comments_truncated=review_comments_truncated,
            release_notes=release_notes,
            shipped_in=shipped_in,
            read_at=read_at,
            stale=stale,
            current=current,
            partial=partial,
        )


        pull_request_details.additional_properties = d
        return pull_request_details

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
