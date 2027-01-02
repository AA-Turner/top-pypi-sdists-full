from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, BinaryIO, TextIO, TYPE_CHECKING, Generator

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

from ..models.approval_wait import ApprovalWait
from ..models.ci_status import CIStatus
from ..models.forge import Forge
from ..models.merge_status import MergeStatus
from ..models.pull_request_kind import PullRequestKind
from ..models.pull_request_merge_method import PullRequestMergeMethod
from ..types import UNSET, Unset
from typing import cast
import datetime

if TYPE_CHECKING:
  from ..models.allowed_action import AllowedAction
  from ..models.approval import Approval
  from ..models.auto_merge_status import AutoMergeStatus
  from ..models.auto_update import AutoUpdate
  from ..models.bot_request import BotRequest
  from ..models.check_counts import CheckCounts
  from ..models.closing_issue import ClosingIssue
  from ..models.label import Label
  from ..models.mentioned_issue import MentionedIssue
  from ..models.merge_queue_place import MergeQueuePlace
  from ..models.notice import Notice
  from ..models.pull_request_milestone import PullRequestMilestone
  from ..models.pull_request_status import PullRequestStatus
  from ..models.queued_action import QueuedAction
  from ..models.review_state import ReviewState
  from ..models.shipped_release import ShippedRelease
  from ..models.stack_position import StackPosition
  from ..models.stack_ref import StackRef
  from ..models.update_request import UpdateRequest





T = TypeVar("T", bound="PullRequest")



