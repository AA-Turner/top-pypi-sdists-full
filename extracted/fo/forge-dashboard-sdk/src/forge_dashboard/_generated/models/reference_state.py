from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, BinaryIO, TextIO, TYPE_CHECKING, Generator

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

from ..models.forge import Forge
from ..models.reference_state_state import ReferenceStateState






T = TypeVar("T", bound="ReferenceState")



@_attrs_define
class ReferenceState:
    """ 
        Attributes:
            forge (Forge):
            repo (str):
            number (int):
            state (ReferenceStateState): `unknown` is an item the server holds nothing current about. It is
                not a state of the item, and a reader draws it as open.
     """

    forge: Forge
    repo: str
    number: int
    state: ReferenceStateState
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)





    def to_dict(self) -> dict[str, Any]:
        forge = self.forge.value

        repo = self.repo

        number = self.number

        state = self.state.value


        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({
            "forge": forge,
            "repo": repo,
            "number": number,
            "state": state,
        })

        return field_dict



    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        forge = Forge(d.pop("forge"))




        repo = d.pop("repo")

        number = d.pop("number")

        state = ReferenceStateState(d.pop("state"))




        reference_state = cls(
            forge=forge,
            repo=repo,
            number=number,
            state=state,
        )


        reference_state.additional_properties = d
        return reference_state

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
