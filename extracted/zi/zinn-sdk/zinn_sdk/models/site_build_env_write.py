from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.site_build_env_write_variables import SiteBuildEnvWriteVariables


T = TypeVar("T", bound="SiteBuildEnvWrite")


@_attrs_define
class SiteBuildEnvWrite:
    """The site's whole build environment after this call: `variables` are the ones being SET, `keep` names the ones to
    retain with the value already stored, and anything in NEITHER list is deleted. `keep` exists because the store is
    write-only — no endpoint returns a value, so a form cannot send back the values it is not changing, and "unchanged"
    therefore has to be stated rather than inferred from omission. That leaves omission free to mean delete, which plain
    merge semantics can never express.

        Attributes:
            variables (SiteBuildEnvWriteVariables): Name to new value, for the variables being set or replaced. A mapping
                rather than a list of key/value objects because a mapping cannot express a duplicate name — two rows with one
                name is a state a form can produce and nobody can see which won.
            keep (list[str] | Unset): Names to retain unchanged. A name here that the store does not hold is ignored rather
                than refused — it means the variable was deleted elsewhere, and failing the whole save over it would leave the
                customer unable to save anything. A name in BOTH lists is refused.
    """

    variables: SiteBuildEnvWriteVariables
    keep: list[str] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        variables = self.variables.to_dict()

        keep: list[str] | Unset = UNSET
        if not isinstance(self.keep, Unset):
            keep = self.keep

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "variables": variables,
            }
        )
        if keep is not UNSET:
            field_dict["keep"] = keep

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.site_build_env_write_variables import SiteBuildEnvWriteVariables  # noqa: PLC0415

        d = dict(src_dict)
        variables = SiteBuildEnvWriteVariables.from_dict(d.pop("variables"))

        keep = cast(list[str], d.pop("keep", UNSET))

        site_build_env_write = cls(
            variables=variables,
            keep=keep,
        )

        site_build_env_write.additional_properties = d
        return site_build_env_write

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
