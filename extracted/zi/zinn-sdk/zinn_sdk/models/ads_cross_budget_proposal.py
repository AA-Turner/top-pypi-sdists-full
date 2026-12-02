from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ads_cross_budget_proposal_blocked import AdsCrossBudgetProposalBlocked
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.ads_cross_budget_move import AdsCrossBudgetMove
    from ..models.ads_cross_budget_proposal_targets import AdsCrossBudgetProposalTargets
    from ..models.ads_cross_budget_proposal_why import AdsCrossBudgetProposalWhy


T = TypeVar("T", bound="AdsCrossBudgetProposal")


@_attrs_define
class AdsCrossBudgetProposal:
    """
    Attributes:
        targets (AdsCrossBudgetProposalTargets): The new monthly ceiling (minor units) per connection id; absent = left
            alone.
        moves (list[AdsCrossBudgetMove]):
        blocked (AdsCrossBudgetProposalBlocked):
        why (AdsCrossBudgetProposalWhy | Unset): za-208 — per connection id, why it gets what it gets (absent on a
            proposal made before the brief existed).
    """

    targets: AdsCrossBudgetProposalTargets
    moves: list[AdsCrossBudgetMove]
    blocked: AdsCrossBudgetProposalBlocked
    why: AdsCrossBudgetProposalWhy | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        targets = self.targets.to_dict()

        moves = []
        for moves_item_data in self.moves:
            moves_item = moves_item_data.to_dict()
            moves.append(moves_item)

        blocked = self.blocked.value

        why: dict[str, Any] | Unset = UNSET
        if not isinstance(self.why, Unset):
            why = self.why.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "targets": targets,
                "moves": moves,
                "blocked": blocked,
            }
        )
        if why is not UNSET:
            field_dict["why"] = why

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ads_cross_budget_move import AdsCrossBudgetMove  # noqa: PLC0415
        from ..models.ads_cross_budget_proposal_targets import AdsCrossBudgetProposalTargets  # noqa: PLC0415
        from ..models.ads_cross_budget_proposal_why import AdsCrossBudgetProposalWhy  # noqa: PLC0415

        d = dict(src_dict)
        targets = AdsCrossBudgetProposalTargets.from_dict(d.pop("targets"))

        moves = []
        _moves = d.pop("moves")
        for moves_item_data in _moves:
            moves_item = AdsCrossBudgetMove.from_dict(moves_item_data)

            moves.append(moves_item)

        blocked = AdsCrossBudgetProposalBlocked(d.pop("blocked"))

        _why = d.pop("why", UNSET)
        why: AdsCrossBudgetProposalWhy | Unset
        if isinstance(_why, Unset):
            why = UNSET
        else:
            why = AdsCrossBudgetProposalWhy.from_dict(_why)

        ads_cross_budget_proposal = cls(
            targets=targets,
            moves=moves,
            blocked=blocked,
            why=why,
        )

        ads_cross_budget_proposal.additional_properties = d
        return ads_cross_budget_proposal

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
