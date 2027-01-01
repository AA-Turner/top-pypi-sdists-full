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
  from ..models.auto_merged_pull_request import AutoMergedPullRequest
  from ..models.connected_forge import ConnectedForge
  from ..models.counts_by_kind import CountsByKind
  from ..models.forge_health import ForgeHealth
  from ..models.hidden_draft_counts import HiddenDraftCounts
  from ..models.hidden_drafts_by_kind import HiddenDraftsByKind
  from ..models.issue import Issue
  from ..models.main_branches import MainBranches
  from ..models.nav_counts import NavCounts
  from ..models.page_auto_update import PageAutoUpdate
  from ..models.pull_request import PullRequest
  from ..models.queued_action import QueuedAction
  from ..models.repo_defaults import RepoDefaults
  from ..models.repo_status import RepoStatus
  from ..models.shared_failure import SharedFailure





T = TypeVar("T", bound="Dashboard")



@_attrs_define
class Dashboard:
    """ 
        Attributes:
            queued_actions (list[QueuedAction]): The signed-in user's queued actions, waiting and finished in the
                last 24 hours (GET /api/v1/queued-actions), so a client shows them on
                its rows and learns an outcome from the stream it
                already reads. Always present, empty when there are none.
            auto_merged (list[AutoMergedPullRequest]): Pull requests this app auto-merged in the last ten minutes, newest
                first. They have already left `pullRequests`, so this is how a
                client shows "Auto-merged owner/repo#N after checks passed". Always
                present, empty when there are none. A client shows each one once,
                matched on `forge`, `fullName`, `number` and `mergedAt`.
            open_issue_count (int): How many of `issues` are real work: all of them except the
                `housekeeping` ones. What the Issues badge shows.
            hide_dependency_dashboard (bool): The signed-in user's own `hideDependencyDashboard` setting, so a
                client knows whether the Dependency Dashboard issue is left out of
                `issues` without reading GET /api/v1/settings. Always present.
            ignored_titles_set (bool): True when the signed-in user's ignored-titles list has at least
                one pattern, whether or not a pattern matches anything. Always
                present.
            first_refresh_done (bool): False from process start until this viewer's first refresh has
                finished, whether it succeeded or failed; true from then on,
                including after later refreshes. Per viewer: another user's
                refresh does not flip it. A client shows a loading state instead
                of empty lists while it is false; a failed first refresh is
                reported through forge health, not by keeping this false. It is
                false again while there are no pull requests to show and a forge's
                first read is still running ("slow" with no `rowsReadAt`), since
                that is not an empty board. It is
                also true when the server started from the snapshot saved by its
                last run: those rows are on the page, and their forge reports
                `reachable: false` with `staleSince` until the first refresh
                succeeds. The same
                on `GET /api/v1/dashboard`, the stream and the MCP `get_dashboard`
                output. Always present. A client of an older server that
                lacks it should treat a missing flag as true (loaded).
            nav_counts (NavCounts): `countsByKind` under older names, kept while an open page still reads
                them. A new client reads `countsByKind`.

                The numbers behind the navigation badges, counted from what the
                board shows by default, so they match each page when it opens. Pull
                requests leave out ignored repos, draft pull requests and hidden pull
                requests whatever `includeDrafts` and `includeHidden` ask for, so the
                badge doesn't jump when a toggle flips. Pull requests are
                split by `kind`
                (release pull requests under `releases`, Dependabot and Renovate
                under `bots`, the rest under `pullRequests`). Always present, with
                zeros when there is nothing. A client hides a page's whole nav item at
                zero total, and a state's number at zero. Every page except Issues also
                carries `running`, `passed` and `cancelled`. The Branches badge isn't here: a
                client counts the rows of `mainBranches`.
            counts_by_kind (CountsByKind): The board's numbers by the data they count, so a client decides where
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
            main_branches (MainBranches): Every default branch the page lists, in no particular order. There is
                no tally: a client counts the rows it holds, so the filter pills and
                the navigation badge always agree with the list.
            generated_at (datetime.datetime): When this snapshot was refreshed, not when it was requested.
            recently_started (bool): True for the first five minutes after the server process started.
                A restart empties the in-memory state and the first full refresh is
                the heaviest moment, so a forge that has not answered yet is
                starting up, not down. A client words its unreachable banner as
                starting up while this is true. Always present.
            read_interval_seconds (int): How often, in seconds, a client should re-read GET
                /api/v1/dashboard. The server's advice, so a client needs no
                interval of its own. The read is cheap and never calls a
                forge; this is not the backend's refresh schedule. It is
                shorter (2) until the viewer's first refresh has finished, so a
                page that is still loading picks the data up soon after it is
                ready, and the normal 30 from then on.
            hidden_drafts (int): How many draft pull requests `pullRequests` leaves out. Always
                present, and `0` when the request set `includeDrafts=true`, so
                a client can render "N hidden" without a special case. Drafts
                in a repo the account ignores aren't counted, since none of
                that repo's pull requests show. The sum of `hiddenDraftsByPage`.
            hidden_drafts_by_page (HiddenDraftCounts): `hiddenDraftsByKind` under older names, kept while an open page still
                reads them. A new client reads `hiddenDraftsByKind`.

                How many draft pull requests the board left out, per page that lists
                them: release pull requests under `releases`, Dependabot and Renovate
                under `bots`, the rest under `pullRequests`, the same split as
                `navCounts`. A page shows its Show drafts button only when its own
                number is above zero, so the button never appears on a page where it
                would reveal nothing. Always present, with zeros when there is nothing
                hidden or the request set `includeDrafts=true`.
            hidden_drafts_by_kind (HiddenDraftsByKind): How many draft pull requests the board left out, by `kind`. Always
                present, with zeros when there is nothing hidden or the request set
                `includeDrafts=true`.
            forges (list[ForgeHealth]):
            pull_requests (list[PullRequest]):
            issues (list[Issue]):
            repos (list[RepoStatus]):
            repo_defaults (RepoDefaults): The value of each per-repo automation control for a repo with no
                choice of its own (PUT /api/v1/repos/defaults).
            page_auto_update (PageAutoUpdate): Which pages keep every pull request up to date
                (PUT /api/v1/pull-requests/auto-update/pages).
            settings_hidden_issue_count (int | Unset): How many open issues the user's own settings
                (`hideDependencyDashboard`
                and `ignoredTitles`) left out of `issues`, so a client can say
                "N hidden by your settings" and link to Settings; it cannot work
                that out, the issues are not sent. Always present once the
                server applies the settings; 0 when none are hidden.
            hidden_pull_requests (int | Unset): How many pull requests the user hid that are still open and not
                expired. Always present, so a client can render "Hidden (N)"
                without a special case. With `includeHidden=true` they are in
                `pullRequests`, marked `hidden`, and this still counts them.
            connected_forges (list[ConnectedForge] | Unset): Every forge the user is connected to, with what it can do, also
                one `forges` has no entry for yet: a webhook or a stored list can
                show a forge's rows before its first full read. A client takes a
                forge's label and `brandMark` from here as well as from `forges`.
                It says nothing about health. Always present on
                GET /api/v1/dashboard; the stream's `board` event leaves it out.
            shared_failure (SharedFailure | Unset): What every forge failing together says about where the fault is
                (Dashboard.sharedFailure). Facts only, read from each forge's `failure` and never from error text.
            webhook_origin_problem (str | Unset): Why the automatic webhook pass creates no hook on any repo: the
                dashboard's public origin (RP_ORIGIN) is not a full URL, is plain
                HTTP, or points at localhost or a private address a forge can't
                reach. One sentence, the same for every repo, so a client shows
                it once and not on each row. Present only while at least one repo
                has no hook and the credential could create one; absent when
                the origin is fine or there is nothing to create.
     """

    queued_actions: list[QueuedAction]
    auto_merged: list[AutoMergedPullRequest]
    open_issue_count: int
    hide_dependency_dashboard: bool
    ignored_titles_set: bool
    first_refresh_done: bool
    nav_counts: NavCounts
    counts_by_kind: CountsByKind
    main_branches: MainBranches
    generated_at: datetime.datetime
    recently_started: bool
    read_interval_seconds: int
    hidden_drafts: int
    hidden_drafts_by_page: HiddenDraftCounts
    hidden_drafts_by_kind: HiddenDraftsByKind
    forges: list[ForgeHealth]
    pull_requests: list[PullRequest]
    issues: list[Issue]
    repos: list[RepoStatus]
    repo_defaults: RepoDefaults
    page_auto_update: PageAutoUpdate
    settings_hidden_issue_count: int | Unset = UNSET
    hidden_pull_requests: int | Unset = UNSET
    connected_forges: list[ConnectedForge] | Unset = UNSET
    shared_failure: SharedFailure | Unset = UNSET
    webhook_origin_problem: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)





    def to_dict(self) -> dict[str, Any]:
        from ..models.auto_merged_pull_request import AutoMergedPullRequest # noqa: PLC0415
        from ..models.connected_forge import ConnectedForge # noqa: PLC0415
        from ..models.counts_by_kind import CountsByKind # noqa: PLC0415
        from ..models.forge_health import ForgeHealth # noqa: PLC0415
        from ..models.hidden_draft_counts import HiddenDraftCounts # noqa: PLC0415
        from ..models.hidden_drafts_by_kind import HiddenDraftsByKind # noqa: PLC0415
        from ..models.issue import Issue # noqa: PLC0415
        from ..models.main_branches import MainBranches # noqa: PLC0415
        from ..models.nav_counts import NavCounts # noqa: PLC0415
        from ..models.page_auto_update import PageAutoUpdate # noqa: PLC0415
        from ..models.pull_request import PullRequest # noqa: PLC0415
        from ..models.queued_action import QueuedAction # noqa: PLC0415
        from ..models.repo_defaults import RepoDefaults # noqa: PLC0415
        from ..models.repo_status import RepoStatus # noqa: PLC0415
        from ..models.shared_failure import SharedFailure # noqa: PLC0415
        queued_actions = []
        for queued_actions_item_data in self.queued_actions:
            queued_actions_item = queued_actions_item_data.to_dict()
            queued_actions.append(queued_actions_item)



        auto_merged = []
        for auto_merged_item_data in self.auto_merged:
            auto_merged_item = auto_merged_item_data.to_dict()
            auto_merged.append(auto_merged_item)



        open_issue_count = self.open_issue_count

        hide_dependency_dashboard = self.hide_dependency_dashboard

        ignored_titles_set = self.ignored_titles_set

        first_refresh_done = self.first_refresh_done

        nav_counts = self.nav_counts.to_dict()

        counts_by_kind = self.counts_by_kind.to_dict()

        main_branches = self.main_branches.to_dict()

        generated_at = self.generated_at.isoformat()

        recently_started = self.recently_started

        read_interval_seconds = self.read_interval_seconds

        hidden_drafts = self.hidden_drafts

        hidden_drafts_by_page = self.hidden_drafts_by_page.to_dict()

        hidden_drafts_by_kind = self.hidden_drafts_by_kind.to_dict()

        forges = []
        for forges_item_data in self.forges:
            forges_item = forges_item_data.to_dict()
            forges.append(forges_item)



        pull_requests = []
        for pull_requests_item_data in self.pull_requests:
            pull_requests_item = pull_requests_item_data.to_dict()
            pull_requests.append(pull_requests_item)



        issues = []
        for issues_item_data in self.issues:
            issues_item = issues_item_data.to_dict()
            issues.append(issues_item)



        repos = []
        for repos_item_data in self.repos:
            repos_item = repos_item_data.to_dict()
            repos.append(repos_item)



        repo_defaults = self.repo_defaults.to_dict()

        page_auto_update = self.page_auto_update.to_dict()

        settings_hidden_issue_count = self.settings_hidden_issue_count

        hidden_pull_requests = self.hidden_pull_requests

        connected_forges: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.connected_forges, Unset):
            connected_forges = []
            for connected_forges_item_data in self.connected_forges:
                connected_forges_item = connected_forges_item_data.to_dict()
                connected_forges.append(connected_forges_item)



        shared_failure: dict[str, Any] | Unset = UNSET
        if not isinstance(self.shared_failure, Unset):
            shared_failure = self.shared_failure.to_dict()

        webhook_origin_problem = self.webhook_origin_problem


        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({
            "queuedActions": queued_actions,
            "autoMerged": auto_merged,
            "openIssueCount": open_issue_count,
            "hideDependencyDashboard": hide_dependency_dashboard,
            "ignoredTitlesSet": ignored_titles_set,
            "firstRefreshDone": first_refresh_done,
            "navCounts": nav_counts,
            "countsByKind": counts_by_kind,
            "mainBranches": main_branches,
            "generatedAt": generated_at,
            "recentlyStarted": recently_started,
            "readIntervalSeconds": read_interval_seconds,
            "hiddenDrafts": hidden_drafts,
            "hiddenDraftsByPage": hidden_drafts_by_page,
            "hiddenDraftsByKind": hidden_drafts_by_kind,
            "forges": forges,
            "pullRequests": pull_requests,
            "issues": issues,
            "repos": repos,
            "repoDefaults": repo_defaults,
            "pageAutoUpdate": page_auto_update,
        })
        if settings_hidden_issue_count is not UNSET:
            field_dict["settingsHiddenIssueCount"] = settings_hidden_issue_count
        if hidden_pull_requests is not UNSET:
            field_dict["hiddenPullRequests"] = hidden_pull_requests
        if connected_forges is not UNSET:
            field_dict["connectedForges"] = connected_forges
        if shared_failure is not UNSET:
            field_dict["sharedFailure"] = shared_failure
        if webhook_origin_problem is not UNSET:
            field_dict["webhookOriginProblem"] = webhook_origin_problem

        return field_dict



    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.auto_merged_pull_request import AutoMergedPullRequest # noqa: PLC0415
        from ..models.connected_forge import ConnectedForge # noqa: PLC0415
        from ..models.counts_by_kind import CountsByKind # noqa: PLC0415
        from ..models.forge_health import ForgeHealth # noqa: PLC0415
        from ..models.hidden_draft_counts import HiddenDraftCounts # noqa: PLC0415
        from ..models.hidden_drafts_by_kind import HiddenDraftsByKind # noqa: PLC0415
        from ..models.issue import Issue # noqa: PLC0415
        from ..models.main_branches import MainBranches # noqa: PLC0415
        from ..models.nav_counts import NavCounts # noqa: PLC0415
        from ..models.page_auto_update import PageAutoUpdate # noqa: PLC0415
        from ..models.pull_request import PullRequest # noqa: PLC0415
        from ..models.queued_action import QueuedAction # noqa: PLC0415
        from ..models.repo_defaults import RepoDefaults # noqa: PLC0415
        from ..models.repo_status import RepoStatus # noqa: PLC0415
        from ..models.shared_failure import SharedFailure # noqa: PLC0415
        d = dict(src_dict)
        queued_actions = []
        _queued_actions = d.pop("queuedActions")
        for queued_actions_item_data in (_queued_actions):
            queued_actions_item = QueuedAction.from_dict(queued_actions_item_data)



            queued_actions.append(queued_actions_item)


        auto_merged = []
        _auto_merged = d.pop("autoMerged")
        for auto_merged_item_data in (_auto_merged):
            auto_merged_item = AutoMergedPullRequest.from_dict(auto_merged_item_data)



            auto_merged.append(auto_merged_item)


        open_issue_count = d.pop("openIssueCount")

        hide_dependency_dashboard = d.pop("hideDependencyDashboard")

        ignored_titles_set = d.pop("ignoredTitlesSet")

        first_refresh_done = d.pop("firstRefreshDone")

        nav_counts = NavCounts.from_dict(d.pop("navCounts"))




        counts_by_kind = CountsByKind.from_dict(d.pop("countsByKind"))




        main_branches = MainBranches.from_dict(d.pop("mainBranches"))




        generated_at = datetime.datetime.fromisoformat(d.pop("generatedAt"))




        recently_started = d.pop("recentlyStarted")

        read_interval_seconds = d.pop("readIntervalSeconds")

        hidden_drafts = d.pop("hiddenDrafts")

        hidden_drafts_by_page = HiddenDraftCounts.from_dict(d.pop("hiddenDraftsByPage"))




        hidden_drafts_by_kind = HiddenDraftsByKind.from_dict(d.pop("hiddenDraftsByKind"))




        forges = []
        _forges = d.pop("forges")
        for forges_item_data in (_forges):
            forges_item = ForgeHealth.from_dict(forges_item_data)



            forges.append(forges_item)


        pull_requests = []
        _pull_requests = d.pop("pullRequests")
        for pull_requests_item_data in (_pull_requests):
            pull_requests_item = PullRequest.from_dict(pull_requests_item_data)



            pull_requests.append(pull_requests_item)


        issues = []
        _issues = d.pop("issues")
        for issues_item_data in (_issues):
            issues_item = Issue.from_dict(issues_item_data)



            issues.append(issues_item)


        repos = []
        _repos = d.pop("repos")
        for repos_item_data in (_repos):
            repos_item = RepoStatus.from_dict(repos_item_data)



            repos.append(repos_item)


        repo_defaults = RepoDefaults.from_dict(d.pop("repoDefaults"))




        page_auto_update = PageAutoUpdate.from_dict(d.pop("pageAutoUpdate"))




        settings_hidden_issue_count = d.pop("settingsHiddenIssueCount", UNSET)

        hidden_pull_requests = d.pop("hiddenPullRequests", UNSET)

        _connected_forges = d.pop("connectedForges", UNSET)
        connected_forges: list[ConnectedForge] | Unset = UNSET
        if _connected_forges is not UNSET:
            connected_forges = []
            for connected_forges_item_data in _connected_forges:
                connected_forges_item = ConnectedForge.from_dict(connected_forges_item_data)



                connected_forges.append(connected_forges_item)


        _shared_failure = d.pop("sharedFailure", UNSET)
        shared_failure: SharedFailure | Unset
        if isinstance(_shared_failure,  Unset):
            shared_failure = UNSET
        else:
            shared_failure = SharedFailure.from_dict(_shared_failure)




        webhook_origin_problem = d.pop("webhookOriginProblem", UNSET)

        dashboard = cls(
            queued_actions=queued_actions,
            auto_merged=auto_merged,
            open_issue_count=open_issue_count,
            hide_dependency_dashboard=hide_dependency_dashboard,
            ignored_titles_set=ignored_titles_set,
            first_refresh_done=first_refresh_done,
            nav_counts=nav_counts,
            counts_by_kind=counts_by_kind,
            main_branches=main_branches,
            generated_at=generated_at,
            recently_started=recently_started,
            read_interval_seconds=read_interval_seconds,
            hidden_drafts=hidden_drafts,
            hidden_drafts_by_page=hidden_drafts_by_page,
            hidden_drafts_by_kind=hidden_drafts_by_kind,
            forges=forges,
            pull_requests=pull_requests,
            issues=issues,
            repos=repos,
            repo_defaults=repo_defaults,
            page_auto_update=page_auto_update,
            settings_hidden_issue_count=settings_hidden_issue_count,
            hidden_pull_requests=hidden_pull_requests,
            connected_forges=connected_forges,
            shared_failure=shared_failure,
            webhook_origin_problem=webhook_origin_problem,
        )


        dashboard.additional_properties = d
        return dashboard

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
