from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.staff_site_deletion_outcome import StaffSiteDeletionOutcome

if TYPE_CHECKING:
    from ..models.site_deletion import SiteDeletion


T = TypeVar("T", bound="StaffSiteDeletion")


@_attrs_define
class StaffSiteDeletion:
    """
    Attributes:
        outcome (StaffSiteDeletionOutcome): `requested` — a fresh request, immediate or scheduled (`deletion.state` says
            which). `rearmed` — the site was already `deleting` and its stalled teardown was started again.
        deletion (SiteDeletion): The deletion lifecycle of one site, as the customer's danger zone renders it.

            The grace period is a **row**, not a timer nobody can see: what was typed, who asked, when it fires. During it
            the site is not suspended — it serves normally, so a customer who changes their mind loses nothing by waiting.
    """

    outcome: StaffSiteDeletionOutcome
    deletion: SiteDeletion
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        outcome = self.outcome.value

        deletion = self.deletion.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "outcome": outcome,
                "deletion": deletion,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.site_deletion import SiteDeletion  # noqa: PLC0415

        d = dict(src_dict)
        outcome = StaffSiteDeletionOutcome(d.pop("outcome"))

        deletion = SiteDeletion.from_dict(d.pop("deletion"))

        staff_site_deletion = cls(
            outcome=outcome,
            deletion=deletion,
        )

        staff_site_deletion.additional_properties = d
        return staff_site_deletion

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
