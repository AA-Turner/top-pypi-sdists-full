from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.status_page_post_state import StatusPagePostState
from ..types import UNSET, Unset

T = TypeVar("T", bound="StatusPagePostInput")


@_attrs_define
class StatusPagePostInput:
    """
    Attributes:
        title (str):
        body (str):
        state (StatusPagePostState | Unset):
    """

    title: str
    body: str
    state: StatusPagePostState | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        title = self.title

        body = self.body

        state: str | Unset = UNSET
        if not isinstance(self.state, Unset):
            state = self.state.value

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "title": title,
                "body": body,
            }
        )
        if state is not UNSET:
            field_dict["state"] = state

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        title = d.pop("title")

        body = d.pop("body")

        _state = d.pop("state", UNSET)
        state: StatusPagePostState | Unset
        if isinstance(_state, Unset):
            state = UNSET
        else:
            state = StatusPagePostState(_state)

        status_page_post_input = cls(
            title=title,
            body=body,
            state=state,
        )

        status_page_post_input.additional_properties = d
        return status_page_post_input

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
