from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, BinaryIO, TextIO, TYPE_CHECKING, Generator

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

from typing import cast

if TYPE_CHECKING:
  from ..models.milestone_counts_due import MilestoneCountsDue
  from ..models.milestone_counts_forge import MilestoneCountsForge
  from ..models.milestone_counts_state import MilestoneCountsState





T = TypeVar("T", bound="MilestoneCounts")



@_attrs_define
class MilestoneCounts:
    """ How many milestones each filter choice would leave under all the other
    filters. Only with a page.

        Attributes:
            state (MilestoneCountsState):
            due (MilestoneCountsDue):
            forge (MilestoneCountsForge): `all`, and one figure for each forge that has a milestone with no
                filter at all, which stays at 0 when the filters leave it none.
     """

    state: MilestoneCountsState
    due: MilestoneCountsDue
    forge: MilestoneCountsForge





    def to_dict(self) -> dict[str, Any]:
        from ..models.milestone_counts_due import MilestoneCountsDue # noqa: PLC0415
        from ..models.milestone_counts_forge import MilestoneCountsForge # noqa: PLC0415
        from ..models.milestone_counts_state import MilestoneCountsState # noqa: PLC0415
        state = self.state.to_dict()

        due = self.due.to_dict()

        forge = self.forge.to_dict()


        field_dict: dict[str, Any] = {}

        field_dict.update({
            "state": state,
            "due": due,
            "forge": forge,
        })

        return field_dict



    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.milestone_counts_due import MilestoneCountsDue # noqa: PLC0415
        from ..models.milestone_counts_forge import MilestoneCountsForge # noqa: PLC0415
        from ..models.milestone_counts_state import MilestoneCountsState # noqa: PLC0415
        d = dict(src_dict)
        state = MilestoneCountsState.from_dict(d.pop("state"))




        due = MilestoneCountsDue.from_dict(d.pop("due"))




        forge = MilestoneCountsForge.from_dict(d.pop("forge"))




        milestone_counts = cls(
            state=state,
            due=due,
            forge=forge,
        )

        return milestone_counts

