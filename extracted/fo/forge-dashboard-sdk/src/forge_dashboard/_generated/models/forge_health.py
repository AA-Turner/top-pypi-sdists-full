from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, BinaryIO, TextIO, TYPE_CHECKING, Generator

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

from ..models.forge import Forge
from ..models.forge_error_kind import ForgeErrorKind
from ..models.forge_health_cause import ForgeHealthCause
from ..models.forge_health_starting_reason import ForgeHealthStartingReason
from ..types import UNSET, Unset
from typing import cast
import datetime

if TYPE_CHECKING:
  from ..models.action_lock import ActionLock
  from ..models.failed_installation import FailedInstallation
  from ..models.forge_capabilities import ForgeCapabilities
  from ..models.forge_failure import ForgeFailure
  from ..models.forge_health_blocks_item import ForgeHealthBlocksItem
  from ..models.provider_status import ProviderStatus
  from ..models.rate_limit_budget import RateLimitBudget





T = TypeVar("T", bound="ForgeHealth")



@_attrs_define
class ForgeHealth:
    """ 
        Attributes:
            forge (Forge):
            reachable (bool): Whether the last refresh attempt against this forge succeeded.
            repo_count (int): Repositories with write access this forge reported.
            capabilities (ForgeCapabilities): What one forge can do, as facts a client reads instead of testing the forge's
                name. A forge this service learns to talk to is one more set of values here, so a client that reads these needs
                no change for it.
            starting (bool | Unset): True while the rows shown for this forge are the ones the last run
                saved and no fetch from the forge has answered in time since the
                server started, or since it began reading the forge again (see
                `startingReason`). `reachable` is then false and errorKind is absent: it
                is not in error, it has not been heard from. A first fetch that
                passes the scheduled deadline of three minutes, and a pass skipped
                behind it, leave this entry as it is, and the late answer is
                dropped. A refresh a person asked for stops waiting after one
                minute, but the fetch runs on and this entry stays until it
                answers. The first fetch that answers within the scheduled deadline
                replaces it. When three passes in a row have
                gone unanswered, counting deadline and skipped passes together,
                the flag and the "starting" cause go, and errorKind is
                "unreachable", with the saved rows and staleSince kept. While it is
                true a client says "starting up, showing data from 3 minutes ago",
                and never "unreachable".
            starting_reason (ForgeHealthStartingReason | Unset): Why the forge has not been heard from, present only while
                `starting` is true. "server_start" means the server has just
                started. "reconnect" means the server kept running and is reading
                the forge again, after a forge was connected or its settings
                changed. A settings change reads every forge again, so each one
                with saved rows that has not answered yet says "reconnect". A
                client words the two differently, and treats the rows and their
                actions the same way for both.
            cause (ForgeHealthCause | Unset): Why the rows shown for this forge are not from the latest read,
                while the forge is not down. "starting" is the same fact as
                the `starting` flag, and goes when that flag does: the rows are the
                ones the last run saved and no fetch from the forge has answered in
                time, for the reason `startingReason` gives.
                "slow" means the forge has not answered yet and is not counted as
                down. Either a refresh a person asked for stopped waiting after one
                minute and the fetch is still running, which counts as no miss, or
                a fetch hit the scheduled deadline of three minutes and the forge
                is held until three passes in a row have missed. The last good rows
                are held and the forge is still reachable. A forge never read
                before can be "slow" with no rows while its first fetch runs on.
                It then has no `rowsReadAt`, and a client must not read the
                missing rows as closed or gone, or offer actions for it.
                A fetch that runs on is applied as soon as it answers. Otherwise
                any later pass that does not miss clears the cause, including one
                that holds a 5xx or does not ask
                because the rate limit is spent or at its reserve. Absent when the
                rows are current, and when the forge is shown as down (see
                errorKind). A client words it, "slow to answer" or "starting up",
                and does not call the rows live.
            rows_read_at (datetime.datetime | Unset): Present only while `cause` is "slow": about when the held rows
                were read. It is normally the time of the last full read that
                answered, including one that could not read some repositories,
                whose rows are older. When webhook refreshes have made every
                repository current after a failed full refresh or a restart, it is
                the time of the last of those, and rows refreshed before it are
                older. A webhook may also have refreshed single repositories since,
                so some rows can be newer. `staleSince` is worked out the same way,
                with the same limits. `rowsReadAt` stays the same through further
                missed and skipped passes, and goes when `cause` does. `rowsReadAt`
                is not `staleSince`: the forge is still reachable, and nothing is
                locked. A client can say "slow to answer, showing data from 3
                minutes ago".
            refresh_held_until (datetime.datetime | Unset): Present while the server holds this forge's background refreshes
                back to keep what is left of a rate-limit budget for the person at
                the keyboard: a budget at or under its reserve. It is when the last
                of the budgets holding them resets, and background refreshes wait
                until then. A refresh the user asks for still runs. Absent when
                nothing is held, and while a spent budget is skipped, where
                `rateLimits[].resetsAt` already says when it comes back. The time
                may already be in the past by the time a client reads it: a client
                must not treat a past time as still held. A client must not
                promise a scheduled refresh before this time while it is ahead, and
                must not work the reserve out itself.
            stale_since (datetime.datetime | Unset): Present when the last refresh against this forge failed, or the
                forge has not been asked yet (see
                starting and startingReason), and the pull requests, issues and repos in the
                response are the last good ones, fetched at this time, instead of
                none. Cleared, with the forge reading as reachable again, once a
                webhook refresh has made every repo of the forge current, even
                while full refreshes keep failing. Absent when the data
                is current, and for a forge that has never fetched successfully,
                which has nothing to show. A hung forge does not hold back the
                others: a scheduled refresh waits three minutes for it and a
                refresh a person asked for waits one. Only the three minutes count
                against the forge. A fetch the person's refresh stopped waiting for
                runs on up to that limit, and the forge is not asked again
                meanwhile. A client can say "unreachable, showing
                data from 3 minutes ago".
            stale_repo_count (int | Unset): How many of the forge's repositories still show an earlier answer
                (those whose own `staleSince` is set), while `staleSince` is set.
                The rest were read since, by a webhook refresh. Omitted with
                `staleSince`, and omitted when the forge last answered with no
                repositories (nothing is old), so it never reads 0.
            freshest_read_at (datetime.datetime | Unset): When anything of the forge last read fine: the newest of
                `staleSince` and the last read of a single repository since, by a
                webhook refresh. It is `staleSince` itself when no repository has
                been read since. Set with `staleRepoCount`, and omitted with it.
                It can be later than `staleSince` while every repository is
                still old, when a webhook refresh read one before a full read
                failed, so it shows that some data is current only when
                `staleRepoCount` is below the number of repositories.
                With both a client can say "3 of 40 repositories are from 11:00,
                the rest are current". Worked out from a repository's read, never
                from an error.
            error (str | Unset): A human-readable explanation of the last failure, if reachable is false. Mapped from
                errorKind, not the raw underlying error text. Omitted when reachable.
            error_kind (ForgeErrorKind | Unset): Why a forge is unreachable, or why a write to it was rejected, as
                coarse as every forge this service talks to can agree on.
                "unreachable" is a request that got no response; "upstream_error" is
                the forge answering with a 5xx (a gateway timeout, say), and the
                status is in ForgeHealth.upstreamStatus. "unauthorized" covers both a
                bad token and a forbidden request; "not_found" usually means a wrong
                instance URL. "conflict" is only ever returned from a pull-request
                write — the forge reports the PR itself isn't currently mergeable.
                "signin_expired" is a read that needed the connected user's sign-in
                and had no usable token, so the person has to sign in again.
                "unknown" covers a signal this service doesn't recognize, rather than
                a guessed-at specific cause.
            upstream_status (int | Unset): The 5xx status the forge answered with, set only when errorKind is
                upstream_error. The forge is not shown as down until three fetches in a row have failed, whatever the cause,
                with the latest a 5xx, a timeout, a reset or a host resource fault; one failure among healthy ones changes
                nothing.
            failure (ForgeFailure | Unset): The facts about a forge's last failed or missed refresh. What kind of error it
                was is ForgeHealth.errorKind, once the forge is shown as down.
            rate_limits (list[RateLimitBudget] | Unset): The request budgets this forge reported on the last refresh, each
                named, so the page shows one entry per budget without knowing which forge has which. Omitted when none was
                reported.
            blocks (list[ForgeHealthBlocksItem] | Unset): What this forge's credential can't do, whether or not a pull
                request is on the board. `dependabot_unavailable` is listed when a "@dependabot" comment sent through the
                credential would be refused (a GitHub App with no usable linked account), with the same `message` as the block
                on a Dependabot pull request's `bot_rebase` and `bot_recreate`. Each host carries its own, and it reflects the
                credential, not whether the forge answered. Omitted when there is none.
            provider_status (ProviderStatus | Unset):
            failed_installations (list[FailedInstallation] | Unset): The GitHub App installations that did not answer this
                refresh while the forge itself did (reachable is true). Each one's pull requests and issues keep the last rows
                read, and the other installations load as usual. Set only for GitHub, and only when more than one installation
                is read. Omitted when every installation answered.
            action_lock (ActionLock | Unset): Which of the forge's actions can't run when this response is built,
                and why. Omitted when none are locked. It comes from the same rule as
                each pull request's `allowedActions`, so a client locks by this and
                not by `reachable`, which only says whether the last refresh
                succeeded.

                A refresh refused as `rate_limited` that reports its budgets locks
                only what the spent ones block, and the rows stay marked as an earlier
                answer by `staleSince`. A forge that did not answer, or refused
                without reporting a budget, locks everything.

                This is the forge as a whole. After a refresh that failed for an
                unknown reason it stays `all`, while a pull request in a repository
                read since (no `staleSince`) is not locked in its `allowedActions`.

                It is per entry in `forges`, which is one per host. A pull request
                names only its forge kind, so an action in `allowedActions` is locked
                only when every host of the kind locks it.
     """

    forge: Forge
    reachable: bool
    repo_count: int
    capabilities: ForgeCapabilities
    starting: bool | Unset = UNSET
    starting_reason: ForgeHealthStartingReason | Unset = UNSET
    cause: ForgeHealthCause | Unset = UNSET
    rows_read_at: datetime.datetime | Unset = UNSET
    refresh_held_until: datetime.datetime | Unset = UNSET
    stale_since: datetime.datetime | Unset = UNSET
    stale_repo_count: int | Unset = UNSET
    freshest_read_at: datetime.datetime | Unset = UNSET
    error: str | Unset = UNSET
    error_kind: ForgeErrorKind | Unset = UNSET
    upstream_status: int | Unset = UNSET
    failure: ForgeFailure | Unset = UNSET
    rate_limits: list[RateLimitBudget] | Unset = UNSET
    blocks: list[ForgeHealthBlocksItem] | Unset = UNSET
    provider_status: ProviderStatus | Unset = UNSET
    failed_installations: list[FailedInstallation] | Unset = UNSET
    action_lock: ActionLock | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)





    def to_dict(self) -> dict[str, Any]:
        from ..models.action_lock import ActionLock # noqa: PLC0415
        from ..models.failed_installation import FailedInstallation # noqa: PLC0415
        from ..models.forge_capabilities import ForgeCapabilities # noqa: PLC0415
        from ..models.forge_failure import ForgeFailure # noqa: PLC0415
        from ..models.forge_health_blocks_item import ForgeHealthBlocksItem # noqa: PLC0415
        from ..models.provider_status import ProviderStatus # noqa: PLC0415
        from ..models.rate_limit_budget import RateLimitBudget # noqa: PLC0415
        forge = self.forge.value

        reachable = self.reachable

        repo_count = self.repo_count

        capabilities = self.capabilities.to_dict()

        starting = self.starting

        starting_reason: str | Unset = UNSET
        if not isinstance(self.starting_reason, Unset):
            starting_reason = self.starting_reason.value


        cause: str | Unset = UNSET
        if not isinstance(self.cause, Unset):
            cause = self.cause.value


        rows_read_at: str | Unset = UNSET
        if not isinstance(self.rows_read_at, Unset):
            rows_read_at = self.rows_read_at.isoformat()

        refresh_held_until: str | Unset = UNSET
        if not isinstance(self.refresh_held_until, Unset):
            refresh_held_until = self.refresh_held_until.isoformat()

        stale_since: str | Unset = UNSET
        if not isinstance(self.stale_since, Unset):
            stale_since = self.stale_since.isoformat()

        stale_repo_count = self.stale_repo_count

        freshest_read_at: str | Unset = UNSET
        if not isinstance(self.freshest_read_at, Unset):
            freshest_read_at = self.freshest_read_at.isoformat()

        error = self.error

        error_kind: str | Unset = UNSET
        if not isinstance(self.error_kind, Unset):
            error_kind = self.error_kind.value


        upstream_status = self.upstream_status

        failure: dict[str, Any] | Unset = UNSET
        if not isinstance(self.failure, Unset):
            failure = self.failure.to_dict()

        rate_limits: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.rate_limits, Unset):
            rate_limits = []
            for rate_limits_item_data in self.rate_limits:
                rate_limits_item = rate_limits_item_data.to_dict()
                rate_limits.append(rate_limits_item)



        blocks: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.blocks, Unset):
            blocks = []
            for blocks_item_data in self.blocks:
                blocks_item = blocks_item_data.to_dict()
                blocks.append(blocks_item)



        provider_status: dict[str, Any] | Unset = UNSET
        if not isinstance(self.provider_status, Unset):
            provider_status = self.provider_status.to_dict()

        failed_installations: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.failed_installations, Unset):
            failed_installations = []
            for failed_installations_item_data in self.failed_installations:
                failed_installations_item = failed_installations_item_data.to_dict()
                failed_installations.append(failed_installations_item)



        action_lock: dict[str, Any] | Unset = UNSET
        if not isinstance(self.action_lock, Unset):
            action_lock = self.action_lock.to_dict()


        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({
            "forge": forge,
            "reachable": reachable,
            "repoCount": repo_count,
            "capabilities": capabilities,
        })
        if starting is not UNSET:
            field_dict["starting"] = starting
        if starting_reason is not UNSET:
            field_dict["startingReason"] = starting_reason
        if cause is not UNSET:
            field_dict["cause"] = cause
        if rows_read_at is not UNSET:
            field_dict["rowsReadAt"] = rows_read_at
        if refresh_held_until is not UNSET:
            field_dict["refreshHeldUntil"] = refresh_held_until
        if stale_since is not UNSET:
            field_dict["staleSince"] = stale_since
        if stale_repo_count is not UNSET:
            field_dict["staleRepoCount"] = stale_repo_count
        if freshest_read_at is not UNSET:
            field_dict["freshestReadAt"] = freshest_read_at
        if error is not UNSET:
            field_dict["error"] = error
        if error_kind is not UNSET:
            field_dict["errorKind"] = error_kind
        if upstream_status is not UNSET:
            field_dict["upstreamStatus"] = upstream_status
        if failure is not UNSET:
            field_dict["failure"] = failure
        if rate_limits is not UNSET:
            field_dict["rateLimits"] = rate_limits
        if blocks is not UNSET:
            field_dict["blocks"] = blocks
        if provider_status is not UNSET:
            field_dict["providerStatus"] = provider_status
        if failed_installations is not UNSET:
            field_dict["failedInstallations"] = failed_installations
        if action_lock is not UNSET:
            field_dict["actionLock"] = action_lock

        return field_dict



    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.action_lock import ActionLock # noqa: PLC0415
        from ..models.failed_installation import FailedInstallation # noqa: PLC0415
        from ..models.forge_capabilities import ForgeCapabilities # noqa: PLC0415
        from ..models.forge_failure import ForgeFailure # noqa: PLC0415
        from ..models.forge_health_blocks_item import ForgeHealthBlocksItem # noqa: PLC0415
        from ..models.provider_status import ProviderStatus # noqa: PLC0415
        from ..models.rate_limit_budget import RateLimitBudget # noqa: PLC0415
        d = dict(src_dict)
        forge = Forge(d.pop("forge"))




        reachable = d.pop("reachable")

        repo_count = d.pop("repoCount")

        capabilities = ForgeCapabilities.from_dict(d.pop("capabilities"))




        starting = d.pop("starting", UNSET)

        _starting_reason = d.pop("startingReason", UNSET)
        starting_reason: ForgeHealthStartingReason | Unset
        if isinstance(_starting_reason,  Unset):
            starting_reason = UNSET
        else:
            starting_reason = ForgeHealthStartingReason(_starting_reason)




        _cause = d.pop("cause", UNSET)
        cause: ForgeHealthCause | Unset
        if isinstance(_cause,  Unset):
            cause = UNSET
        else:
            cause = ForgeHealthCause(_cause)




        _rows_read_at = d.pop("rowsReadAt", UNSET)
        rows_read_at: datetime.datetime | Unset
        if isinstance(_rows_read_at,  Unset):
            rows_read_at = UNSET
        else:
            rows_read_at = datetime.datetime.fromisoformat(_rows_read_at)




        _refresh_held_until = d.pop("refreshHeldUntil", UNSET)
        refresh_held_until: datetime.datetime | Unset
        if isinstance(_refresh_held_until,  Unset):
            refresh_held_until = UNSET
        else:
            refresh_held_until = datetime.datetime.fromisoformat(_refresh_held_until)




        _stale_since = d.pop("staleSince", UNSET)
        stale_since: datetime.datetime | Unset
        if isinstance(_stale_since,  Unset):
            stale_since = UNSET
        else:
            stale_since = datetime.datetime.fromisoformat(_stale_since)




        stale_repo_count = d.pop("staleRepoCount", UNSET)

        _freshest_read_at = d.pop("freshestReadAt", UNSET)
        freshest_read_at: datetime.datetime | Unset
        if isinstance(_freshest_read_at,  Unset):
            freshest_read_at = UNSET
        else:
            freshest_read_at = datetime.datetime.fromisoformat(_freshest_read_at)




        error = d.pop("error", UNSET)

        _error_kind = d.pop("errorKind", UNSET)
        error_kind: ForgeErrorKind | Unset
        if isinstance(_error_kind,  Unset):
            error_kind = UNSET
        else:
            error_kind = ForgeErrorKind(_error_kind)




        upstream_status = d.pop("upstreamStatus", UNSET)

        _failure = d.pop("failure", UNSET)
        failure: ForgeFailure | Unset
        if isinstance(_failure,  Unset):
            failure = UNSET
        else:
            failure = ForgeFailure.from_dict(_failure)




        _rate_limits = d.pop("rateLimits", UNSET)
        rate_limits: list[RateLimitBudget] | Unset = UNSET
        if _rate_limits is not UNSET:
            rate_limits = []
            for rate_limits_item_data in _rate_limits:
                rate_limits_item = RateLimitBudget.from_dict(rate_limits_item_data)



                rate_limits.append(rate_limits_item)


        _blocks = d.pop("blocks", UNSET)
        blocks: list[ForgeHealthBlocksItem] | Unset = UNSET
        if _blocks is not UNSET:
            blocks = []
            for blocks_item_data in _blocks:
                blocks_item = ForgeHealthBlocksItem.from_dict(blocks_item_data)



                blocks.append(blocks_item)


        _provider_status = d.pop("providerStatus", UNSET)
        provider_status: ProviderStatus | Unset
        if isinstance(_provider_status,  Unset):
            provider_status = UNSET
        else:
            provider_status = ProviderStatus.from_dict(_provider_status)




        _failed_installations = d.pop("failedInstallations", UNSET)
        failed_installations: list[FailedInstallation] | Unset = UNSET
        if _failed_installations is not UNSET:
            failed_installations = []
            for failed_installations_item_data in _failed_installations:
                failed_installations_item = FailedInstallation.from_dict(failed_installations_item_data)



                failed_installations.append(failed_installations_item)


        _action_lock = d.pop("actionLock", UNSET)
        action_lock: ActionLock | Unset
        if isinstance(_action_lock,  Unset):
            action_lock = UNSET
        else:
            action_lock = ActionLock.from_dict(_action_lock)




        forge_health = cls(
            forge=forge,
            reachable=reachable,
            repo_count=repo_count,
            capabilities=capabilities,
            starting=starting,
            starting_reason=starting_reason,
            cause=cause,
            rows_read_at=rows_read_at,
            refresh_held_until=refresh_held_until,
            stale_since=stale_since,
            stale_repo_count=stale_repo_count,
            freshest_read_at=freshest_read_at,
            error=error,
            error_kind=error_kind,
            upstream_status=upstream_status,
            failure=failure,
            rate_limits=rate_limits,
            blocks=blocks,
            provider_status=provider_status,
            failed_installations=failed_installations,
            action_lock=action_lock,
        )


        forge_health.additional_properties = d
        return forge_health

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
