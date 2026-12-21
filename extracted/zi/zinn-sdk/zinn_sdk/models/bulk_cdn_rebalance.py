from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define

if TYPE_CHECKING:
    from ..models.bulk_cdn_rebalance_after import BulkCdnRebalanceAfter
    from ..models.bulk_cdn_rebalance_before import BulkCdnRebalanceBefore
    from ..models.bulk_cdn_rebalance_jobs_item import BulkCdnRebalanceJobsItem
    from ..models.bulk_cdn_rebalance_moves_item import BulkCdnRebalanceMovesItem
    from ..models.bulk_cdn_rebalance_skipped import BulkCdnRebalanceSkipped


T = TypeVar("T", bound="BulkCdnRebalance")


@_attrs_define
class BulkCdnRebalance:
    """A re-balance plan for one org's footprint-free sites. Nothing has moved.

    Attributes:
        org_id (UUID):
        checked (int): The org's footprint-free sites looked at.
        eligible (int): Of those, how many sit on a pool network their plan includes.
        skipped (BulkCdnRebalanceSkipped): Sites not in the plan, by reason - `not_pool` (own CDN account, passthrough,
            the host's edge, or a network the plan does not include), `no_edge` (no edge yet), `no_other_network` (shares an
            account but its plan offers no other network).
        shared_accounts (int): Pool accounts holding more than one of the org's sites today.
        before (BulkCdnRebalanceBefore): Sites per network today.
        after (BulkCdnRebalanceAfter): Sites per network once every proposed move has run.
        job_bound (int): The most site ids one `POST /v1/bulk-jobs` may name; split larger groups.
        moves (list[BulkCdnRebalanceMovesItem]):
        jobs (list[BulkCdnRebalanceJobsItem]): The moves grouped by destination network, one `cdn_move` job each.
    """

    org_id: UUID
    checked: int
    eligible: int
    skipped: BulkCdnRebalanceSkipped
    shared_accounts: int
    before: BulkCdnRebalanceBefore
    after: BulkCdnRebalanceAfter
    job_bound: int
    moves: list[BulkCdnRebalanceMovesItem]
    jobs: list[BulkCdnRebalanceJobsItem]

    def to_dict(self) -> dict[str, Any]:
        org_id = str(self.org_id)

        checked = self.checked

        eligible = self.eligible

        skipped = self.skipped.to_dict()

        shared_accounts = self.shared_accounts

        before = self.before.to_dict()

        after = self.after.to_dict()

        job_bound = self.job_bound

        moves = []
        for moves_item_data in self.moves:
            moves_item = moves_item_data.to_dict()
            moves.append(moves_item)

        jobs = []
        for jobs_item_data in self.jobs:
            jobs_item = jobs_item_data.to_dict()
            jobs.append(jobs_item)

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "org_id": org_id,
                "checked": checked,
                "eligible": eligible,
                "skipped": skipped,
                "shared_accounts": shared_accounts,
                "before": before,
                "after": after,
                "job_bound": job_bound,
                "moves": moves,
                "jobs": jobs,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.bulk_cdn_rebalance_after import BulkCdnRebalanceAfter  # noqa: PLC0415
        from ..models.bulk_cdn_rebalance_before import BulkCdnRebalanceBefore  # noqa: PLC0415
        from ..models.bulk_cdn_rebalance_jobs_item import BulkCdnRebalanceJobsItem  # noqa: PLC0415
        from ..models.bulk_cdn_rebalance_moves_item import BulkCdnRebalanceMovesItem  # noqa: PLC0415
        from ..models.bulk_cdn_rebalance_skipped import BulkCdnRebalanceSkipped  # noqa: PLC0415

        d = dict(src_dict)
        org_id = UUID(d.pop("org_id"))

        checked = d.pop("checked")

        eligible = d.pop("eligible")

        skipped = BulkCdnRebalanceSkipped.from_dict(d.pop("skipped"))

        shared_accounts = d.pop("shared_accounts")

        before = BulkCdnRebalanceBefore.from_dict(d.pop("before"))

        after = BulkCdnRebalanceAfter.from_dict(d.pop("after"))

        job_bound = d.pop("job_bound")

        moves = []
        _moves = d.pop("moves")
        for moves_item_data in _moves:
            moves_item = BulkCdnRebalanceMovesItem.from_dict(moves_item_data)

            moves.append(moves_item)

        jobs = []
        _jobs = d.pop("jobs")
        for jobs_item_data in _jobs:
            jobs_item = BulkCdnRebalanceJobsItem.from_dict(jobs_item_data)

            jobs.append(jobs_item)

        bulk_cdn_rebalance = cls(
            org_id=org_id,
            checked=checked,
            eligible=eligible,
            skipped=skipped,
            shared_accounts=shared_accounts,
            before=before,
            after=after,
            job_bound=job_bound,
            moves=moves,
            jobs=jobs,
        )

        return bulk_cdn_rebalance
