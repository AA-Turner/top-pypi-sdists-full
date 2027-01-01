from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, BinaryIO, TextIO, TYPE_CHECKING, Generator

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

from ..models.forge import Forge
from ..models.main_branch_environments_error import MainBranchEnvironmentsError
from ..models.main_branch_status import MainBranchStatus
from ..models.main_branch_visibility import MainBranchVisibility
from ..types import UNSET, Unset
from typing import cast
import datetime

if TYPE_CHECKING:
  from ..models.advisories import Advisories
  from ..models.approval import Approval
  from ..models.check_counts import CheckCounts
  from ..models.environments import Environments
  from ..models.inactive_schedule import InactiveSchedule
  from ..models.main_branch_commit import MainBranchCommit
  from ..models.main_branch_deployment import MainBranchDeployment
  from ..models.main_branch_release import MainBranchRelease
  from ..models.main_branch_run import MainBranchRun
  from ..models.main_branch_unreleased import MainBranchUnreleased
  from ..models.missed_scheduled_run import MissedScheduledRun
  from ..models.published_package import PublishedPackage
  from ..models.scheduled_failure import ScheduledFailure





T = TypeVar("T", bound="MainBranch")



@_attrs_define
class MainBranch:
    """ One tracked repository and the CI status of its default branch.

        Attributes:
            forge (Forge):
            full_name (str): "owner/repo", matching a Repo.fullName from GET /api/v1/dashboard.
            url (str): The repository's own page on its forge.
            branch (str): The repository's default branch. Empty for a repository the forge reports no default branch for.
            status (MainBranchStatus): The result of the latest pipeline on a default branch's newest
                commit, across all its workflows. "failed" when any job failed,
                "running" when none failed and some are still queued or running,
                "cancelled" when nothing failed and nothing is running but some run
                was cancelled (a newer push or a person stopped it, so nothing broke),
                "awaiting_approval" when GitHub holds the commit's workflow runs until
                a maintainer approves them (they create no check runs, so nothing
                runs), or when a run waits for a deployment review, "unknown" when nothing failed and nothing is running but a
                job
                is in a state the server cannot grade (it is not a pass, and nothing
                says it is still going), "passed" when all finished green, "none" when
                the commit has no pipeline at all (or the repository has no commit
                yet).

                This is the server's answer, and the CI poll and the MCP tools read
                it. The page folds the branch's `runs` into the pill, the counts and
                the failing jobs itself, and draws this field only for a row with no
                `runs` or whose job list was cut short (`jobsTruncated`). A branch
                whose only trouble is a cancelled run reads as cancelled in both.
            commit (MainBranchCommit | None): The newest commit, or null when the forge reported none (an empty repository,
                or no run on Forgejo to name one from).
            failing_jobs (list[str]): The names of the failed jobs (GitHub checks, Forgejo Actions
                jobs), or of the failed workflow when its jobs couldn't be read.
                Always present and empty unless `status` is "failed".
            finished_at (datetime.datetime | None): When the pipeline's last job finished. Null while anything is
                running or waiting, even when `status` is already "failed", or
                when the forge didn't say. On GitHub that includes an unfinished
                Actions run with no check yet, such as one waiting on its
                concurrency group, which `status` and `checks` don't count.
            duration_seconds (int | None): How long the pipeline ran, from its first job starting to its last
                finishing. On GitHub it is the run that finished last, alone, since
                a commit's workflows run on their own schedules and days can pass
                between two of them. Null while anything is running or waiting, or
                when the forge didn't say.
            run_url (str): Where to see the run on the forge: the failed job's page for a
                failed pipeline, else the run's, else the commit's. Falls back to
                the repository's `url`.
            checks (CheckCounts): How many checks are in each state, so a client can say how far a
                pipeline is without opening it. It is on every pull request and on
                every default branch, for a passed, a failed and a running pipeline
                alike. The server tallies them from what it already reads to work out
                the overall state, so they cost no request. Always present, all zero
                when there are no checks.

                `waiting` is a check that has not started: queued, or pending where the
                forge doesn't tell queued from running. A failed pipeline can still have
                checks running or waiting, and says so. A pull request's counts agree
                with its `ci`: one whose `ci` is `pending` has `failed` at 0, and one
                whose `ci` is `success` has nothing running, waiting or failed. On a
                pull request or branch a cancelled run and a run held for approval
                have counts of their own, `cancelled` and `held`, and are never in
                `failed`: a push or a concurrency group superseded a cancelled run, and
                the overall state does not read it as a failure while others still run.
                On a GitHub pull request, a cancelled run is in no count and not in the
                pipeline's list when a later run of the same workflow, started by the
                same event, has a check of the same name that passed, failed or is not
                finished.
                A held run is also said by `awaitingWorkflowApproval`. Every check the
                pipeline lists is in exactly one count, so the counts add up to the
                jobs the pipeline lists, on a pull request and a default branch alike.
                A failed branch can have a `failed` of 0 when a held or cancelled run is what
                failed it. A timed-out or stale check counts as `failed`, a skipped,
                neutral or bare completed one as `passed`, on Forgejo too.

                `unknown` is how many checks are in a state the server cannot grade: a
                status or conclusion the forge added after the server was written. It
                is none of the others, so a check nobody can name is not hidden in a
                count that means something. A pull request or branch whose only odd
                check is unknown is neither failing nor passing: a branch that would
                read `passed` reads `running` while one is present. The server always
                sends it; a client that may talk to an older server reads a missing
                one as zero.

                `skipped` is a newer field and says how many of the `passed` checks
                were skipped. It never exceeds `passed`: it is inside `passed`, not
                beside it, so `passed` still counts every check that needs nothing more
                and the counts still add up to the checks the pipeline lists, on a pull
                request and a default branch alike. The
                server always sends it, which is why it is required; a client that may
                talk to an older server may read a missing one as zero. A neutral or bare
                completed check is passed without being skipped. A client that draws the
                two side by side must subtract `skipped` from `passed` for the passed figure, or a skipped check is
                counted twice, and a pipeline where every passed check was skipped can
                read as skipped.

                `queued` says how many of the `waiting` checks are known not to have
                started. It never exceeds `waiting`: it is inside `waiting`, as
                `skipped` is inside `passed`, so it adds nothing to the total. A
                waiting check outside it may be queued or running, and a required
                check nothing has reported is never in it. On GitHub it counts check
                runs that are queued, pending, waiting or requested, not pending or
                expected commit statuses. On Forgejo it counts the jobs that their own
                status, or their run's, says are waiting or blocked, not a pending
                status from external CI or a job that can't be read.

                On GitHub the counts come from the same rollup as the overall state,
                for a pull request and a branch alike; on Forgejo a pull request counts
                the statuses of the combined commit status, which only say pending, and
                takes the running ones out of the pending count by reading the jobs of
                the commit's runs that are still going. A pending status of a job in a
                run that has failed is no wait: its needs failed, so Forgejo leaves it
                blocked and nothing will start it, and it counts as `notStarted`, not
                `waiting`. A default branch counts the jobs of the workflow runs of the
                newest commit that has one,
                where a running job is `running`, a queued one `waiting`, and a blocked
                one `waiting` unless its run has failed. A run
                whose jobs can't be read counts as one check by its own status. Forgejo
                answers the statuses a page at a time, and when the server can't read
                them all (a page fails, or there are more pages than it will walk) a
                pull request's counts start from zero rather than an undercount of the
                statuses. Jobs of a running run that have no status are still added,
                so the result can be zero or a small partial count. When GitHub's
                rollup of a pull request is of an
                earlier commit than the head (a push still being processed), the counts
                are zero too.

                So the total is not always the number of checks the head has. It can be
                zero or too small while checks exist. It can also grow during a run,
                on both forges, as checks that did not exist yet appear: GitHub's
                rollup says nothing about checks still to be created. Only Forgejo
                flags this, with `checksIncomplete`; GitHub's is always false. A
                client shows the counts as numbers, such as "12 of 44 checks done",
                and doesn't turn them into a percentage or a progress bar that could
                move backwards or sit at zero.
            latest_release (MainBranchRelease | None): The repository's latest published release, for a link to its
                notes. Null when the repository has none, when its only releases
                are drafts or pre-releases. GitHub's comes with the row's own read.
                A Forgejo row's comes from the releases the server keeps for
                GET /api/v1/releases, so it is null until the repository's releases
                have been read once.
            stale_since (datetime.datetime | None): Set when this row is the last known one because its forge, its
                installation or its repository couldn't be read, or the rate limit
                is spent: the time it was last fetched. Null otherwise. The forge's
                `actionLock` covers the forge as a whole. A row can be stale while
                `actionLock` is absent, such as when one installation failed, so its
                absence is not permission to write to a stale row's repository.
            queued_only (bool | Unset): True when the pipeline is only waiting for a runner, whether or not
                some checks have finished: `status` reads "running", no check is running, every check
                that has not finished is known to be queued (`checks.queued` equals
                `checks.waiting`, and is above 0), and none is held for approval or
                ungradable. Passed and skipped checks may sit beside the queued
                ones. False when anything runs or has failed, when a workflow is held for
                approval (`status` reads "awaiting_approval", or `checks.held` is above 0), and when the
                forge does not say which waiting checks are queued, as with a
                pending commit status. It is a fact beside `status`, not a new value of
                it, so `status` reads exactly as before. Always sent; a client that
                may talk to an older server reads a missing one as false.
            runs (list[MainBranchRun] | Unset): What each workflow run attempt on the newest commit did, the
                facts `status`, `failingJobs` and `checks` were worked out from,
                in the order the forge listed them. A client can fold them into
                its own pill. They are the jobs `GET /api/v1/main-branches/checks`
                lists, grouped as the stream's `run` events group them. Present
                for a repository with at least one check. They hold the newest
                run of each workflow on the newest commit: an older run that a
                newer run of the same workflow replaces is left out, as it is
                from `status` and `checks`. On GitHub the checks are grouped by
                the workflow run each belongs to, and only the first 100 of the
                commit's rollup are read besides the newest runs, so a run says
                `jobsTruncated` when the commit has more checks than that.
                Absent for a repository with no check.
            unreleased (MainBranchUnreleased | Unset): The commits on a default branch that aren't in its latest release.
            scheduled_failures (list[ScheduledFailure] | Unset): Each scheduled workflow of the repository whose newest
                finished
                scheduled run failed, ordered by workflow. A later successful
                scheduled run of the same workflow removes its entry; a cancelled
                or skipped one changes nothing. The server learns them from
                workflow run webhooks and, on Forgejo, also from the runs list it
                already reads for the row, so they cost no forge request of their
                own. A GitHub repository with no webhook reports none. Absent when
                there are none.
            missed_schedules (list[MissedScheduledRun] | Unset): Each scheduled workflow of the repository that has stopped
                starting
                runs, ordered by workflow. It goes by the last read of the
                workflow's newest scheduled run, so it costs no forge request of its
                own. One whose newest run by hand since the miss passed is left out.
                Absent when there are none.
            inactive_schedules (list[InactiveSchedule] | Unset): Each scheduled workflow of the repository that GitHub
                turned off
                for inactivity, ordered by workflow. One turned off by hand, or in a
                fork, isn't listed: `state` on GET /api/v1/scheduled-workflows says
                which it is. It goes by the list of workflows the server already
                reads, so it costs no forge request of its own. Absent when there
                are none.
            approval (Approval | Unset): One "Needs you" approval line: the runs of one pull request's or default
                branch's head commit that wait for an approval the linked user can
                give, or, under a branch row's `deploymentApprovals`, one run with a
                deployment waiting for that user. GitHub only. Approve each with POST /api/v1/checks/approve-run,
                sending its `runId` and `headSha`, and the pull request's number for a
                pull request. An approved run leaves the list at once.
            deployment_approvals (list[Approval] | Unset): One "Needs you" line for each run with a waiting deployment the
                linked user can approve, whatever branch or tag started it, newest
                first, each with exactly one run. A run already on `approval` here
                or on a pull request's is left out, so nothing is listed twice.
                Found among the newest 50 deployments, at most 20 runs a
                repository. Needs the Deployments permission and, with a GitHub
                App, a linked account. Absent when there are none, and on Forgejo.
            deployments (list[MainBranchDeployment] | Unset): Where the repository is deployed, one entry per environment,
                failed
                ones first. Absent when there are none, when the read was refused
                and for a Forgejo row. Kept with the row, so reading it costs no
                forge request.
            registry_releases (list[PublishedPackage] | Unset): Releases the dashboard takes to be published to PyPI (type
                `pypi`)
                or Packagist (type `composer`), inferred from a successful
                deployment to an environment named `pypi` or `packagist` of a
                release's tag or commit. It is a guess: the deployment may not have
                published anything. Among the newest 50 deployments and 30 releases.
                Absent when there are none, when the read was refused and for a
                Forgejo row. Read with the deployments, so it costs no forge request.
            environments (Environments | Unset): The deployment environments of one repository. Torn-down ones are left out.
            environments_error (MainBranchEnvironmentsError | Unset): Why `environments` is missing or old. "forbidden"
                means the token or
                the App may not read this repository's deployments. "unreadable"
                means the read failed, and `environments` then holds the last
                answer, when there is one. Absent otherwise.
            advisories (Advisories | Unset): The open dependency advisories on a repository's default branch, read
                from GitHub's Dependabot alerts, or for a Forgejo repository from the
                packages in its lockfiles matched against OSV, when the operator has
                switched that on. Absent from the row when no source reads them for its
                forge. A source that can't
                answer, such as alerts switched off or a token without the
                `security_events` scope, gives `state` "unknown", never a count of
                zero.
            rechecking (bool | Unset): True while `status`, `checks`, `latestRelease` or `advisories` were
                read before a check, release or advisory delivery the server trusts
                said they moved, and the branch is being read again. On Forgejo,
                which sends no delivery per check, a proven Actions run delivery
                sets it too. Those values are not guessed from the delivery; a client
                shouldn't present them as final. A fact only; the client decides
                how to say it. Left out when false, and ends when the read arrives
                or five minutes after the first delivery.
            visibility (MainBranchVisibility | Unset): The repository's visibility, as Repo.visibility states it. Absent
                when the forge's read didn't say.
            stars (int | Unset): How many people have starred the repository. Absent when none
                have. GitHub tells the server of a new or removed star as it
                happens. Forgejo sends nothing for one, so there it changes when
                the repository is next read. Nothing counts it as work.
            forks (int | Unset): How many times the repository has been forked. Absent when it never
                has. Both forges tell the server of a fork as it happens. Nothing
                counts it as work.
     """

    forge: Forge
    full_name: str
    url: str
    branch: str
    status: MainBranchStatus
    commit: MainBranchCommit | None
    failing_jobs: list[str]
    finished_at: datetime.datetime | None
    duration_seconds: int | None
    run_url: str
    checks: CheckCounts
    latest_release: MainBranchRelease | None
    stale_since: datetime.datetime | None
    queued_only: bool | Unset = UNSET
    runs: list[MainBranchRun] | Unset = UNSET
    unreleased: MainBranchUnreleased | Unset = UNSET
    scheduled_failures: list[ScheduledFailure] | Unset = UNSET
    missed_schedules: list[MissedScheduledRun] | Unset = UNSET
    inactive_schedules: list[InactiveSchedule] | Unset = UNSET
    approval: Approval | Unset = UNSET
    deployment_approvals: list[Approval] | Unset = UNSET
    deployments: list[MainBranchDeployment] | Unset = UNSET
    registry_releases: list[PublishedPackage] | Unset = UNSET
    environments: Environments | Unset = UNSET
    environments_error: MainBranchEnvironmentsError | Unset = UNSET
    advisories: Advisories | Unset = UNSET
    rechecking: bool | Unset = UNSET
    visibility: MainBranchVisibility | Unset = UNSET
    stars: int | Unset = UNSET
    forks: int | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)





    def to_dict(self) -> dict[str, Any]:
        from ..models.advisories import Advisories # noqa: PLC0415
        from ..models.approval import Approval # noqa: PLC0415
        from ..models.check_counts import CheckCounts # noqa: PLC0415
        from ..models.environments import Environments # noqa: PLC0415
        from ..models.inactive_schedule import InactiveSchedule # noqa: PLC0415
        from ..models.main_branch_commit import MainBranchCommit # noqa: PLC0415
        from ..models.main_branch_deployment import MainBranchDeployment # noqa: PLC0415
        from ..models.main_branch_release import MainBranchRelease # noqa: PLC0415
        from ..models.main_branch_run import MainBranchRun # noqa: PLC0415
        from ..models.main_branch_unreleased import MainBranchUnreleased # noqa: PLC0415
        from ..models.missed_scheduled_run import MissedScheduledRun # noqa: PLC0415
        from ..models.published_package import PublishedPackage # noqa: PLC0415
        from ..models.scheduled_failure import ScheduledFailure # noqa: PLC0415
        forge = self.forge.value

        full_name = self.full_name

        url = self.url

        branch = self.branch

        status = self.status.value

        commit: dict[str, Any] | None
        if isinstance(self.commit, MainBranchCommit):
            commit = self.commit.to_dict()
        else:
            commit = self.commit

        failing_jobs = self.failing_jobs



        finished_at: None | str
        if isinstance(self.finished_at, datetime.datetime):
            finished_at = self.finished_at.isoformat()
        else:
            finished_at = self.finished_at

        duration_seconds: int | None
        duration_seconds = self.duration_seconds

        run_url = self.run_url

        checks = self.checks.to_dict()

        latest_release: dict[str, Any] | None
        if isinstance(self.latest_release, MainBranchRelease):
            latest_release = self.latest_release.to_dict()
        else:
            latest_release = self.latest_release

        stale_since: None | str
        if isinstance(self.stale_since, datetime.datetime):
            stale_since = self.stale_since.isoformat()
        else:
            stale_since = self.stale_since

        queued_only = self.queued_only

        runs: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.runs, Unset):
            runs = []
            for runs_item_data in self.runs:
                runs_item = runs_item_data.to_dict()
                runs.append(runs_item)



        unreleased: dict[str, Any] | Unset = UNSET
        if not isinstance(self.unreleased, Unset):
            unreleased = self.unreleased.to_dict()

        scheduled_failures: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.scheduled_failures, Unset):
            scheduled_failures = []
            for scheduled_failures_item_data in self.scheduled_failures:
                scheduled_failures_item = scheduled_failures_item_data.to_dict()
                scheduled_failures.append(scheduled_failures_item)



        missed_schedules: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.missed_schedules, Unset):
            missed_schedules = []
            for missed_schedules_item_data in self.missed_schedules:
                missed_schedules_item = missed_schedules_item_data.to_dict()
                missed_schedules.append(missed_schedules_item)



        inactive_schedules: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.inactive_schedules, Unset):
            inactive_schedules = []
            for inactive_schedules_item_data in self.inactive_schedules:
                inactive_schedules_item = inactive_schedules_item_data.to_dict()
                inactive_schedules.append(inactive_schedules_item)



        approval: dict[str, Any] | Unset = UNSET
        if not isinstance(self.approval, Unset):
            approval = self.approval.to_dict()

        deployment_approvals: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.deployment_approvals, Unset):
            deployment_approvals = []
            for deployment_approvals_item_data in self.deployment_approvals:
                deployment_approvals_item = deployment_approvals_item_data.to_dict()
                deployment_approvals.append(deployment_approvals_item)



        deployments: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.deployments, Unset):
            deployments = []
            for deployments_item_data in self.deployments:
                deployments_item = deployments_item_data.to_dict()
                deployments.append(deployments_item)



        registry_releases: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.registry_releases, Unset):
            registry_releases = []
            for registry_releases_item_data in self.registry_releases:
                registry_releases_item = registry_releases_item_data.to_dict()
                registry_releases.append(registry_releases_item)



        environments: dict[str, Any] | Unset = UNSET
        if not isinstance(self.environments, Unset):
            environments = self.environments.to_dict()

        environments_error: str | Unset = UNSET
        if not isinstance(self.environments_error, Unset):
            environments_error = self.environments_error.value


        advisories: dict[str, Any] | Unset = UNSET
        if not isinstance(self.advisories, Unset):
            advisories = self.advisories.to_dict()

        rechecking = self.rechecking

        visibility: str | Unset = UNSET
        if not isinstance(self.visibility, Unset):
            visibility = self.visibility.value


        stars = self.stars

        forks = self.forks


        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({
            "forge": forge,
            "fullName": full_name,
            "url": url,
            "branch": branch,
            "status": status,
            "commit": commit,
            "failingJobs": failing_jobs,
            "finishedAt": finished_at,
            "durationSeconds": duration_seconds,
            "runUrl": run_url,
            "checks": checks,
            "latestRelease": latest_release,
            "staleSince": stale_since,
        })
        if queued_only is not UNSET:
            field_dict["queuedOnly"] = queued_only
        if runs is not UNSET:
            field_dict["runs"] = runs
        if unreleased is not UNSET:
            field_dict["unreleased"] = unreleased
        if scheduled_failures is not UNSET:
            field_dict["scheduledFailures"] = scheduled_failures
        if missed_schedules is not UNSET:
            field_dict["missedSchedules"] = missed_schedules
        if inactive_schedules is not UNSET:
            field_dict["inactiveSchedules"] = inactive_schedules
        if approval is not UNSET:
            field_dict["approval"] = approval
        if deployment_approvals is not UNSET:
            field_dict["deploymentApprovals"] = deployment_approvals
        if deployments is not UNSET:
            field_dict["deployments"] = deployments
        if registry_releases is not UNSET:
            field_dict["registryReleases"] = registry_releases
        if environments is not UNSET:
            field_dict["environments"] = environments
        if environments_error is not UNSET:
            field_dict["environmentsError"] = environments_error
        if advisories is not UNSET:
            field_dict["advisories"] = advisories
        if rechecking is not UNSET:
            field_dict["rechecking"] = rechecking
        if visibility is not UNSET:
            field_dict["visibility"] = visibility
        if stars is not UNSET:
            field_dict["stars"] = stars
        if forks is not UNSET:
            field_dict["forks"] = forks

        return field_dict



    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.advisories import Advisories # noqa: PLC0415
        from ..models.approval import Approval # noqa: PLC0415
        from ..models.check_counts import CheckCounts # noqa: PLC0415
        from ..models.environments import Environments # noqa: PLC0415
        from ..models.inactive_schedule import InactiveSchedule # noqa: PLC0415
        from ..models.main_branch_commit import MainBranchCommit # noqa: PLC0415
        from ..models.main_branch_deployment import MainBranchDeployment # noqa: PLC0415
        from ..models.main_branch_release import MainBranchRelease # noqa: PLC0415
        from ..models.main_branch_run import MainBranchRun # noqa: PLC0415
        from ..models.main_branch_unreleased import MainBranchUnreleased # noqa: PLC0415
        from ..models.missed_scheduled_run import MissedScheduledRun # noqa: PLC0415
        from ..models.published_package import PublishedPackage # noqa: PLC0415
        from ..models.scheduled_failure import ScheduledFailure # noqa: PLC0415
        d = dict(src_dict)
        forge = Forge(d.pop("forge"))




        full_name = d.pop("fullName")

        url = d.pop("url")

        branch = d.pop("branch")

        status = MainBranchStatus(d.pop("status"))




        def _parse_commit(data: object) -> MainBranchCommit | None:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                commit_type_0 = MainBranchCommit.from_dict(data)



                return commit_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(MainBranchCommit | None, data)

        commit = _parse_commit(d.pop("commit"))


        failing_jobs = cast(list[str], d.pop("failingJobs"))


        def _parse_finished_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                finished_at_type_0 = datetime.datetime.fromisoformat(data)



                return finished_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        finished_at = _parse_finished_at(d.pop("finishedAt"))


        def _parse_duration_seconds(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        duration_seconds = _parse_duration_seconds(d.pop("durationSeconds"))


        run_url = d.pop("runUrl")

        checks = CheckCounts.from_dict(d.pop("checks"))




        def _parse_latest_release(data: object) -> MainBranchRelease | None:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                latest_release_type_0 = MainBranchRelease.from_dict(data)



                return latest_release_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(MainBranchRelease | None, data)

        latest_release = _parse_latest_release(d.pop("latestRelease"))


        def _parse_stale_since(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                stale_since_type_0 = datetime.datetime.fromisoformat(data)



                return stale_since_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        stale_since = _parse_stale_since(d.pop("staleSince"))


        queued_only = d.pop("queuedOnly", UNSET)

        _runs = d.pop("runs", UNSET)
        runs: list[MainBranchRun] | Unset = UNSET
        if _runs is not UNSET:
            runs = []
            for runs_item_data in _runs:
                runs_item = MainBranchRun.from_dict(runs_item_data)



                runs.append(runs_item)


        _unreleased = d.pop("unreleased", UNSET)
        unreleased: MainBranchUnreleased | Unset
        if isinstance(_unreleased,  Unset):
            unreleased = UNSET
        else:
            unreleased = MainBranchUnreleased.from_dict(_unreleased)




        _scheduled_failures = d.pop("scheduledFailures", UNSET)
        scheduled_failures: list[ScheduledFailure] | Unset = UNSET
        if _scheduled_failures is not UNSET:
            scheduled_failures = []
            for scheduled_failures_item_data in _scheduled_failures:
                scheduled_failures_item = ScheduledFailure.from_dict(scheduled_failures_item_data)



                scheduled_failures.append(scheduled_failures_item)


        _missed_schedules = d.pop("missedSchedules", UNSET)
        missed_schedules: list[MissedScheduledRun] | Unset = UNSET
        if _missed_schedules is not UNSET:
            missed_schedules = []
            for missed_schedules_item_data in _missed_schedules:
                missed_schedules_item = MissedScheduledRun.from_dict(missed_schedules_item_data)



                missed_schedules.append(missed_schedules_item)


        _inactive_schedules = d.pop("inactiveSchedules", UNSET)
        inactive_schedules: list[InactiveSchedule] | Unset = UNSET
        if _inactive_schedules is not UNSET:
            inactive_schedules = []
            for inactive_schedules_item_data in _inactive_schedules:
                inactive_schedules_item = InactiveSchedule.from_dict(inactive_schedules_item_data)



                inactive_schedules.append(inactive_schedules_item)


        _approval = d.pop("approval", UNSET)
        approval: Approval | Unset
        if isinstance(_approval,  Unset):
            approval = UNSET
        else:
            approval = Approval.from_dict(_approval)




        _deployment_approvals = d.pop("deploymentApprovals", UNSET)
        deployment_approvals: list[Approval] | Unset = UNSET
        if _deployment_approvals is not UNSET:
            deployment_approvals = []
            for deployment_approvals_item_data in _deployment_approvals:
                deployment_approvals_item = Approval.from_dict(deployment_approvals_item_data)



                deployment_approvals.append(deployment_approvals_item)


        _deployments = d.pop("deployments", UNSET)
        deployments: list[MainBranchDeployment] | Unset = UNSET
        if _deployments is not UNSET:
            deployments = []
            for deployments_item_data in _deployments:
                deployments_item = MainBranchDeployment.from_dict(deployments_item_data)



                deployments.append(deployments_item)


        _registry_releases = d.pop("registryReleases", UNSET)
        registry_releases: list[PublishedPackage] | Unset = UNSET
        if _registry_releases is not UNSET:
            registry_releases = []
            for registry_releases_item_data in _registry_releases:
                registry_releases_item = PublishedPackage.from_dict(registry_releases_item_data)



                registry_releases.append(registry_releases_item)


        _environments = d.pop("environments", UNSET)
        environments: Environments | Unset
        if isinstance(_environments,  Unset):
            environments = UNSET
        else:
            environments = Environments.from_dict(_environments)




        _environments_error = d.pop("environmentsError", UNSET)
        environments_error: MainBranchEnvironmentsError | Unset
        if isinstance(_environments_error,  Unset):
            environments_error = UNSET
        else:
            environments_error = MainBranchEnvironmentsError(_environments_error)




        _advisories = d.pop("advisories", UNSET)
        advisories: Advisories | Unset
        if isinstance(_advisories,  Unset):
            advisories = UNSET
        else:
            advisories = Advisories.from_dict(_advisories)




        rechecking = d.pop("rechecking", UNSET)

        _visibility = d.pop("visibility", UNSET)
        visibility: MainBranchVisibility | Unset
        if isinstance(_visibility,  Unset):
            visibility = UNSET
        else:
            visibility = MainBranchVisibility(_visibility)




        stars = d.pop("stars", UNSET)

        forks = d.pop("forks", UNSET)

        main_branch = cls(
            forge=forge,
            full_name=full_name,
            url=url,
            branch=branch,
            status=status,
            commit=commit,
            failing_jobs=failing_jobs,
            finished_at=finished_at,
            duration_seconds=duration_seconds,
            run_url=run_url,
            checks=checks,
            latest_release=latest_release,
            stale_since=stale_since,
            queued_only=queued_only,
            runs=runs,
            unreleased=unreleased,
            scheduled_failures=scheduled_failures,
            missed_schedules=missed_schedules,
            inactive_schedules=inactive_schedules,
            approval=approval,
            deployment_approvals=deployment_approvals,
            deployments=deployments,
            registry_releases=registry_releases,
            environments=environments,
            environments_error=environments_error,
            advisories=advisories,
            rechecking=rechecking,
            visibility=visibility,
            stars=stars,
            forks=forks,
        )


        main_branch.additional_properties = d
        return main_branch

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
