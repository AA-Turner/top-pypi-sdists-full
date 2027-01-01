from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, BinaryIO, TextIO, TYPE_CHECKING, Generator

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

from ..models.forge import Forge
from typing import cast

if TYPE_CHECKING:
  from ..models.forge_capabilities import ForgeCapabilities





T = TypeVar("T", bound="ConnectedForge")



@_attrs_define
class ConnectedForge:
    """ 
        Attributes:
            forge (Forge):
            capabilities (ForgeCapabilities): What one forge can do, as facts a client reads instead of testing the forge's
                name. A forge this service learns to talk to is one more set of values here, so a client that reads these needs
                no change for it.
     """

    forge: Forge
    capabilities: ForgeCapabilities
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)





    def to_dict(self) -> dict[str, Any]:
        from ..models.forge_capabilities import ForgeCapabilities # noqa: PLC0415
        forge = self.forge.value

        capabilities = self.capabilities.to_dict()


        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({
            "forge": forge,
            "capabilities": capabilities,
        })

        return field_dict



    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.forge_capabilities import ForgeCapabilities # noqa: PLC0415
        d = dict(src_dict)
        forge = Forge(d.pop("forge"))




        capabilities = ForgeCapabilities.from_dict(d.pop("capabilities"))




        connected_forge = cls(
            forge=forge,
            capabilities=capabilities,
        )


        connected_forge.additional_properties = d
        return connected_forge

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