@_attrs_define
class PullRequest:
    """ 
        Attributes:
            forge (Forge):
            repo (str): Owner-qualified repository name.
            number (int):
            title (str):
            url (str): The real pull request URL on its own forge.
            author (str):
            author_avatar_url (str): The forge's own avatar URL for the author, passed through unchanged. The page loads it
                through GET /api/v1/images. Empty when the forge supplies none, such as a deleted account.
            author_url (str): The author's profile page on the forge, built by the server from the forge's own web address,
                so a client needs no rule per forge. A GitHub bot links to its app page. Empty when there is nothing to link to,
                such as a deleted account.
            draft (bool):
            labels (list[Label]):
            created_at (datetime.datetime):
            updated_at (datetime.datetime):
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
            merge_status (MergeStatus): A pull request's mergeable/blocked state, as coarse as every forge
                this service talks to can agree on. "blocked" covers anything
                stopping a merge that isn't confirmed to be a real conflict —
                including Forgejo's own mergeable flag reporting false, since its
                server computes that asynchronously and can report it stale.
                "checking" is Forgejo's mergeable flag reading false on a pull
                request whose base has moved, which is also what a pull request
                looks like while the forge rechecks it. The row says "Checking for
                conflicts" for about 90 seconds. It is time limited: if the flag
                stays false for the same head and base, the status becomes
                "conflicting", with conflictConfirmed false unless a refused merge or
                update named a conflict.
                "unstable" is GitHub's UNSTABLE: the pull request can be merged, but
                a check that branch protection doesn't require is failing or still
                running. Merge stays available.
                "unknown" covers both a forge that hasn't determined this yet and
                this service being unable to determine it.
            behind (bool): Whether this pull request's base branch has moved since its
                merge-base was computed. Deliberately its own field rather
                than a mergeStatus value: on Forgejo a pull request can be
                both mergeable and behind at once (its mergeable flag doesn't
                get recomputed just because the base moved), so folding this
                into mergeStatus would force picking one and losing the
                other.
            edited_by_others (bool): Whether a Dependabot pull request's head branch holds a commit
                Dependabot didn't write, such as a bot refreshing a lockfile on it.
                Dependabot refuses to rebase such a branch, so the pull request
                offers Update branch instead of Dependabot's Rebase. Always false
                for any other author. Always present.
            head_sha (str): The commit the pull request's head branch points at. A bot's
                rebase moves it, which shows the bot acted even when the pull
                request is still reported behind, or wasn't behind to begin
                with. Empty when the forge didn't say. Always present.
            kind (PullRequestKind): What sort of pull request this is, decided by the server so no
                client keeps its own copy of the rule. `release`: release-please's,
                by its `autorelease:` label (a person opens these, so the label is
                the main signal, and it wins over any bot author), or, when the
                label is missing because release-please failed before applying it,
                by its head branch: `release-please--branches--<base branch>`
                (with `--components--<name>` after it for a repo that releases
                several components) in the same repository and aimed at that base
                branch. A fork's pull request is never a release. `dependency`:
                opened by Dependabot or Renovate, in either spelling of the login
                (the bare slug GraphQL gives, or REST's `[bot]` form), on either
                forge. `regular`: everything else. Always present.
            base_branch (str): The branch the pull request targets. Empty when the forge didn't
                say.
            head_branch (str): The branch the pull request comes from. Empty when the forge
                didn't say.
            cross_repository (bool): True when the head branch lives in another repository (a fork).
                A fork pull request is never part of a stack.
            stack (None | StackPosition): Where this pull request sits in a stack of pull requests, or
                null when it is in none. A stack is worked out on the server:
                pull request B is stacked on A when B's base branch is A's head
                branch, in the same repository on the same forge, and neither is
                a fork. A branch with several open pull requests takes the one
                with the lowest number as parent, and a loop of branches is
                treated as no stack. The snapshot holds open pull requests
                only, so a base branch that no open pull request owns (a parent
                that already merged and was not retargeted) is not flagged.
            stacked_on (None | StackRef): The open pull request this one is stacked on, or null when its
                base is not another open pull request's head.
            stack_children (list[int]): The numbers of the open pull requests stacked directly on this
                one. Always a list, empty when none.
            requested_reviewer_logins (list[str]): The logins of the users asked to review this pull request, on
                both forges. A team request has no login and is left out.
                Always present, and empty when nobody was asked. Costs no
                extra request: GitHub returns it with the reviewRequests count
                already queried, Forgejo with the pull request itself.
            awaiting_workflow_approval (bool): True when GitHub is holding a workflow run on the head commit
                until someone approves it (its rollup counts a check run as
                ACTION_REQUIRED), or a job of it waits for a deployment review.
                Those runs also keep `ci` at failure when nothing else is running,
                so a client reads this to say "waiting for approval" rather than
                "check failed". It can be true while
                `ci` is pending (other runs are going) or failing for another
                reason too. Always present; false on Forgejo, which has no
                such state.
            run_awaiting_approval (ApprovalWait): Whether a workflow run on a pull request's head commit waits for
                someone to approve it, a deployment review included.
                "waiting" and "not_waiting" are answers;
                "unknown" is no answer (the forge's rollup was of an earlier commit,
                or was not read), and a client must show it as neither waiting nor
                approved. Always present. Forgejo has no such state and says
                "not_waiting". The server sends no text: the client words it.
                `awaitingWorkflowApproval` is the older boolean and reads false for
                "unknown".
            checks_incomplete (bool): True while the forge has not yet listed every check of the head
                commit, so `checks` counts some of them and the rest will arrive:
                a client shouldn't present the counts as final. A fact only; the
                client decides how to say it. Always present, and false when the
                list is complete or the forge can't tell. On Forgejo it is true
                when a run that is still running has jobs the counts leave out,
                or has no job yet. On GitHub it is always false: the rollup
                reports its checks by state and says nothing about checks still
                to be created.
            review_comments (int): How many review comments the pull request has, the ones on a
                line of code. Ordinary conversation comments are counted apart,
                in `conversationComments`. Always present, and 0 when
                there are none or the forge can't say (a Forgejo draft or failed
                reviews call). On GitHub it is read from
                the review threads in the pull request query, first 30 threads; on Forgejo it is the sum
                of each review's comment count, from the reviews call that already
                feeds `review`, so a draft (which makes no such call) reports 0.
            conversation_comments (int): How many ordinary comments the pull request's conversation has,
                apart from `reviewComments`. A review's own body is not a comment.
                Always present, and 0 when there are none. On GitHub it comes from
                the pull request query, on Forgejo from the pull request itself, so
                neither costs a request.
            closes_issues (list[ClosingIssue]): The issues the pull request will close when it merges. Always
                present, and empty when there are none. On GitHub it is the
                forge's own list of closing references, read in the pull request
                query. Forgejo has none either, so the server
                reads the closing keywords (close, closes, closed, fix, fixes,
                fixed, resolve, resolves, resolved) in the description the way
                Forgejo does: a keyword, an optional colon, one space, then `#NUMBER`
                or `owner/repo#NUMBER`, and each keyword covers the one reference
                right after it. Code, HTML comments and a number that runs into
                letters count for nothing. The `owner/repo#NUMBER` form follows
                Forgejo's source and has not been tried on a live instance. Only a
                pull request aimed at its repo's default branch closes anything,
                so one aimed elsewhere always lists none.
            shipped_in (list[ShippedRelease]): The releases whose notes name this pull request, oldest first, so the
                first is the one that shipped it and the rest are backports. Always
                present, and empty when no release names it yet. Read from the
                releases the server already holds, never from a forge read of its
                own.
            refs_issues (list[MentionedIssue]): The issues the title or description references with a keyword,
                work on a ticket that stays open: `Refs`, `Ref`, `Related to`,
                `See` or `Part of`, with an optional colon, then `#NUMBER` or
                `owner/repo#NUMBER` (several may follow one keyword, as in
                `Refs #3, #4 and #5`), at most 20, in order of first appearance and
                without repeats. Each entry has `relation` `refs`. A ticket the
                pull request also closes is only in `closesIssues`. Read from the
                title and description on both forges, with the same rules as
                `mentionsIssues` for code, comments and link text. Always present,
                and empty when there are none.
            mentions_issues (list[MentionedIssue]): The issues and pull requests the title or description mentions
                without closing them, in order of first appearance and without
                repeats, at most 20. Always present, and empty when there are none.
                A mention is what GitHub and Forgejo both link: `#NUMBER`,
                `owner/repo#NUMBER`, or the address of an issue or pull request
                page on the forge, and on GitHub also `GH-NUMBER`. It has to stand
                alone: `abc#1`, `&#1` and `#1abc` are not mentions, while emphasis
                and table markup around it (`**#1**`, `_#1_`, `|#1|`) is fine. Code,
                HTML comments and the text of a link, Markdown or HTML anchor,
                count for nothing, and a link counts only by its target, when that
                is a page on the forge. Only the first 64 KiB of the description is
                read, cut at a space (a Unicode space too; with none, at the last
                comma or semicolon outside brackets; an anchor still open within 1 KiB of the cut
                loses the text after its tag), and the first 100 references in it. A reference
                in a quotation still counts, and the pull request's own number
                does not. What the pull request actually
                closes is left out, even when the text also mentions it, and the
                cap applies after that. Which references close depends on the
                branch the pull request aims at, so a closing keyword on a pull
                request that does not target the default branch is a mention. Only
                the description closes, so a keyword in the title is a mention.
                Comments, reviews and commit messages are not read. The server
                reads the text on both forges, so a client needs no rule of its own.
            unresolved_threads (int | None): How many review threads are still open, or null when the forge
                can't say. GitHub reports it from its review threads. Forgejo reports no
                resolved state on a review without a call per review, so it is null
                there and a client shows the comment count without an open state.
            review_requested_from_me (bool): True when this open, non-draft pull request asks the signed-in
                user to review it, matched without regard to case against the
                account linked on its forge. False when none is linked. Always
                present.
            empty (bool): Whether merging this pull request would produce an empty
                commit — its content already landed on the base branch some
                other way. False whenever this service can't tell (a Forgejo instance
                old enough not to report additions/deletions/changed_files on
                its list endpoint), never a false positive: a pull request
                this never confirms empty just renders as it always has.
            allowed_actions (list[AllowedAction]): The actions this pull request offers, worked out on the server
                from its own fields, so a client needs no copy of the rules. An
                action that doesn't apply (Update branch on a pull request that
                isn't behind, a Dependabot command on a Renovate pull request)
                is absent, not listed as blocked. Always present; `close` is
                always in it. Live state is the client's: a rate-limited or
                unreachable forge, a missing token and an action already in
                flight can still stop an offered action.
            status (None | PullRequestStatus): The one reason this pull request is waiting on something or can't
                be merged, for a fixed place on its row: a check still
                running, a conflict, a draft, a parent it is stacked on, or, for
                an empty pull request, that there is nothing to merge. `code`,
                `message` and `next` are the same as on `allowedActions[].blocked`,
                and for a pull request that waiting or fixing can unlock they
                repeat Merge's blocked reason. An empty pull request offers no
                `merge` (only `close`), so this is where its reason lives. Null
                when nothing holds the pull request back. Always present.
            ready_to_merge (bool): True when the pull request is mergeable, its CI is green and it
                isn't a draft: what the Ready quick filter lists. Always
                present. A pull request with no checks isn't ready.
            failing_ci (bool): True when CI is failing and not only because a workflow run is
                held for approval: what the Failing CI quick filter lists, and
                what the menu pill's Failed number counts. Always present.
            out_of_date (bool): True when this pull request is behind its base branch with
                something left to merge, at any CI state, drafts and hidden ones
                included: what the row's Out of date badge shows and what the Out of
                date quick filter lists. An empty pull request has nothing to
                update, so it is false. Always present.
            green_behind_base (bool): True when this is a green dependency pull request that is behind
                its base branch with something left to merge, and isn't a draft or
                hidden: what the "behind the base branch" chip lists. Always
                present.
            nav_behind (bool): True when this pull request is in its page's `behindBase` nav
                count: behind its base branch with something left to merge, not in
                conflict with it, CI not failing, not a draft, not hidden. Always
                present.
            nav_conflict (bool): True when this pull request is in its page's `inConflict` nav
                count: in conflict with its base branch at any CI state, not a
                draft, not hidden. Always present.
            needs_review (bool): True when a review is outstanding: the forge requires one, or a
                reviewer was asked and hasn't answered, and the pull request
                isn't a draft. Unreviewed with nobody asked, approved, changes
                requested and an unknown review state are all false. Always
                present.
            auto_update (AutoUpdate): Whether the dashboard brings this pull request's branch up to date by
                itself: the pull request's own choice when it has one
                (`POST /api/v1/pull-requests/auto-update`), else its repo's
                auto-update setting. Auto-merge waiting on a behind branch also turns
                it on. Always present.
            milestone (PullRequestMilestone | Unset): The milestone a pull request is in: enough to name it on the row and
                open its dialog. Left out for a pull request in none.
            author_is_bot (bool | Unset): Present and true when a bot wrote it. The forge says so, or its login is one the
                server knows as a bot, a Renovate account named in Settings included.
            author_is_me (bool | Unset): Whether the signed-in user wrote it, by the connected GitHub login or else the
                username saved in Settings for its forge. Absent when neither is known, so a client must not read it as false.
            first_contribution (bool | Unset): Present and true when the forge says this is the author's first contribution
                to the repository. Forgejo reports nothing, so it is never present there.
            queued_only (bool | Unset): True when the pipeline is only waiting for a runner, whether or not
                some checks have finished: `ci` reads `pending`, no check is running, every check that has
                not finished is known to be queued (`checks.queued` equals
                `checks.waiting`, and is above 0), and none is held for approval or
                ungradable. Passed and skipped checks may sit beside the queued
                ones. False when anything runs or has failed, when a workflow is held for
                approval (`awaitingWorkflowApproval`, `checks.held`), and when the
                forge does not say which waiting checks are queued, as with a
                pending commit status. It is a fact beside `ci`, not a new value of
                it, so `ci` reads exactly as before. Always sent; a client that
                may talk to an older server reads a missing one as false.
            conflict_confirmed (bool | Unset): Forgejo only, and only with mergeStatus "conflicting". True when a
                merge or update of this pull request was refused naming a
                conflict. False when no refusal has, and the status is only the
                forge's mergeable flag staying false for about 90 seconds on the
                same head and base. Left out on GitHub, which reports conflicts
                itself, and on every other status. It is dropped when the pull
                request gets a new head or its base moves.
            conflict_files (list[str] | Unset): The files the refusal named, when it named any. Left out unless
                conflictConfirmed is true.
            merge_queue_place (MergeQueuePlace | Unset): A pull request's place in its GitHub merge queue, or why it left
                the
                queue without merging. Absent on every other pull request.
            auto_rebase_requested_at (datetime.datetime | Unset): When the auto-update pass last asked Dependabot to rebase
                this pull
                request. Present while it is still behind and nothing has been
                pushed since. Held in memory per account: a server restart forgets
                it.
            bot_request (BotRequest | None | Unset): A Dependabot or Renovate rebase asked for through this app and not
                settled yet, or null. The server keeps it, so a reload during the
                wait still shows it, and moves it along on every snapshot that
                came from a fetch started after the request. Held in memory per
                account: a server restart forgets it.
            update_request (None | Unset | UpdateRequest): An Update branch the forge accepted and that no snapshot has
                shown
                landing yet, or null. The server keeps it, so a reload during the
                wait still shows it. It is dropped once a snapshot from a fetch
                started after the request shows the pull request no longer
                behind or with a new head commit, or when the pull request is
                gone. Held in memory per account: a server restart forgets it.
            queued (None | QueuedAction | Unset): A safe action this user queued on this pull request that is still
                waiting for its forge's rate limit to reset, or null. The row can
                say "Update branch queued for 14:32" from `runAt` and offer
                Cancel with `id`. A final outcome is not here: it is in the
                dashboard's `queuedActions`.
            approval (Approval | Unset): One "Needs you" approval line: the runs of one pull request's or default
                branch's head commit that wait for an approval the linked user can
                give, or, under a branch row's `deploymentApprovals`, one run with a
                deployment waiting for that user. GitHub only. Approve each with POST /api/v1/checks/approve-run,
                sending its `runId` and `headSha`, and the pull request's number for a
                pull request. An approved run leaves the list at once.
            rechecking (bool | Unset): True while `checks`, `ci` and `mergeStatus` were read before a
                delivery the server trusts said they moved, and the pull request
                is being read again. A check delivery sets it (on Forgejo, which
                sends none per check, an Actions run delivery), and so does a push
                to the pull request's head or base branch or a review that states
                a verdict, and a branch protection rule on its base branch, once
                the forge's comparisons of that kind are proven.
                A rerun or cancel accepted from this app sets it too.
                Those values are not guessed from the delivery; a client
                shouldn't present them as final. A fact only; the client decides
                how to say it. Left out when false, and ends when the read
                arrives or five minutes after the first delivery.
            pending_checks (list[str] | Unset): The checks the pull request waits on that no job in its pipeline
                shows, by name: a pending commit status from an external CI, or a
                check the base branch requires that nothing has reported yet. `ci`
                reads `pending` for such a required check, and on Forgejo it also
                counts as `waiting` in `checks`. A client that says why
                Merge is locked can name them. A fact only; the client decides how
                to say it. Absent when there are none, or when the forge can't say
                (Forgejo needs admin on the repository to read its branch rules).
                On Forgejo these are the statuses that point at no Actions job, and
                the status-check patterns of the branch rule that no status
                matches, only for a pull request whose statuses all passed. On
                GitHub they are the required contexts the head commit hasn't
                reported, while the pull request is blocked and either the rollup
                says success or the commit has no check at all, as just after a
                push.
            last_comment_at (datetime.datetime | Unset): When the newest comment on the pull request was written (RFC
                3339), its creation time: an edit is not new activity. It covers
                conversation comments and review comments alike. Absent when
                there are no comments or the forge can't say. A client decides how
                to word it; the dashboard shows it, as "last comment 2 hours ago",
                in the comment pill's tip. On GitHub it comes from the pull
                request query, the newest conversation comment and the newest
                comment of each of the first 30 review threads, so it costs no
                request. Forgejo's pull request payload carries only a count, so
                the newest conversation comment is read from the forge: one request,
                at most 10 a refresh across a repository's pull requests and issues,
                kept until the item changes. A pull request with line comments, or a
                draft, leaves the field out, since Forgejo gives no time for line
                comments. GitHub returns the oldest 30
                review threads, so on a pull request with more than 30 a newer
                comment in a later thread is missed and the time can read older
                than the truth.
            last_comment_by (str | Unset): The login of whoever wrote the newest comment, the one `lastCommentAt` dates.
                Absent when there is no comment, when the commenter's account is deleted, and on Forgejo while its comments are
                unread (see `lastCommentAt`).
            last_comment_is_me (bool | Unset): Whether the signed-in user wrote the newest comment, compared like
                authorIsMe. Absent when there is no comment or neither login is known, so a client must not read it as false.
            comment_count (int | Unset): How many comments the pull request has, conversation and review together (the
                review ones from the first 30 threads). Absent where the forge doesn't say who wrote the newest one (on Forgejo,
                a pull request with line comments or a draft), so a client must not read it as zero.
            auto_merge_enabled (bool | Unset): Whether auto-merge is currently scheduled on this pull request.
                On Forgejo it is true when the signed-in user armed it in this
                app, which holds the intent itself, or when a merge is scheduled
                on Forgejo (read from the issue timeline's `pull_scheduled_merge`
                and `pull_cancel_scheduled_merge` events, for open non-draft pull
                requests, a bounded number per refresh). It is false once the
                timeline shows no schedule. Omitted when it hasn't been read yet
                or the read failed, since this service then doesn't know.
            auto_merge_held_by (str | Unset): Who holds the auto-merge, so a client can word it right. Present
                only when `autoMergeEnabled` is true. `dashboard` means this app
                holds a stored intent and performs the merge itself (Forgejo).
                `forge` means the merge is scheduled on the forge: Forgejo's own
                scheduled merge, or GitHub's auto-merge. When both exist on
                Forgejo it is `dashboard`, since this app's loop merges and
                Cancel clears both. Omitted means unknown: a client must not
                guess it from other fields, and should treat a value it doesn't
                know like an omitted one.
            auto_merge_by_automation (bool | Unset): True when automation, not a person, armed the forge's auto-merge
                on this pull request, so a client can show a plain "armed by
                automation" mark instead of a switch it can't honour. Present
                only when `autoMergeEnabled` is true and the forge says who armed
                it. GitHub names the account, and a bot other than this app's own
                counts. Forgejo names the account on the schedule event of the
                pull request's timeline, and its built-in Actions user (what a
                job's token acts as) or a bot account counts. Omitted means a
                person did, or the forge doesn't say: a client must not read it
                as "a person armed it". Auto-merge armed through an ordinary
                account or a personal token can't be told from a person and is
                omitted.
            auto_merge_manager (str | Unset): Who manages auto-merge on this pull request, whether or not it
                is armed, so a client words the control without knowing the
                forge. `dashboard` means this app stores the intent and performs
                the merge itself (Forgejo). `forge` means the forge's own
                auto-merge does it (GitHub). Omitted means unknown: a client
                must not guess it from the forge's name, must not say auto-merge
                is unavailable, and should treat a value it doesn't know like an
                omitted one. Unlike `autoMergeHeldBy`, it is not limited to an
                armed pull request.
            base_requires_up_to_date (bool | Unset): Whether the base branch's protection requires a pull request to be
                up to date before it merges: GitHub's branch protection "Require
                branches to be up to date before merging" (`strict`) or a ruleset's
                required status checks rule asking for the same
                (`strict_required_status_checks_policy`), Forgejo's
                "Block merge if the pull request is outdated"
                (`block_on_outdated_branch`). A fact about the branch, read once
                per repository and cached, and only for a pull request that is
                `behind`, since that is the only one it matters for. Omitted when
                unknown (neither the branch protection nor the rulesets can be read
                with this token, or the pull request isn't behind). A client must not guess it, and
                must not blame being behind for a hold unless this is true.
            auto_merge_allowed (bool | Unset): Whether GitHub will accept an "Enable auto-merge" request for
                this pull request from the signed-in viewer, read from the
                GraphQL `PullRequest.viewerCanEnableAutoMerge` field. GitHub
                decides this per viewer and per pull request: auto-merge needs
                something on the base branch to wait for (required checks or
                reviews from a branch protection rule or ruleset), so a stacked
                pull request on an unprotected base reports false even when the
                repository allows auto-merge. Omitted when unknown (Forgejo),
                never false in
                that case, so clients keep today's behaviour.
            merge_method (PullRequestMergeMethod | Unset): How this app's merge (`POST .../merge`) will merge the pull
                request: the forge's own repository settings, read along with the
                pull request. On GitHub it is the first allowed of merge commit,
                squash and rebase, skipping a merge commit where the base branch
                requires linear history and something else is allowed; on Forgejo
                it is the repository's default merge style (`rebase-merge` and
                `fast-forward-only` are Forgejo's only). Omitted when unknown, so
                a client must not guess it. The merge reads the settings again, so
                a change made since the last read shows in the merge before it
                shows here.
            merge_deletes_branch (bool | Unset): Whether the head branch is deleted when this app merges the pull
                request without `deleteBranch`. On GitHub this is the repository's
                "automatically delete head branches" setting, false for a fork's
                branch, the default branch and a branch whose protection forbids
                deletion. On Forgejo it is false: its API merge deletes a branch
                only when asked, whatever the repository's default says. Omitted
                when unknown, so a client must not guess it.
            review (ReviewState | Unset): Where a pull request stands on code review. The whole object is
                omitted when the owning forge couldn't report it (a Forgejo
                reviews call that failed, a draft Forgejo pull request this
                service doesn't spend a call on), so a missing "review" means
                "unknown" and never "nobody reviewed it."

                GitHub: read from fields on the existing GraphQL query
                (reviewDecision, reviewRequests, latestReviews), so it adds no
                per-pull-request requests. Forgejo: requestedReviewers comes free
                on the pull request list, but approvals and the decision need one
                reviews call per open, non-draft pull request, cached until that
                pull request's updatedAt changes.
            auto_merge (AutoMergeStatus | Unset): Where an armed pull request stands, so the row can say why
                auto-merge is waiting or stopped in words and not by colour. Present
                while auto-merge is armed on it: on Forgejo the signed-in user's
                intent held by this app, on GitHub the forge's own auto-merge.
                Also present for ten minutes after this app cancelled an armed
                auto-merge because the pull request went empty (its branch landed on
                the base some other way): `stopped`, code `already_up_to_date` and the
                message "Auto-merge was cancelled: there is nothing left to merge."
                Auto-merge is off by then, so this is the only place the reason lives.
            conflict_notice (Notice | Unset): A reason as a row shows it in a box: a title of a few words and one
                short line. A sentence that would name the forge says "the forge", and
                the page puts the forge's label in its place.
            hidden (bool | Unset): True on a pull request the user hid. Only present when the request
                set `includeHidden=true`: without it a hidden pull request isn't
                in the list at all.
            hidden_until (datetime.datetime | Unset): When a hide for a number of days ends. Absent for a pull request
                hidden until it is restored, and for one that isn't hidden.
     """

    forge: Forge
    repo: str
    number: int
    title: str
    url: str
    author: str
    author_avatar_url: str
    author_url: str
    draft: bool
    labels: list[Label]
    created_at: datetime.datetime
    updated_at: datetime.datetime
    ci: CIStatus
    checks: CheckCounts
    merge_status: MergeStatus
    behind: bool
    edited_by_others: bool
    head_sha: str
    kind: PullRequestKind
    base_branch: str
    head_branch: str
    cross_repository: bool
    stack: None | StackPosition
    stacked_on: None | StackRef
    stack_children: list[int]
    requested_reviewer_logins: list[str]
    awaiting_workflow_approval: bool
    run_awaiting_approval: ApprovalWait
    checks_incomplete: bool
    review_comments: int
    conversation_comments: int
    closes_issues: list[ClosingIssue]
    shipped_in: list[ShippedRelease]
    refs_issues: list[MentionedIssue]
    mentions_issues: list[MentionedIssue]
    unresolved_threads: int | None
    review_requested_from_me: bool
    empty: bool
    allowed_actions: list[AllowedAction]
    status: None | PullRequestStatus
    ready_to_merge: bool
    failing_ci: bool
    out_of_date: bool
    green_behind_base: bool
    nav_behind: bool
    nav_conflict: bool
    needs_review: bool
    auto_update: AutoUpdate
    milestone: PullRequestMilestone | Unset = UNSET
    author_is_bot: bool | Unset = UNSET
    author_is_me: bool | Unset = UNSET
    first_contribution: bool | Unset = UNSET
    queued_only: bool | Unset = UNSET
    conflict_confirmed: bool | Unset = UNSET
    conflict_files: list[str] | Unset = UNSET
    merge_queue_place: MergeQueuePlace | Unset = UNSET
    auto_rebase_requested_at: datetime.datetime | Unset = UNSET
    bot_request: BotRequest | None | Unset = UNSET
    update_request: None | Unset | UpdateRequest = UNSET
    queued: None | QueuedAction | Unset = UNSET
    approval: Approval | Unset = UNSET
    rechecking: bool | Unset = UNSET
    pending_checks: list[str] | Unset = UNSET
    last_comment_at: datetime.datetime | Unset = UNSET
    last_comment_by: str | Unset = UNSET
    last_comment_is_me: bool | Unset = UNSET
    comment_count: int | Unset = UNSET
    auto_merge_enabled: bool | Unset = UNSET
    auto_merge_held_by: str | Unset = UNSET
    auto_merge_by_automation: bool | Unset = UNSET
    auto_merge_manager: str | Unset = UNSET
    base_requires_up_to_date: bool | Unset = UNSET
    auto_merge_allowed: bool | Unset = UNSET
    merge_method: PullRequestMergeMethod | Unset = UNSET
    merge_deletes_branch: bool | Unset = UNSET
    review: ReviewState | Unset = UNSET
    auto_merge: AutoMergeStatus | Unset = UNSET
    conflict_notice: Notice | Unset = UNSET
    hidden: bool | Unset = UNSET
    hidden_until: datetime.datetime | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)





    def to_dict(self) -> dict[str, Any]:
        from ..models.allowed_action import AllowedAction # noqa: PLC0415
        from ..models.approval import Approval # noqa: PLC0415
        from ..models.auto_merge_status import AutoMergeStatus # noqa: PLC0415
        from ..models.auto_update import AutoUpdate # noqa: PLC0415
        from ..models.bot_request import BotRequest # noqa: PLC0415
        from ..models.check_counts import CheckCounts # noqa: PLC0415
        from ..models.closing_issue import ClosingIssue # noqa: PLC0415
        from ..models.label import Label # noqa: PLC0415
        from ..models.mentioned_issue import MentionedIssue # noqa: PLC0415
        from ..models.merge_queue_place import MergeQueuePlace # noqa: PLC0415
        from ..models.notice import Notice # noqa: PLC0415
        from ..models.pull_request_milestone import PullRequestMilestone # noqa: PLC0415
        from ..models.pull_request_status import PullRequestStatus # noqa: PLC0415
        from ..models.queued_action import QueuedAction # noqa: PLC0415
        from ..models.review_state import ReviewState # noqa: PLC0415
        from ..models.shipped_release import ShippedRelease # noqa: PLC0415
        from ..models.stack_position import StackPosition # noqa: PLC0415
        from ..models.stack_ref import StackRef # noqa: PLC0415
        from ..models.update_request import UpdateRequest # noqa: PLC0415
        forge = self.forge.value

        repo = self.repo

        number = self.number

        title = self.title

        url = self.url

        author = self.author

        author_avatar_url = self.author_avatar_url

        author_url = self.author_url

        draft = self.draft

        labels = []
        for labels_item_data in self.labels:
            labels_item = labels_item_data.to_dict()
            labels.append(labels_item)



        created_at = self.created_at.isoformat()

        updated_at = self.updated_at.isoformat()

        ci = self.ci.value

        checks = self.checks.to_dict()

        merge_status = self.merge_status.value

        behind = self.behind

        edited_by_others = self.edited_by_others

        head_sha = self.head_sha

        kind = self.kind.value

        base_branch = self.base_branch

        head_branch = self.head_branch

        cross_repository = self.cross_repository

        stack: dict[str, Any] | None
        if isinstance(self.stack, StackPosition):
            stack = self.stack.to_dict()
        else:
            stack = self.stack

        stacked_on: dict[str, Any] | None
        if isinstance(self.stacked_on, StackRef):
            stacked_on = self.stacked_on.to_dict()
        else:
            stacked_on = self.stacked_on

        stack_children = self.stack_children



        requested_reviewer_logins = self.requested_reviewer_logins



        awaiting_workflow_approval = self.awaiting_workflow_approval

        run_awaiting_approval = self.run_awaiting_approval.value

        checks_incomplete = self.checks_incomplete

        review_comments = self.review_comments

        conversation_comments = self.conversation_comments

        closes_issues = []
        for closes_issues_item_data in self.closes_issues:
            closes_issues_item = closes_issues_item_data.to_dict()
            closes_issues.append(closes_issues_item)



        shipped_in = []
        for shipped_in_item_data in self.shipped_in:
            shipped_in_item = shipped_in_item_data.to_dict()
            shipped_in.append(shipped_in_item)



        refs_issues = []
        for refs_issues_item_data in self.refs_issues:
            refs_issues_item = refs_issues_item_data.to_dict()
            refs_issues.append(refs_issues_item)



        mentions_issues = []
        for mentions_issues_item_data in self.mentions_issues:
            mentions_issues_item = mentions_issues_item_data.to_dict()
            mentions_issues.append(mentions_issues_item)



        unresolved_threads: int | None
        unresolved_threads = self.unresolved_threads

        review_requested_from_me = self.review_requested_from_me

        empty = self.empty

        allowed_actions = []
        for allowed_actions_item_data in self.allowed_actions:
            allowed_actions_item = allowed_actions_item_data.to_dict()
            allowed_actions.append(allowed_actions_item)



        status: dict[str, Any] | None
        if isinstance(self.status, PullRequestStatus):
            status = self.status.to_dict()
        else:
            status = self.status

        ready_to_merge = self.ready_to_merge

        failing_ci = self.failing_ci

        out_of_date = self.out_of_date

        green_behind_base = self.green_behind_base

        nav_behind = self.nav_behind

        nav_conflict = self.nav_conflict

        needs_review = self.needs_review

        auto_update = self.auto_update.to_dict()

        milestone: dict[str, Any] | Unset = UNSET
        if not isinstance(self.milestone, Unset):
            milestone = self.milestone.to_dict()

        author_is_bot = self.author_is_bot

        author_is_me = self.author_is_me

        first_contribution = self.first_contribution

        queued_only = self.queued_only

        conflict_confirmed = self.conflict_confirmed

        conflict_files: list[str] | Unset = UNSET
        if not isinstance(self.conflict_files, Unset):
            conflict_files = self.conflict_files



        merge_queue_place: dict[str, Any] | Unset = UNSET
        if not isinstance(self.merge_queue_place, Unset):
            merge_queue_place = self.merge_queue_place.to_dict()

        auto_rebase_requested_at: str | Unset = UNSET
        if not isinstance(self.auto_rebase_requested_at, Unset):
            auto_rebase_requested_at = self.auto_rebase_requested_at.isoformat()

        bot_request: dict[str, Any] | None | Unset
        if isinstance(self.bot_request, Unset):
            bot_request = UNSET
        elif isinstance(self.bot_request, BotRequest):
            bot_request = self.bot_request.to_dict()
        else:
            bot_request = self.bot_request

        update_request: dict[str, Any] | None | Unset
        if isinstance(self.update_request, Unset):
            update_request = UNSET
        elif isinstance(self.update_request, UpdateRequest):
            update_request = self.update_request.to_dict()
        else:
            update_request = self.update_request

        queued: dict[str, Any] | None | Unset
        if isinstance(self.queued, Unset):
            queued = UNSET
        elif isinstance(self.queued, QueuedAction):
            queued = self.queued.to_dict()
        else:
            queued = self.queued

        approval: dict[str, Any] | Unset = UNSET
        if not isinstance(self.approval, Unset):
            approval = self.approval.to_dict()

        rechecking = self.rechecking

        pending_checks: list[str] | Unset = UNSET
        if not isinstance(self.pending_checks, Unset):
            pending_checks = self.pending_checks



        last_comment_at: str | Unset = UNSET
        if not isinstance(self.last_comment_at, Unset):
            last_comment_at = self.last_comment_at.isoformat()

        last_comment_by = self.last_comment_by

        last_comment_is_me = self.last_comment_is_me

        comment_count = self.comment_count

        auto_merge_enabled = self.auto_merge_enabled

        auto_merge_held_by = self.auto_merge_held_by

        auto_merge_by_automation = self.auto_merge_by_automation

        auto_merge_manager = self.auto_merge_manager

        base_requires_up_to_date = self.base_requires_up_to_date

        auto_merge_allowed = self.auto_merge_allowed

        merge_method: str | Unset = UNSET
        if not isinstance(self.merge_method, Unset):
            merge_method = self.merge_method.value


        merge_deletes_branch = self.merge_deletes_branch

        review: dict[str, Any] | Unset = UNSET
        if not isinstance(self.review, Unset):
            review = self.review.to_dict()

        auto_merge: dict[str, Any] | Unset = UNSET
        if not isinstance(self.auto_merge, Unset):
            auto_merge = self.auto_merge.to_dict()

        conflict_notice: dict[str, Any] | Unset = UNSET
        if not isinstance(self.conflict_notice, Unset):
            conflict_notice = self.conflict_notice.to_dict()

        hidden = self.hidden

        hidden_until: str | Unset = UNSET
        if not isinstance(self.hidden_until, Unset):
            hidden_until = self.hidden_until.isoformat()


        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({
            "forge": forge,
            "repo": repo,
            "number": number,
            "title": title,
            "url": url,
            "author": author,
            "authorAvatarUrl": author_avatar_url,
            "authorUrl": author_url,
            "draft": draft,
            "labels": labels,
            "createdAt": created_at,
            "updatedAt": updated_at,
            "ci": ci,
            "checks": checks,
            "mergeStatus": merge_status,
            "behind": behind,
            "editedByOthers": edited_by_others,
            "headSha": head_sha,
            "kind": kind,
            "baseBranch": base_branch,
            "headBranch": head_branch,
            "crossRepository": cross_repository,
            "stack": stack,
            "stackedOn": stacked_on,
            "stackChildren": stack_children,
            "requestedReviewerLogins": requested_reviewer_logins,
            "awaitingWorkflowApproval": awaiting_workflow_approval,
            "runAwaitingApproval": run_awaiting_approval,
            "checksIncomplete": checks_incomplete,
            "reviewComments": review_comments,
            "conversationComments": conversation_comments,
            "closesIssues": closes_issues,
            "shippedIn": shipped_in,
            "refsIssues": refs_issues,
            "mentionsIssues": mentions_issues,
            "unresolvedThreads": unresolved_threads,
            "reviewRequestedFromMe": review_requested_from_me,
            "empty": empty,
            "allowedActions": allowed_actions,
            "status": status,
            "readyToMerge": ready_to_merge,
            "failingCi": failing_ci,
            "outOfDate": out_of_date,
            "greenBehindBase": green_behind_base,
            "navBehind": nav_behind,
            "navConflict": nav_conflict,
            "needsReview": needs_review,
            "autoUpdate": auto_update,
        })
        if milestone is not UNSET:
            field_dict["milestone"] = milestone
        if author_is_bot is not UNSET:
            field_dict["authorIsBot"] = author_is_bot
        if author_is_me is not UNSET:
            field_dict["authorIsMe"] = author_is_me
        if first_contribution is not UNSET:
            field_dict["firstContribution"] = first_contribution
        if queued_only is not UNSET:
            field_dict["queuedOnly"] = queued_only
        if conflict_confirmed is not UNSET:
            field_dict["conflictConfirmed"] = conflict_confirmed
        if conflict_files is not UNSET:
            field_dict["conflictFiles"] = conflict_files
        if merge_queue_place is not UNSET:
            field_dict["mergeQueuePlace"] = merge_queue_place
        if auto_rebase_requested_at is not UNSET:
            field_dict["autoRebaseRequestedAt"] = auto_rebase_requested_at
        if bot_request is not UNSET:
            field_dict["botRequest"] = bot_request
        if update_request is not UNSET:
            field_dict["updateRequest"] = update_request
        if queued is not UNSET:
            field_dict["queued"] = queued
        if approval is not UNSET:
            field_dict["approval"] = approval
        if rechecking is not UNSET:
            field_dict["rechecking"] = rechecking
        if pending_checks is not UNSET:
            field_dict["pendingChecks"] = pending_checks
        if last_comment_at is not UNSET:
            field_dict["lastCommentAt"] = last_comment_at
        if last_comment_by is not UNSET:
            field_dict["lastCommentBy"] = last_comment_by
        if last_comment_is_me is not UNSET:
            field_dict["lastCommentIsMe"] = last_comment_is_me
        if comment_count is not UNSET:
            field_dict["commentCount"] = comment_count
        if auto_merge_enabled is not UNSET:
            field_dict["autoMergeEnabled"] = auto_merge_enabled
        if auto_merge_held_by is not UNSET:
            field_dict["autoMergeHeldBy"] = auto_merge_held_by
        if auto_merge_by_automation is not UNSET:
            field_dict["autoMergeByAutomation"] = auto_merge_by_automation
        if auto_merge_manager is not UNSET:
            field_dict["autoMergeManager"] = auto_merge_manager
        if base_requires_up_to_date is not UNSET:
            field_dict["baseRequiresUpToDate"] = base_requires_up_to_date
        if auto_merge_allowed is not UNSET:
            field_dict["autoMergeAllowed"] = auto_merge_allowed
        if merge_method is not UNSET:
            field_dict["mergeMethod"] = merge_method
        if merge_deletes_branch is not UNSET:
            field_dict["mergeDeletesBranch"] = merge_deletes_branch
        if review is not UNSET:
            field_dict["review"] = review
        if auto_merge is not UNSET:
            field_dict["autoMerge"] = auto_merge
        if conflict_notice is not UNSET:
            field_dict["conflictNotice"] = conflict_notice
        if hidden is not UNSET:
            field_dict["hidden"] = hidden
        if hidden_until is not UNSET:
            field_dict["hiddenUntil"] = hidden_until

        return field_dict



    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.allowed_action import AllowedAction # noqa: PLC0415
        from ..models.approval import Approval # noqa: PLC0415
        from ..models.auto_merge_status import AutoMergeStatus # noqa: PLC0415
        from ..models.auto_update import AutoUpdate # noqa: PLC0415
        from ..models.bot_request import BotRequest # noqa: PLC0415
        from ..models.check_counts import CheckCounts # noqa: PLC0415
        from ..models.closing_issue import ClosingIssue # noqa: PLC0415
        from ..models.label import Label # noqa: PLC0415
        from ..models.mentioned_issue import MentionedIssue # noqa: PLC0415
        from ..models.merge_queue_place import MergeQueuePlace # noqa: PLC0415
        from ..models.notice import Notice # noqa: PLC0415
        from ..models.pull_request_milestone import PullRequestMilestone # noqa: PLC0415
        from ..models.pull_request_status import PullRequestStatus # noqa: PLC0415
        from ..models.queued_action import QueuedAction # noqa: PLC0415
        from ..models.review_state import ReviewState # noqa: PLC0415
        from ..models.shipped_release import ShippedRelease # noqa: PLC0415
        from ..models.stack_position import StackPosition # noqa: PLC0415
        from ..models.stack_ref import StackRef # noqa: PLC0415
        from ..models.update_request import UpdateRequest # noqa: PLC0415
        d = dict(src_dict)
        forge = Forge(d.pop("forge"))




        repo = d.pop("repo")

        number = d.pop("number")

        title = d.pop("title")

        url = d.pop("url")

        author = d.pop("author")

        author_avatar_url = d.pop("authorAvatarUrl")

        author_url = d.pop("authorUrl")

        draft = d.pop("draft")

        labels = []
        _labels = d.pop("labels")
        for labels_item_data in (_labels):
            labels_item = Label.from_dict(labels_item_data)



            labels.append(labels_item)


        created_at = datetime.datetime.fromisoformat(d.pop("createdAt"))




        updated_at = datetime.datetime.fromisoformat(d.pop("updatedAt"))




        ci = CIStatus(d.pop("ci"))




        checks = CheckCounts.from_dict(d.pop("checks"))




        merge_status = MergeStatus(d.pop("mergeStatus"))




        behind = d.pop("behind")

        edited_by_others = d.pop("editedByOthers")

        head_sha = d.pop("headSha")

        kind = PullRequestKind(d.pop("kind"))




        base_branch = d.pop("baseBranch")

        head_branch = d.pop("headBranch")

        cross_repository = d.pop("crossRepository")

        def _parse_stack(data: object) -> None | StackPosition:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                stack_type_1 = StackPosition.from_dict(data)



                return stack_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | StackPosition, data)

        stack = _parse_stack(d.pop("stack"))


        def _parse_stacked_on(data: object) -> None | StackRef:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                stacked_on_type_1 = StackRef.from_dict(data)



                return stacked_on_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | StackRef, data)

        stacked_on = _parse_stacked_on(d.pop("stackedOn"))


        stack_children = cast(list[int], d.pop("stackChildren"))


        requested_reviewer_logins = cast(list[str], d.pop("requestedReviewerLogins"))


        awaiting_workflow_approval = d.pop("awaitingWorkflowApproval")

        run_awaiting_approval = ApprovalWait(d.pop("runAwaitingApproval"))




        checks_incomplete = d.pop("checksIncomplete")

        review_comments = d.pop("reviewComments")

        conversation_comments = d.pop("conversationComments")

        closes_issues = []
        _closes_issues = d.pop("closesIssues")
        for closes_issues_item_data in (_closes_issues):
            closes_issues_item = ClosingIssue.from_dict(closes_issues_item_data)



            closes_issues.append(closes_issues_item)


        shipped_in = []
        _shipped_in = d.pop("shippedIn")
        for shipped_in_item_data in (_shipped_in):
            shipped_in_item = ShippedRelease.from_dict(shipped_in_item_data)



            shipped_in.append(shipped_in_item)


        refs_issues = []
        _refs_issues = d.pop("refsIssues")
        for refs_issues_item_data in (_refs_issues):
            refs_issues_item = MentionedIssue.from_dict(refs_issues_item_data)



            refs_issues.append(refs_issues_item)


        mentions_issues = []
        _mentions_issues = d.pop("mentionsIssues")
        for mentions_issues_item_data in (_mentions_issues):
            mentions_issues_item = MentionedIssue.from_dict(mentions_issues_item_data)



            mentions_issues.append(mentions_issues_item)


        def _parse_unresolved_threads(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        unresolved_threads = _parse_unresolved_threads(d.pop("unresolvedThreads"))


        review_requested_from_me = d.pop("reviewRequestedFromMe")

        empty = d.pop("empty")

        allowed_actions = []
        _allowed_actions = d.pop("allowedActions")
        for allowed_actions_item_data in (_allowed_actions):
            allowed_actions_item = AllowedAction.from_dict(allowed_actions_item_data)



            allowed_actions.append(allowed_actions_item)


        def _parse_status(data: object) -> None | PullRequestStatus:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                status_type_1 = PullRequestStatus.from_dict(data)



                return status_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | PullRequestStatus, data)

        status = _parse_status(d.pop("status"))


        ready_to_merge = d.pop("readyToMerge")

        failing_ci = d.pop("failingCi")

        out_of_date = d.pop("outOfDate")

        green_behind_base = d.pop("greenBehindBase")

        nav_behind = d.pop("navBehind")

        nav_conflict = d.pop("navConflict")

        needs_review = d.pop("needsReview")

        auto_update = AutoUpdate.from_dict(d.pop("autoUpdate"))




        _milestone = d.pop("milestone", UNSET)
        milestone: PullRequestMilestone | Unset
        if isinstance(_milestone,  Unset):
            milestone = UNSET
        else:
            milestone = PullRequestMilestone.from_dict(_milestone)




        author_is_bot = d.pop("authorIsBot", UNSET)

        author_is_me = d.pop("authorIsMe", UNSET)

        first_contribution = d.pop("firstContribution", UNSET)

        queued_only = d.pop("queuedOnly", UNSET)

        conflict_confirmed = d.pop("conflictConfirmed", UNSET)

        conflict_files = cast(list[str], d.pop("conflictFiles", UNSET))


        _merge_queue_place = d.pop("mergeQueuePlace", UNSET)
        merge_queue_place: MergeQueuePlace | Unset
        if isinstance(_merge_queue_place,  Unset):
            merge_queue_place = UNSET
        else:
            merge_queue_place = MergeQueuePlace.from_dict(_merge_queue_place)




        _auto_rebase_requested_at = d.pop("autoRebaseRequestedAt", UNSET)
        auto_rebase_requested_at: datetime.datetime | Unset
        if isinstance(_auto_rebase_requested_at,  Unset):
            auto_rebase_requested_at = UNSET
        else:
            auto_rebase_requested_at = datetime.datetime.fromisoformat(_auto_rebase_requested_at)




        def _parse_bot_request(data: object) -> BotRequest | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                bot_request_type_1 = BotRequest.from_dict(data)



                return bot_request_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(BotRequest | None | Unset, data)

        bot_request = _parse_bot_request(d.pop("botRequest", UNSET))


        def _parse_update_request(data: object) -> None | Unset | UpdateRequest:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                update_request_type_1 = UpdateRequest.from_dict(data)



                return update_request_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UpdateRequest, data)

        update_request = _parse_update_request(d.pop("updateRequest", UNSET))


        def _parse_queued(data: object) -> None | QueuedAction | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                queued_type_1 = QueuedAction.from_dict(data)



                return queued_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | QueuedAction | Unset, data)

        queued = _parse_queued(d.pop("queued", UNSET))


        _approval = d.pop("approval", UNSET)
        approval: Approval | Unset
        if isinstance(_approval,  Unset):
            approval = UNSET
        else:
            approval = Approval.from_dict(_approval)




        rechecking = d.pop("rechecking", UNSET)

        pending_checks = cast(list[str], d.pop("pendingChecks", UNSET))


        _last_comment_at = d.pop("lastCommentAt", UNSET)
        last_comment_at: datetime.datetime | Unset
        if isinstance(_last_comment_at,  Unset):
            last_comment_at = UNSET
        else:
            last_comment_at = datetime.datetime.fromisoformat(_last_comment_at)




        last_comment_by = d.pop("lastCommentBy", UNSET)

        last_comment_is_me = d.pop("lastCommentIsMe", UNSET)

        comment_count = d.pop("commentCount", UNSET)

        auto_merge_enabled = d.pop("autoMergeEnabled", UNSET)

        auto_merge_held_by = d.pop("autoMergeHeldBy", UNSET)

        auto_merge_by_automation = d.pop("autoMergeByAutomation", UNSET)

        auto_merge_manager = d.pop("autoMergeManager", UNSET)

        base_requires_up_to_date = d.pop("baseRequiresUpToDate", UNSET)

        auto_merge_allowed = d.pop("autoMergeAllowed", UNSET)

        _merge_method = d.pop("mergeMethod", UNSET)
        merge_method: PullRequestMergeMethod | Unset
        if isinstance(_merge_method,  Unset):
            merge_method = UNSET
        else:
            merge_method = PullRequestMergeMethod(_merge_method)




        merge_deletes_branch = d.pop("mergeDeletesBranch", UNSET)

        _review = d.pop("review", UNSET)
        review: ReviewState | Unset
        if isinstance(_review,  Unset):
            review = UNSET
        else:
            review = ReviewState.from_dict(_review)




        _auto_merge = d.pop("autoMerge", UNSET)
        auto_merge: AutoMergeStatus | Unset
        if isinstance(_auto_merge,  Unset):
            auto_merge = UNSET
        else:
            auto_merge = AutoMergeStatus.from_dict(_auto_merge)




        _conflict_notice = d.pop("conflictNotice", UNSET)
        conflict_notice: Notice | Unset
        if isinstance(_conflict_notice,  Unset):
            conflict_notice = UNSET
        else:
            conflict_notice = Notice.from_dict(_conflict_notice)




        hidden = d.pop("hidden", UNSET)

        _hidden_until = d.pop("hiddenUntil", UNSET)
        hidden_until: datetime.datetime | Unset
        if isinstance(_hidden_until,  Unset):
            hidden_until = UNSET
        else:
            hidden_until = datetime.datetime.fromisoformat(_hidden_until)




        pull_request = cls(
            forge=forge,
            repo=repo,
            number=number,
            title=title,
            url=url,
            author=author,
            author_avatar_url=author_avatar_url,
            author_url=author_url,
            draft=draft,
            labels=labels,
            created_at=created_at,
            updated_at=updated_at,
            ci=ci,
            checks=checks,
            merge_status=merge_status,
            behind=behind,
            edited_by_others=edited_by_others,
            head_sha=head_sha,
            kind=kind,
            base_branch=base_branch,
            head_branch=head_branch,
            cross_repository=cross_repository,
            stack=stack,
            stacked_on=stacked_on,
            stack_children=stack_children,
            requested_reviewer_logins=requested_reviewer_logins,
            awaiting_workflow_approval=awaiting_workflow_approval,
            run_awaiting_approval=run_awaiting_approval,
            checks_incomplete=checks_incomplete,
            review_comments=review_comments,
            conversation_comments=conversation_comments,
            closes_issues=closes_issues,
            shipped_in=shipped_in,
            refs_issues=refs_issues,
            mentions_issues=mentions_issues,
            unresolved_threads=unresolved_threads,
            review_requested_from_me=review_requested_from_me,
            empty=empty,
            allowed_actions=allowed_actions,
            status=status,
            ready_to_merge=ready_to_merge,
            failing_ci=failing_ci,
            out_of_date=out_of_date,
            green_behind_base=green_behind_base,
            nav_behind=nav_behind,
            nav_conflict=nav_conflict,
            needs_review=needs_review,
            auto_update=auto_update,
            milestone=milestone,
            author_is_bot=author_is_bot,
            author_is_me=author_is_me,
            first_contribution=first_contribution,
            queued_only=queued_only,
            conflict_confirmed=conflict_confirmed,
            conflict_files=conflict_files,
            merge_queue_place=merge_queue_place,
            auto_rebase_requested_at=auto_rebase_requested_at,
            bot_request=bot_request,
            update_request=update_request,
            queued=queued,
            approval=approval,
            rechecking=rechecking,
            pending_checks=pending_checks,
            last_comment_at=last_comment_at,
            last_comment_by=last_comment_by,
            last_comment_is_me=last_comment_is_me,
            comment_count=comment_count,
            auto_merge_enabled=auto_merge_enabled,
            auto_merge_held_by=auto_merge_held_by,
            auto_merge_by_automation=auto_merge_by_automation,
            auto_merge_manager=auto_merge_manager,
            base_requires_up_to_date=base_requires_up_to_date,
            auto_merge_allowed=auto_merge_allowed,
            merge_method=merge_method,
            merge_deletes_branch=merge_deletes_branch,
            review=review,
            auto_merge=auto_merge,
            conflict_notice=conflict_notice,
            hidden=hidden,
            hidden_until=hidden_until,
        )


        pull_request.additional_properties = d
        return pull_request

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
