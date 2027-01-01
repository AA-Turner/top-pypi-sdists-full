from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, BinaryIO, TextIO, TYPE_CHECKING, Generator

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

from ..models.forge import Forge
from ..models.repo_status_visibility import RepoStatusVisibility
from ..types import UNSET, Unset
from typing import cast
import datetime






T = TypeVar("T", bound="RepoStatus")



@_attrs_define
class RepoStatus:
    """ One tracked repository, whether or not it currently has anything
    open — repoCount alone can't name it, and it wouldn't otherwise
    appear anywhere pullRequests/issues don't already mention it.

        Attributes:
            forge (Forge):
            full_name (str):
            url (str): The repo's own page on its forge, for linking out.
            ignored (bool): Whether the signed-in user has ignored this repo in either
                scope below — true whenever ignoredPRs or
                ignoredIssues is true. The repo itself still appears here
                with accurate hasWebhook/canManageWebhooks regardless.
            ignored_p_rs (bool): Whether the signed-in user has ignored this repo's pull
                requests specifically — its pullRequests entries are
                excluded from this same response and from Insights.
            ignored_issues (bool): Whether the signed-in user has ignored this repo's issues
                specifically — its issues entries are excluded from
                this same response and from Insights.
            has_webhook (bool): Whether this app has ever recorded a signature-verified
                webhook delivery for this repo. Passive: it reflects a real
                delivery having arrived, not whether a webhook object exists
                on the forge — a correctly configured webhook that just
                hasn't fired yet still reads false here, the same as a
                misconfigured one would.
            can_manage_webhooks (bool): Whether the signed-in user's own permission on this repo is
                enough to list/create its webhooks — GitHub requires admin
                specifically (write/maintain can push but still 404 on the
                hooks endpoint, by GitHub's own design); Forgejo's equivalent
                is its own admin permission flag.
                A point-in-time snapshot: a permission change since the last
                refresh can still make a later hook write fail despite this having
                said true. For a GitHub App connection
                there is no user role to read, so this is true when listing
                the repo's webhooks worked on the last refresh.
            auto_update_branch_own (bool): Whether this repo keeps a choice of its own for automatic branch
                updates, rather than following `repoDefaults`. It says nothing
                about whether the two differ.
            rebase_bots_own (bool): The same for rebasing bot pull requests.
            rebase_bots (bool): Whether rebasing bot pull requests is on for this repo: its own
                choice, else the default. A behind Dependabot or Renovate pull
                request gets the bot's own rebase, whatever the repo's
                automatic branch update setting says. Human, draft and
                release-please pull requests are not covered.
            auto_update_branch (bool): Whether automatic branch updates are on for this repo (its own
                choice, else the default) — any of its pull requests the
                background refresh finds behind its base branch gets updated
                the same way a manual "Update branch" click would. A
                Dependabot pull request gets its own rebase comment instead,
                and a Renovate one its own rebase label, mirroring their
                manual action buttons. A release-please pull request is
                always skipped by this background pass, so no unattended write
                lands on a release branch. The dashboard's manual "Update
                branch" button is still offered on it, since release-please
                has no rebase action of its own.
            logo_url (str | Unset): The repository's own logo, only when it has one: a GitHub
                repository's custom social preview image, or a Forgejo
                repository's own avatar. Absent otherwise, and never the
                generated social card GitHub shows for a repository with none,
                nor the owner's avatar. Always an https URL, passed through
                unchanged; the page loads it through GET /api/v1/images. On GitHub exactly
                repository-images.githubusercontent.com, on Forgejo the
                instance's own host. A GitHub custom image is a wide banner,
                not a square logo.
            visibility (RepoStatusVisibility | Unset): Who can see the repository on its forge, as the forge states it.
                `internal` exists on GitHub (organisation members only) and on
                Forgejo (signed-in users only); a Forgejo repository that is
                neither private nor internal is `public`, and so is one on an old
                server that sends no `internal` field. Forgejo always answers, so
                only a GitHub repository whose listing carried no visibility has
                none: absent, and a client must not read absence as `public`.
                Once the server has seen GitHub's deliveries agree with its reads
                often enough, one that makes a repository private changes this at
                once, told in a `board` event. One that makes it public waits for
                a read.
            webhook_locked_by_connection (bool | Unset): Present and true when canManageWebhooks is false because the
                connection itself can't manage webhooks on this repo (GitHub
                refused the hooks listing: a GitHub App without the Webhooks
                permission, or a repo outside its installation), rather than the
                signed-in user's role. Only GitHub sets it. A failed or
                rate-limited listing doesn't set it. Absent otherwise.
            webhook_reason (str | Unset): Why this repo has no live webhook, when the dashboard knows.
                Present only while hasWebhook is false, and absent when nothing
                has been tried or learned yet. A client shows it on the repo's
                row and decides the wording; new values are additive.

                - `no_permission`: the credential can't administer the repo
                  (canManageWebhooks is false), so no hook is attempted.
                  webhookLockedByConnection says when the fix is to the
                  connection.
                - `forge_unavailable`: the forge was rate limited, unreachable
                  or answered with a server error, so the automatic pass left
                  the repo for a later refresh. Nothing is broken; the
                  dashboard asks again by itself.
                - `forge_refused`: the forge refused to create the hook.
                  webhookReasonDetail has its reason, and webhookNextAttemptAt
                  says when the dashboard asks again.

                A public origin that makes no hook possible is not a per-repo
                reason: see `webhookOriginProblem` on the dashboard.
            webhook_reason_detail (str | Unset): What the forge itself said about the refusal, in one plain line.
                Present only when `webhookReason` is `forge_refused` and the forge
                gave a sentence; absent when it gave none, so a client never shows
                a dashboard sentence as the forge's.
            webhook_next_attempt_at (datetime.datetime | Unset): When the automatic pass next tries to create this repo's
                hook,
                present with webhookReason `forge_refused`. A refresh that runs
                after this time makes the attempt. It is not saved, so after a
                restart the pass tries again at once.
            failing_since (datetime.datetime | Unset): Present when the last fetch of this repository failed, and the
                time of the first failure in the run it is still part of. Its
                pull requests and issues are then the last good ones. Absent
                when the repository is fetching fine. It is not saved, so it
                restarts from the first failure after a restart.
            failing_for_good (bool | Unset): Present and true when failingSince is older than the cutoff the
                refresh schedule uses for a repository that keeps failing, a
                fixed multiple of the refresh interval. Retrying has not helped
                by then. The server works this out when it builds the response,
                so a client shows it without doing the arithmetic, and a
                repository crosses the cutoff in what the client sees at the
                next refresh. Absent otherwise.
     """

    forge: Forge
    full_name: str
    url: str
    ignored: bool
    ignored_p_rs: bool
    ignored_issues: bool
    has_webhook: bool
    can_manage_webhooks: bool
    auto_update_branch_own: bool
    rebase_bots_own: bool
    rebase_bots: bool
    auto_update_branch: bool
    logo_url: str | Unset = UNSET
    visibility: RepoStatusVisibility | Unset = UNSET
    webhook_locked_by_connection: bool | Unset = UNSET
    webhook_reason: str | Unset = UNSET
    webhook_reason_detail: str | Unset = UNSET
    webhook_next_attempt_at: datetime.datetime | Unset = UNSET
    failing_since: datetime.datetime | Unset = UNSET
    failing_for_good: bool | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)





    def to_dict(self) -> dict[str, Any]:
        forge = self.forge.value

        full_name = self.full_name

        url = self.url

        ignored = self.ignored

        ignored_p_rs = self.ignored_p_rs

        ignored_issues = self.ignored_issues

        has_webhook = self.has_webhook

        can_manage_webhooks = self.can_manage_webhooks

        auto_update_branch_own = self.auto_update_branch_own

        rebase_bots_own = self.rebase_bots_own

        rebase_bots = self.rebase_bots

        auto_update_branch = self.auto_update_branch

        logo_url = self.logo_url

        visibility: str | Unset = UNSET
        if not isinstance(self.visibility, Unset):
            visibility = self.visibility.value


        webhook_locked_by_connection = self.webhook_locked_by_connection

        webhook_reason = self.webhook_reason

        webhook_reason_detail = self.webhook_reason_detail

        webhook_next_attempt_at: str | Unset = UNSET
        if not isinstance(self.webhook_next_attempt_at, Unset):
            webhook_next_attempt_at = self.webhook_next_attempt_at.isoformat()

        failing_since: str | Unset = UNSET
        if not isinstance(self.failing_since, Unset):
            failing_since = self.failing_since.isoformat()

        failing_for_good = self.failing_for_good


        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({
            "forge": forge,
            "fullName": full_name,
            "url": url,
            "ignored": ignored,
            "ignoredPRs": ignored_p_rs,
            "ignoredIssues": ignored_issues,
            "hasWebhook": has_webhook,
            "canManageWebhooks": can_manage_webhooks,
            "autoUpdateBranchOwn": auto_update_branch_own,
            "rebaseBotsOwn": rebase_bots_own,
            "rebaseBots": rebase_bots,
            "autoUpdateBranch": auto_update_branch,
        })
        if logo_url is not UNSET:
            field_dict["logoUrl"] = logo_url
        if visibility is not UNSET:
            field_dict["visibility"] = visibility
        if webhook_locked_by_connection is not UNSET:
            field_dict["webhookLockedByConnection"] = webhook_locked_by_connection
        if webhook_reason is not UNSET:
            field_dict["webhookReason"] = webhook_reason
        if webhook_reason_detail is not UNSET:
            field_dict["webhookReasonDetail"] = webhook_reason_detail
        if webhook_next_attempt_at is not UNSET:
            field_dict["webhookNextAttemptAt"] = webhook_next_attempt_at
        if failing_since is not UNSET:
            field_dict["failingSince"] = failing_since
        if failing_for_good is not UNSET:
            field_dict["failingForGood"] = failing_for_good

        return field_dict



    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        forge = Forge(d.pop("forge"))




        full_name = d.pop("fullName")

        url = d.pop("url")

        ignored = d.pop("ignored")

        ignored_p_rs = d.pop("ignoredPRs")

        ignored_issues = d.pop("ignoredIssues")

        has_webhook = d.pop("hasWebhook")

        can_manage_webhooks = d.pop("canManageWebhooks")

        auto_update_branch_own = d.pop("autoUpdateBranchOwn")

        rebase_bots_own = d.pop("rebaseBotsOwn")

        rebase_bots = d.pop("rebaseBots")

        auto_update_branch = d.pop("autoUpdateBranch")

        logo_url = d.pop("logoUrl", UNSET)

        _visibility = d.pop("visibility", UNSET)
        visibility: RepoStatusVisibility | Unset
        if isinstance(_visibility,  Unset):
            visibility = UNSET
        else:
            visibility = RepoStatusVisibility(_visibility)




        webhook_locked_by_connection = d.pop("webhookLockedByConnection", UNSET)

        webhook_reason = d.pop("webhookReason", UNSET)

        webhook_reason_detail = d.pop("webhookReasonDetail", UNSET)

        _webhook_next_attempt_at = d.pop("webhookNextAttemptAt", UNSET)
        webhook_next_attempt_at: datetime.datetime | Unset
        if isinstance(_webhook_next_attempt_at,  Unset):
            webhook_next_attempt_at = UNSET
        else:
            webhook_next_attempt_at = datetime.datetime.fromisoformat(_webhook_next_attempt_at)




        _failing_since = d.pop("failingSince", UNSET)
        failing_since: datetime.datetime | Unset
        if isinstance(_failing_since,  Unset):
            failing_since = UNSET
        else:
            failing_since = datetime.datetime.fromisoformat(_failing_since)




        failing_for_good = d.pop("failingForGood", UNSET)

        repo_status = cls(
            forge=forge,
            full_name=full_name,
            url=url,
            ignored=ignored,
            ignored_p_rs=ignored_p_rs,
            ignored_issues=ignored_issues,
            has_webhook=has_webhook,
            can_manage_webhooks=can_manage_webhooks,
            auto_update_branch_own=auto_update_branch_own,
            rebase_bots_own=rebase_bots_own,
            rebase_bots=rebase_bots,
            auto_update_branch=auto_update_branch,
            logo_url=logo_url,
            visibility=visibility,
            webhook_locked_by_connection=webhook_locked_by_connection,
            webhook_reason=webhook_reason,
            webhook_reason_detail=webhook_reason_detail,
            webhook_next_attempt_at=webhook_next_attempt_at,
            failing_since=failing_since,
            failing_for_good=failing_for_good,
        )


        repo_status.additional_properties = d
        return repo_status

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
