from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, BinaryIO, TextIO, TYPE_CHECKING, Generator

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

from ..models.check_log_availability import CheckLogAvailability
from ..models.check_status import CheckStatus
from ..models.check_waiting_for import CheckWaitingFor
from ..types import UNSET, Unset
from typing import cast
import datetime






T = TypeVar("T", bound="Check")



@_attrs_define
class Check:
    """ One job/check run against a pull request's head commit.

        Attributes:
            name (str):
            status (CheckStatus): How far one job has got, as a fact. The page works out what to show
                from it and `conclusion`.

                "unknown" is a status the forge sent that the server cannot grade, a
                word added after the server was written. It is not queued and has not
                failed, and the page shows it as unknown.

                "waiting" is something a person has to approve before it starts. It is
                a GitHub workflow run held until a maintainer approves it, which has no
                jobs yet and no `jobId`, or a job waiting for a deployment review,
                which has one. Neither is queued or has failed, and `url` is its page.
                A job of a run with no review waiting, only a wait timer, stays
                "queued". GitHub doesn't say which job waits for which, so in a run
                with a review waiting, a job on a wait timer reads "waiting" too. A
                check run that finishes as `action_required` is the other shape of the same wait: it
                is "completed" with that conclusion. The page treats them alike.
            url (str): That job's own page on the forge that ran it — never the pull request's own page.
            conclusion (str | Unset): How a finished job ended, in the forge's own word. Sent only when
                `status` is "completed". It is not folded onto a fixed set: GitHub
                sends its check run conclusion as it is (`success`, `failure`,
                `neutral`, `cancelled`, `skipped`, `timed_out`, `action_required`,
                `stale`, `startup_failure`) and Forgejo sends the terminal status of
                the job (`success`, `failure`, `cancelled`, `skipped`). A legacy
                commit status, which has no conclusion, is sent as `success` or
                `failure`. A client decides what each word means and what to do
                with one it doesn't know: the page shows it as unknown, not as a
                failure.

                `startup_failure` is a workflow run that never started. It has no
                jobs, so the check carries the workflow's name, `url` is the run's
                page, and there is no `jobId`.

                `action_required` means the job needs someone's approval, and `url`
                is where to give it. The page shows it as waiting for approval,
                the same as a held run whose `status` is "waiting".
            reported_status (str | Unset): The forge's own word for the job's status, sent only when `status`
                is "unknown", so a client can name what it cannot grade. Absent
                for every other status. A finished job's own word is its
                `conclusion`.
            waiting_for (CheckWaitingFor | Unset): Why a queued Forgejo job has not started: `jobs` when it waits on
                earlier jobs it needs (Forgejo's `blocked`), `runner` when it is
                ready and waits for a runner to pick it up (`waiting`). The page
                words it. Absent for GitHub, for a job that is not queued, and
                for a blocked job in a run that has failed, which will never
                start.
            job_id (int | Unset): The Actions job (or check run) id to pass to GET /api/v1/checks/log.
                Absent for a legacy commit status and for a workflow held for
                approval, which have no output to read.
            run_id (int | Unset): The Actions workflow run this job belongs to, to pass to
                `POST /api/v1/checks/cancel-run`. Present on every Actions job,
                finished or not; only a job that is queued or running has
                anything left to cancel, which a client reads from `status`. A
                third-party check and a legacy commit status have none. A GitHub
                workflow held for approval has one and no `jobId`, to pass to
                `POST /api/v1/checks/approve-run`.

                A Forgejo run whose jobs couldn't be read is listed as one check
                named for the run, with a `runId` and no `jobId`. A client treats
                a check with a `runId` and no `jobId` as the run itself, not as a
                job of it, and doesn't list its name among the run's jobs.
            approvable (bool | Unset): Present and true when the check is a held run, or a job waiting for
                a deployment review, that `POST /api/v1/checks/approve-run` can
                approve. With a `jobId` it is a deployment. A client decides
                on this, not on the forge.
            head_sha (str | Unset): The commit an `approvable` check's run is for, which can be older
                than the row's. Send it back as `expectedHeadSha`. Absent on every
                other check.
            head_owner (str | Unset): The owner of the repository that commit is in, a fork's owner for
                a fork's run, so a client can compare `base...headOwner:headSha`.
                Absent on every other check.
            run_name (str | Unset): The name of that workflow run, for a client to say which run a
                cancel stops. Present with `runId`; on GitHub it can be absent
                when the lookup of the commit's runs failed or didn't list the run.
            run_number (int | Unset): The forge's own number for that run, the one in the run's page
                address. It tells two runs of one workflow apart. Present with
                `runId` when the forge says it; on GitHub it can be absent when
                the lookup of the commit's runs failed or didn't list the run.
            workflow (str | Unset): The workflow the check belongs to, for a client to tell two checks
                of one name apart. GitHub sends the workflow's name; Forgejo sends
                its file without the extension ("ci" for ci.yaml). Unlike
                `runName`, it is never a run's own title. Absent for a check with
                no workflow (another app's check, a commit status, a required
                check nothing reported), and when the forge didn't say.
            required (bool | Unset): Whether the base branch's protection makes this check block the
                merge (GitHub required status checks and rulesets, Forgejo
                `status_check_contexts`). Absent when the forge can't tell — a
                token that can't read protection, or a check that can't be
                mapped to a protection entry. Absent is not the same as false.
            started_at (datetime.datetime | Unset): When the forge says the job started. Absent until it has, and when
                the forge doesn't say. A client works out how long a job ran from
                this and `completedAt`.
            completed_at (datetime.datetime | Unset): When the forge says the job finished. Absent while it runs, and
                when the forge doesn't say.
            run_attempt (int | Unset): Which attempt of its workflow run the job belongs to, on a forge
                that numbers attempts per run. GitHub does, and keeps a run's id
                when it is retried, so this is what tells a retry's output from
                the first attempt's. Jobs are grouped into runs by it, and a later
                attempt replaces an earlier one. Absent on Forgejo (see
                jobAttempt), and on GitHub for a check that isn't an Actions job
                and when neither the job's page address nor the lookup of the
                commit's runs gives one.
            job_attempt (int | Unset): Which attempt of this job alone it is, on a forge that numbers
                attempts per job. Forgejo does: a rerun bumps only the job asked
                for and those that need it, and keeps their ids and pages, so this
                is what tells a rerun's output from the first attempt's. It says
                nothing about the run: jobs of one run can differ, and none
                replaces another. Absent on other forges.
            failed_step (str | Unset): The name of the step of a failed job that broke. Absent when
                the check isn't a job the token can read (a third-party check,
                a forge with no step data, a token without access).
            excerpt (str | Unset): Part of the failed job's log as plain text: up to 20 lines, with
                per-line timestamps and colour codes removed, at most 2,000
                characters. They lead up to the runner's last error line before
                post-job cleanup (or its last one anywhere, if only the cleanup
                failed), with the rest of a multi-line error after it; with no
                error line they end where cleanup starts. Never markup, and a
                client must render it as text.
                Whatever the forge already masks stays masked. Absent when the
                log can't be read or has expired. GitHub fills it for at most
                the first five failed jobs of a list, in the list's order.
                Forgejo never fills it in a list, since that would read a log
                while the list is built: ask for it through
                GET /api/v1/checks/log with `excerpt=true`. The whole output is read
                through GET /api/v1/checks/log.
            log_available (CheckLogAvailability | Unset): Whether a check's log can be read now. "available" is a log the
                forge
                serves for it. "unavailable" is one it doesn't: the check has no job to
                read (a legacy commit status, a workflow held for approval), hasn't
                started, was skipped, or runs on a forge that serves a log only once
                the job finishes. "unknown" is the server not knowing, and must never
                be shown as "unavailable". A newer field, so a client treats a missing
                one as "unknown".
            excerpt_url (str | Unset): Where to read a failed job's excerpt from, as a path on this API
                (GET /api/v1/checks/log with `excerpt=true`, its parameters already
                filled in). Present only for a failed or timed-out job whose list
                doesn't carry the `excerpt` itself, so a client asks for it without
                choosing by forge. Absent otherwise, which means there is nothing
                to ask for, not that the excerpt is missing. A newer field, so a
                client treats a missing one as absent.
            not_reported (bool | Unset): Set on a required check the base branch names that nothing on the
                head commit has reported: no job, no status. It is not a job. Its
                `status` is "queued", `url` is empty, `required` is true, and it is
                in none of a pull request's counts. Absent otherwise. GitHub only.
     """

    name: str
    status: CheckStatus
    url: str
    conclusion: str | Unset = UNSET
    reported_status: str | Unset = UNSET
    waiting_for: CheckWaitingFor | Unset = UNSET
    job_id: int | Unset = UNSET
    run_id: int | Unset = UNSET
    approvable: bool | Unset = UNSET
    head_sha: str | Unset = UNSET
    head_owner: str | Unset = UNSET
    run_name: str | Unset = UNSET
    run_number: int | Unset = UNSET
    workflow: str | Unset = UNSET
    required: bool | Unset = UNSET
    started_at: datetime.datetime | Unset = UNSET
    completed_at: datetime.datetime | Unset = UNSET
    run_attempt: int | Unset = UNSET
    job_attempt: int | Unset = UNSET
    failed_step: str | Unset = UNSET
    excerpt: str | Unset = UNSET
    log_available: CheckLogAvailability | Unset = UNSET
    excerpt_url: str | Unset = UNSET
    not_reported: bool | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)





    def to_dict(self) -> dict[str, Any]:
        name = self.name

        status = self.status.value

        url = self.url

        conclusion = self.conclusion

        reported_status = self.reported_status

        waiting_for: str | Unset = UNSET
        if not isinstance(self.waiting_for, Unset):
            waiting_for = self.waiting_for.value


        job_id = self.job_id

        run_id = self.run_id

        approvable = self.approvable

        head_sha = self.head_sha

        head_owner = self.head_owner

        run_name = self.run_name

        run_number = self.run_number

        workflow = self.workflow

        required = self.required

        started_at: str | Unset = UNSET
        if not isinstance(self.started_at, Unset):
            started_at = self.started_at.isoformat()

        completed_at: str | Unset = UNSET
        if not isinstance(self.completed_at, Unset):
            completed_at = self.completed_at.isoformat()

        run_attempt = self.run_attempt

        job_attempt = self.job_attempt

        failed_step = self.failed_step

        excerpt = self.excerpt

        log_available: str | Unset = UNSET
        if not isinstance(self.log_available, Unset):
            log_available = self.log_available.value


        excerpt_url = self.excerpt_url

        not_reported = self.not_reported


        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({
            "name": name,
            "status": status,
            "url": url,
        })
        if conclusion is not UNSET:
            field_dict["conclusion"] = conclusion
        if reported_status is not UNSET:
            field_dict["reportedStatus"] = reported_status
        if waiting_for is not UNSET:
            field_dict["waitingFor"] = waiting_for
        if job_id is not UNSET:
            field_dict["jobId"] = job_id
        if run_id is not UNSET:
            field_dict["runId"] = run_id
        if approvable is not UNSET:
            field_dict["approvable"] = approvable
        if head_sha is not UNSET:
            field_dict["headSha"] = head_sha
        if head_owner is not UNSET:
            field_dict["headOwner"] = head_owner
        if run_name is not UNSET:
            field_dict["runName"] = run_name
        if run_number is not UNSET:
            field_dict["runNumber"] = run_number
        if workflow is not UNSET:
            field_dict["workflow"] = workflow
        if required is not UNSET:
            field_dict["required"] = required
        if started_at is not UNSET:
            field_dict["startedAt"] = started_at
        if completed_at is not UNSET:
            field_dict["completedAt"] = completed_at
        if run_attempt is not UNSET:
            field_dict["runAttempt"] = run_attempt
        if job_attempt is not UNSET:
            field_dict["jobAttempt"] = job_attempt
        if failed_step is not UNSET:
            field_dict["failedStep"] = failed_step
        if excerpt is not UNSET:
            field_dict["excerpt"] = excerpt
        if log_available is not UNSET:
            field_dict["logAvailable"] = log_available
        if excerpt_url is not UNSET:
            field_dict["excerptUrl"] = excerpt_url
        if not_reported is not UNSET:
            field_dict["notReported"] = not_reported

        return field_dict



    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        name = d.pop("name")

        status = CheckStatus(d.pop("status"))




        url = d.pop("url")

        conclusion = d.pop("conclusion", UNSET)

        reported_status = d.pop("reportedStatus", UNSET)

        _waiting_for = d.pop("waitingFor", UNSET)
        waiting_for: CheckWaitingFor | Unset
        if isinstance(_waiting_for,  Unset):
            waiting_for = UNSET
        else:
            waiting_for = CheckWaitingFor(_waiting_for)




        job_id = d.pop("jobId", UNSET)

        run_id = d.pop("runId", UNSET)

        approvable = d.pop("approvable", UNSET)

        head_sha = d.pop("headSha", UNSET)

        head_owner = d.pop("headOwner", UNSET)

        run_name = d.pop("runName", UNSET)

        run_number = d.pop("runNumber", UNSET)

        workflow = d.pop("workflow", UNSET)

        required = d.pop("required", UNSET)

        _started_at = d.pop("startedAt", UNSET)
        started_at: datetime.datetime | Unset
        if isinstance(_started_at,  Unset):
            started_at = UNSET
        else:
            started_at = datetime.datetime.fromisoformat(_started_at)




        _completed_at = d.pop("completedAt", UNSET)
        completed_at: datetime.datetime | Unset
        if isinstance(_completed_at,  Unset):
            completed_at = UNSET
        else:
            completed_at = datetime.datetime.fromisoformat(_completed_at)




        run_attempt = d.pop("runAttempt", UNSET)

        job_attempt = d.pop("jobAttempt", UNSET)

        failed_step = d.pop("failedStep", UNSET)

        excerpt = d.pop("excerpt", UNSET)

        _log_available = d.pop("logAvailable", UNSET)
        log_available: CheckLogAvailability | Unset
        if isinstance(_log_available,  Unset):
            log_available = UNSET
        else:
            log_available = CheckLogAvailability(_log_available)




        excerpt_url = d.pop("excerptUrl", UNSET)

        not_reported = d.pop("notReported", UNSET)

        check = cls(
            name=name,
            status=status,
            url=url,
            conclusion=conclusion,
            reported_status=reported_status,
            waiting_for=waiting_for,
            job_id=job_id,
            run_id=run_id,
            approvable=approvable,
            head_sha=head_sha,
            head_owner=head_owner,
            run_name=run_name,
            run_number=run_number,
            workflow=workflow,
            required=required,
            started_at=started_at,
            completed_at=completed_at,
            run_attempt=run_attempt,
            job_attempt=job_attempt,
            failed_step=failed_step,
            excerpt=excerpt,
            log_available=log_available,
            excerpt_url=excerpt_url,
            not_reported=not_reported,
        )


        check.additional_properties = d
        return check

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
