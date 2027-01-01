from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, BinaryIO, TextIO, TYPE_CHECKING, Generator

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

from ..models.merge_queue_place_state import MergeQueuePlaceState
from ..types import UNSET, Unset
from typing import cast

if TYPE_CHECKING:
  from ..models.notice import Notice





T = TypeVar("T", bound="MergeQueuePlace")



@_attrs_define
class MergeQueuePlace:
    """ A pull request's place in its GitHub merge queue, or why it left the
    queue without merging. Absent on every other pull request.

        Attributes:
            state (MergeQueuePlaceState):
            position (int | Unset): The position GitHub gives a queued pull request.
            unmergeable (bool | Unset): GitHub says the queued pull request can't merge as it is.
            notice (Notice | Unset): A reason as a row shows it in a box: a title of a few words and one
                short line. A sentence that would name the forge says "the forge", and
                the page puts the forge's label in its place.
            reason (str | Unset): Why a dropped pull request left. `none` is GitHub giving no reason,
                `other` one this service doesn't know.
     """

    state: MergeQueuePlaceState
    position: int | Unset = UNSET
    unmergeable: bool | Unset = UNSET
    notice: Notice | Unset = UNSET
    reason: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)





    def to_dict(self) -> dict[str, Any]:
        from ..models.notice import Notice # noqa: PLC0415
        state = self.state.value

        position = self.position

        unmergeable = self.unmergeable

        notice: dict[str, Any] | Unset = UNSET
        if not isinstance(self.notice, Unset):
            notice = self.notice.to_dict()

        reason = self.reason


        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({
            "state": state,
        })
        if position is not UNSET:
            field_dict["position"] = position
        if unmergeable is not UNSET:
            field_dict["unmergeable"] = unmergeable
        if notice is not UNSET:
            field_dict["notice"] = notice
        if reason is not UNSET:
            field_dict["reason"] = reason

        return field_dict



    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.notice import Notice # noqa: PLC0415
        d = dict(src_dict)
        state = MergeQueuePlaceState(d.pop("state"))




        position = d.pop("position", UNSET)

        unmergeable = d.pop("unmergeable", UNSET)

        _notice = d.pop("notice", UNSET)
        notice: Notice | Unset
        if isinstance(_notice,  Unset):
            notice = UNSET
        else:
            notice = Notice.from_dict(_notice)




        reason = d.pop("reason", UNSET)

        merge_queue_place = cls(
            state=state,
            position=position,
            unmergeable=unmergeable,
            notice=notice,
            reason=reason,
        )


        merge_queue_place.additional_properties = d
        return merge_queue_place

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
