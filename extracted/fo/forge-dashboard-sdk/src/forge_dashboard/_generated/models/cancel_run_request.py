from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, BinaryIO, TextIO, TYPE_CHECKING, Generator

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

from ..models.forge import Forge
from ..types import UNSET, Unset






T = TypeVar("T", bound="CancelRunRequest")



@_attrs_define
class CancelRunRequest:
    """ 
        Attributes:
            forge (Forge):
            full_name (str): The repository, as "owner/repo".
            run_id (int): The workflow run to cancel, from a check's `runId`.
            number (int | Unset): The pull request the cancel was made from, if it was made from
                one. The server reads it again with what the repository shows as
                running, even when it isn't shown as running yet. Left out when the
                cancel came from a default branch.
     """

    forge: Forge
    full_name: str
    run_id: int
    number: int | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)





    def to_dict(self) -> dict[str, Any]:
        forge = self.forge.value

        full_name = self.full_name

        run_id = self.run_id

        number = self.number


        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({
            "forge": forge,
            "fullName": full_name,
            "runId": run_id,
        })
        if number is not UNSET:
            field_dict["number"] = number

        return field_dict



    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        forge = Forge(d.pop("forge"))




        full_name = d.pop("fullName")

        run_id = d.pop("runId")

        number = d.pop("number", UNSET)

        cancel_run_request = cls(
            forge=forge,
            full_name=full_name,
            run_id=run_id,
            number=number,
        )


        cancel_run_request.additional_properties = d
        return cancel_run_request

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
