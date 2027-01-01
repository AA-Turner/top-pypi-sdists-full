from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, BinaryIO, TextIO, TYPE_CHECKING, Generator

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

from ..types import UNSET, Unset
from typing import cast

if TYPE_CHECKING:
  from ..models.nav_issue_count import NavIssueCount
  from ..models.nav_pull_request_count import NavPullRequestCount
  from ..models.needs_you_count import NeedsYouCount





T = TypeVar("T", bound="CountsByKind")



@_attrs_define
class CountsByKind:
    """ The board's numbers by the data they count, so a client decides where
    each is shown. Pull requests are grouped by their `kind`, and leave out
    ignored repos, drafts and hidden pull requests whatever `includeDrafts`
    and `includeHidden` ask for. Always present, with zeros when there is
    nothing. Main branches aren't counted: a client counts the rows,
    apart from the failed runs, missed scheduled runs, inactive schedules
    and deployments in `needsYou`.
    `leakedSecrets` is the one fact about them: how many open leaked
    secrets the followed repositories have, for the key on the Branches
    link. It is a count only; the alerts are served to a signed-in session
    alone, and MCP's `get_dashboard` sends zero. `milestones` is how many
    milestones are open.

        Attributes:
            regular (NavPullRequestCount): The numbers for one group of pull requests. `running`, `queued`,
                `failed`,
                `passed`, `cancelled`, `noChecks` and `awaitingApproval` split `total`:
                each pull request is in exactly one of them, so they add up to it.
                `behindBase` and `inConflict` are not parts of `total`. They are facts
                about the same pull requests, so a client can mark the group that holds
                one. A draft, a hidden pull request and an empty one (behind only) are
                counted nowhere. All ten are always present; `failedRunning` and `queuedStarted` are left
                out when zero.
            dependency (NavPullRequestCount): The numbers for one group of pull requests. `running`, `queued`,
                `failed`,
                `passed`, `cancelled`, `noChecks` and `awaitingApproval` split `total`:
                each pull request is in exactly one of them, so they add up to it.
                `behindBase` and `inConflict` are not parts of `total`. They are facts
                about the same pull requests, so a client can mark the group that holds
                one. A draft, a hidden pull request and an empty one (behind only) are
                counted nowhere. All ten are always present; `failedRunning` and `queuedStarted` are left
                out when zero.
            release (NavPullRequestCount): The numbers for one group of pull requests. `running`, `queued`,
                `failed`,
                `passed`, `cancelled`, `noChecks` and `awaitingApproval` split `total`:
                each pull request is in exactly one of them, so they add up to it.
                `behindBase` and `inConflict` are not parts of `total`. They are facts
                about the same pull requests, so a client can mark the group that holds
                one. A draft, a hidden pull request and an empty one (behind only) are
                counted nowhere. All ten are always present; `failedRunning` and `queuedStarted` are left
                out when zero.
            issues (NavIssueCount):
            leaked_secrets (int): Open leaked secrets across the followed repositories. Zero where
                the forge has no secret scanning or the permission isn't granted.
                Read from the webhook-fed advisory cache, so it costs the forge
                nothing between deliveries, and it follows a delivery on the next
                snapshot.
            needs_you (NeedsYouCount | Unset): How much needs the account, for the number beside the avatar. Left out
                until every list has been read once, so an unread list never looks like
                nothing to do. MCP's `get_dashboard` leaves it out, like the lists it
                counts.
            milestones (NavIssueCount | Unset):
     """

    regular: NavPullRequestCount
    dependency: NavPullRequestCount
    release: NavPullRequestCount
    issues: NavIssueCount
    leaked_secrets: int
    needs_you: NeedsYouCount | Unset = UNSET
    milestones: NavIssueCount | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)





    def to_dict(self) -> dict[str, Any]:
        from ..models.nav_issue_count import NavIssueCount # noqa: PLC0415
        from ..models.nav_pull_request_count import NavPullRequestCount # noqa: PLC0415
        from ..models.needs_you_count import NeedsYouCount # noqa: PLC0415
        regular = self.regular.to_dict()

        dependency = self.dependency.to_dict()

        release = self.release.to_dict()

        issues = self.issues.to_dict()

        leaked_secrets = self.leaked_secrets

        needs_you: dict[str, Any] | Unset = UNSET
        if not isinstance(self.needs_you, Unset):
            needs_you = self.needs_you.to_dict()

        milestones: dict[str, Any] | Unset = UNSET
        if not isinstance(self.milestones, Unset):
            milestones = self.milestones.to_dict()


        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({
            "regular": regular,
            "dependency": dependency,
            "release": release,
            "issues": issues,
            "leakedSecrets": leaked_secrets,
        })
        if needs_you is not UNSET:
            field_dict["needsYou"] = needs_you
        if milestones is not UNSET:
            field_dict["milestones"] = milestones

        return field_dict



    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.nav_issue_count import NavIssueCount # noqa: PLC0415
        from ..models.nav_pull_request_count import NavPullRequestCount # noqa: PLC0415
        from ..models.needs_you_count import NeedsYouCount # noqa: PLC0415
        d = dict(src_dict)
        regular = NavPullRequestCount.from_dict(d.pop("regular"))




        dependency = NavPullRequestCount.from_dict(d.pop("dependency"))




        release = NavPullRequestCount.from_dict(d.pop("release"))




        issues = NavIssueCount.from_dict(d.pop("issues"))




        leaked_secrets = d.pop("leakedSecrets")

        _needs_you = d.pop("needsYou", UNSET)
        needs_you: NeedsYouCount | Unset
        if isinstance(_needs_you,  Unset):
            needs_you = UNSET
        else:
            needs_you = NeedsYouCount.from_dict(_needs_you)




        _milestones = d.pop("milestones", UNSET)
        milestones: NavIssueCount | Unset
        if isinstance(_milestones,  Unset):
            milestones = UNSET
        else:
            milestones = NavIssueCount.from_dict(_milestones)




        counts_by_kind = cls(
            regular=regular,
            dependency=dependency,
            release=release,
            issues=issues,
            leaked_secrets=leaked_secrets,
            needs_you=needs_you,
            milestones=milestones,
        )


        counts_by_kind.additional_properties = d
        return counts_by_kind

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
