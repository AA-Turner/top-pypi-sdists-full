from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, BinaryIO, TextIO, TYPE_CHECKING, Generator

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

from ..models.ci_status import CIStatus
from ..models.forge import Forge
from ..types import UNSET, Unset
from typing import cast

if TYPE_CHECKING:
  from ..models.check_counts import CheckCounts





T = TypeVar("T", bound="LinkedPullRequest")



@_attrs_define
class LinkedPullRequest:
    """ One open pull request that relates to an issue: it will close it when it
    merges, or it references it, or it mentions it. The relation is named
    where the pull request is listed against the issue.

        Attributes:
            forge (Forge):
            repo (str): The pull request's repository as `owner/name`, which is not always the issue's own.
            number (int):
            draft (bool): True while the pull request is a draft. Otherwise it is open.
            page_url (str): The address on this dashboard that opens the page listing the pull
                request, with its pop-up open: `/pull-requests.html`, `/releases.html`
                or `/bots.html`, whichever page lists that kind of pull request, then
                `?pr=` and `forge/owner/name/number`. A relative address.
            ci (CIStatus): The combined result across every check reported against the pull
                request's head commit. "none" means neither forge reported any
                check at all, not that one failed.

                This is the server's answer, and the server's rules read it: what a
                pull request may do, auto-merge, the quick filters, the navigation
                counts and the CI poll. The page draws it for a row it has no job
                facts for. For a row it has them for (the rows in view on the live
                stream), the page folds the jobs itself, so the pill it draws can
                differ from this field until the next refresh. A run that was only
                cancelled reads as cancelled in that fold. GitHub says `cancelled`
                here too when cancelled runs are the only reason its rollup reads
                failed (no failed check, no held run, nothing running). Forgejo's does
                when every failure status is a cancelled Actions job and nothing
                waits, and never says `success` while it counts a cancelled job.
                `cancelled` is not failing (the failing filter and the failed counts
                leave it out) and not a pass (merge rules that want a pass still
                wait).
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
            awaiting_workflow_approval (bool): The same flag as on the pull request itself: true when GitHub is
                holding a workflow run on the head commit until someone approves
                it. A client says "waiting for approval" rather than "check
                failed" while it is true and `failingCi` is not. Always present;
                false on Forgejo.
            checks_incomplete (bool): The same flag as on the pull request itself: true while the forge
                has not yet listed every check of the head commit, so `checks`
                counts some of them. A fact only; the client decides how to say it.
                Always present, and false when the list is complete or the forge
                can't tell.
            title (str | Unset): The pull request's title, so a client can show it on hover. Text,
                never markup. Left out when empty.
            queued_only (bool | Unset): The same fact as `PullRequest.queuedOnly`, so a pill can say a
                pipeline waits for a runner without opening the pull request: true
                when `ci` reads `pending`, no check runs, and every unfinished
                check is known to be queued, whether or not some have finished.
                False when anything runs or has failed, when a run
                is held for approval, and when the forge does not say which waits
                are queued. `ci` is unchanged beside it. Always sent; a client that
                may talk to an older server reads a missing one as false.
            failing_ci (bool | Unset): The same fact as `PullRequest.failingCi`: true when `ci` reads
                `failure` and the cause isn't only a run held for approval. A
                client says the failure rather than "waiting for approval" while it
                is true, even with `awaitingWorkflowApproval` also true. Always
                sent; a client that may talk to an older server, which can't say,
                keeps showing the held run.
     """

    forge: Forge
    repo: str
    number: int
    draft: bool
    page_url: str
    ci: CIStatus
    checks: CheckCounts
    awaiting_workflow_approval: bool
    checks_incomplete: bool
    title: str | Unset = UNSET
    queued_only: bool | Unset = UNSET
    failing_ci: bool | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)





    def to_dict(self) -> dict[str, Any]:
        from ..models.check_counts import CheckCounts # noqa: PLC0415
        forge = self.forge.value

        repo = self.repo

        number = self.number

        draft = self.draft

        page_url = self.page_url

        ci = self.ci.value

        checks = self.checks.to_dict()

        awaiting_workflow_approval = self.awaiting_workflow_approval

        checks_incomplete = self.checks_incomplete

        title = self.title

        queued_only = self.queued_only

        failing_ci = self.failing_ci


        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({
            "forge": forge,
            "repo": repo,
            "number": number,
            "draft": draft,
            "pageUrl": page_url,
            "ci": ci,
            "checks": checks,
            "awaitingWorkflowApproval": awaiting_workflow_approval,
            "checksIncomplete": checks_incomplete,
        })
        if title is not UNSET:
            field_dict["title"] = title
        if queued_only is not UNSET:
            field_dict["queuedOnly"] = queued_only
        if failing_ci is not UNSET:
            field_dict["failingCi"] = failing_ci

        return field_dict



    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.check_counts import CheckCounts # noqa: PLC0415
        d = dict(src_dict)
        forge = Forge(d.pop("forge"))




        repo = d.pop("repo")

        number = d.pop("number")

        draft = d.pop("draft")

        page_url = d.pop("pageUrl")

        ci = CIStatus(d.pop("ci"))




        checks = CheckCounts.from_dict(d.pop("checks"))




        awaiting_workflow_approval = d.pop("awaitingWorkflowApproval")

        checks_incomplete = d.pop("checksIncomplete")

        title = d.pop("title", UNSET)

        queued_only = d.pop("queuedOnly", UNSET)

        failing_ci = d.pop("failingCi", UNSET)

        linked_pull_request = cls(
            forge=forge,
            repo=repo,
            number=number,
            draft=draft,
            page_url=page_url,
            ci=ci,
            checks=checks,
            awaiting_workflow_approval=awaiting_workflow_approval,
            checks_incomplete=checks_incomplete,
            title=title,
            queued_only=queued_only,
            failing_ci=failing_ci,
        )


        linked_pull_request.additional_properties = d
        return linked_pull_request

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
