from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, BinaryIO, TextIO, TYPE_CHECKING, Generator

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

from ..models.forge import Forge
from ..types import UNSET, Unset
from typing import cast
import datetime






T = TypeVar("T", bound="ReleaseForge")



@_attrs_define
class ReleaseForge:
    """ 
        Attributes:
            forge (Forge):
            readable (bool): False when the dashboard's last refresh couldn't read the forge, or
                a repository's releases couldn't be read from it.
            last_read_at (datetime.datetime | Unset): When the server last got releases from this forge, by reading them
                or by webhook. Absent when it never has.
     """

    forge: Forge
    readable: bool
    last_read_at: datetime.datetime | Unset = UNSET





    def to_dict(self) -> dict[str, Any]:
        forge = self.forge.value

        readable = self.readable

        last_read_at: str | Unset = UNSET
        if not isinstance(self.last_read_at, Unset):
            last_read_at = self.last_read_at.isoformat()


        field_dict: dict[str, Any] = {}

        field_dict.update({
            "forge": forge,
            "readable": readable,
        })
        if last_read_at is not UNSET:
            field_dict["lastReadAt"] = last_read_at

        return field_dict



    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        forge = Forge(d.pop("forge"))




        readable = d.pop("readable")

        _last_read_at = d.pop("lastReadAt", UNSET)
        last_read_at: datetime.datetime | Unset
        if isinstance(_last_read_at,  Unset):
            last_read_at = UNSET
        else:
            last_read_at = datetime.datetime.fromisoformat(_last_read_at)




        release_forge = cls(
            forge=forge,
            readable=readable,
            last_read_at=last_read_at,
        )

        return release_forge

