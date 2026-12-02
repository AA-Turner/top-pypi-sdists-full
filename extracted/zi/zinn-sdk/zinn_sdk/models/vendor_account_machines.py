from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define

from ..models.vendor_account_machines_verdict import VendorAccountMachinesVerdict
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.vendor_account_machines_unowned_by_reason import VendorAccountMachinesUnownedByReason
    from ..models.vendor_account_machines_unowned_item import VendorAccountMachinesUnownedItem


T = TypeVar("T", bound="VendorAccountMachines")


@_attrs_define
class VendorAccountMachines:
    """Growth or runaway. On an account customer servers are placed on, every machine the vendor runs is matched to our
    server row and to a paying owner (good standing). `classified: false` means the machines were NOT matched (our own
    fleet account, or the listing failed; `detail` says which) and is never "no runaway". Read-only: nothing is
    destroyed automatically. Empty object when the reading predates this field.

        Attributes:
            classified (bool | Unset):
            detail (str | Unset):
            machines (int | Unset): Machines the vendor runs on the account.
            paying (int | Unset): Machines matched to a live server of an org in good standing.
            new_paying_this_month (int | Unset): Paying servers created this calendar month (the growth signal).
            unowned_count (int | Unset): Machines with no paying owner (the runaway signal); exact even when the list is
                capped.
            unowned_by_reason (VendorAccountMachinesUnownedByReason | Unset): Counts per reason (no_record, cancelled,
                not_paying, test).
            unowned (list[VendorAccountMachinesUnownedItem] | Unset): The evidence, at most 50 machines.
            verdict (VendorAccountMachinesVerdict | Unset):
    """

    classified: bool | Unset = UNSET
    detail: str | Unset = UNSET
    machines: int | Unset = UNSET
    paying: int | Unset = UNSET
    new_paying_this_month: int | Unset = UNSET
    unowned_count: int | Unset = UNSET
    unowned_by_reason: VendorAccountMachinesUnownedByReason | Unset = UNSET
    unowned: list[VendorAccountMachinesUnownedItem] | Unset = UNSET
    verdict: VendorAccountMachinesVerdict | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        classified = self.classified

        detail = self.detail

        machines = self.machines

        paying = self.paying

        new_paying_this_month = self.new_paying_this_month

        unowned_count = self.unowned_count

        unowned_by_reason: dict[str, Any] | Unset = UNSET
        if not isinstance(self.unowned_by_reason, Unset):
            unowned_by_reason = self.unowned_by_reason.to_dict()

        unowned: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.unowned, Unset):
            unowned = []
            for unowned_item_data in self.unowned:
                unowned_item = unowned_item_data.to_dict()
                unowned.append(unowned_item)

        verdict: str | Unset = UNSET
        if not isinstance(self.verdict, Unset):
            verdict = self.verdict.value

        field_dict: dict[str, Any] = {}

        field_dict.update({})
        if classified is not UNSET:
            field_dict["classified"] = classified
        if detail is not UNSET:
            field_dict["detail"] = detail
        if machines is not UNSET:
            field_dict["machines"] = machines
        if paying is not UNSET:
            field_dict["paying"] = paying
        if new_paying_this_month is not UNSET:
            field_dict["new_paying_this_month"] = new_paying_this_month
        if unowned_count is not UNSET:
            field_dict["unowned_count"] = unowned_count
        if unowned_by_reason is not UNSET:
            field_dict["unowned_by_reason"] = unowned_by_reason
        if unowned is not UNSET:
            field_dict["unowned"] = unowned
        if verdict is not UNSET:
            field_dict["verdict"] = verdict

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.vendor_account_machines_unowned_by_reason import VendorAccountMachinesUnownedByReason  # noqa: PLC0415
        from ..models.vendor_account_machines_unowned_item import VendorAccountMachinesUnownedItem  # noqa: PLC0415

        d = dict(src_dict)
        classified = d.pop("classified", UNSET)

        detail = d.pop("detail", UNSET)

        machines = d.pop("machines", UNSET)

        paying = d.pop("paying", UNSET)

        new_paying_this_month = d.pop("new_paying_this_month", UNSET)

        unowned_count = d.pop("unowned_count", UNSET)

        _unowned_by_reason = d.pop("unowned_by_reason", UNSET)
        unowned_by_reason: VendorAccountMachinesUnownedByReason | Unset
        if isinstance(_unowned_by_reason, Unset):
            unowned_by_reason = UNSET
        else:
            unowned_by_reason = VendorAccountMachinesUnownedByReason.from_dict(_unowned_by_reason)

        _unowned = d.pop("unowned", UNSET)
        unowned: list[VendorAccountMachinesUnownedItem] | Unset = UNSET
        if _unowned is not UNSET:
            unowned = []
            for unowned_item_data in _unowned:
                unowned_item = VendorAccountMachinesUnownedItem.from_dict(unowned_item_data)

                unowned.append(unowned_item)

        _verdict = d.pop("verdict", UNSET)
        verdict: VendorAccountMachinesVerdict | Unset
        if isinstance(_verdict, Unset):
            verdict = UNSET
        else:
            verdict = VendorAccountMachinesVerdict(_verdict)

        vendor_account_machines = cls(
            classified=classified,
            detail=detail,
            machines=machines,
            paying=paying,
            new_paying_this_month=new_paying_this_month,
            unowned_count=unowned_count,
            unowned_by_reason=unowned_by_reason,
            unowned=unowned,
            verdict=verdict,
        )

        return vendor_account_machines
