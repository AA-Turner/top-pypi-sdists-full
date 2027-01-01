from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, BinaryIO, Generator, TextIO, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.definition_kind import DefinitionKind
from ..models.definition_op import DefinitionOp
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.definition_change_after import DefinitionChangeAfter
    from ..models.definition_change_before import DefinitionChangeBefore


T = TypeVar("T", bound="DefinitionChange")


@_attrs_define
class DefinitionChange:
    """A change of a definition of an entity.

    Attributes:
        version (int): The workspace's schema version it made.
        entity (str): An entity's key: a snake_case word, its instances' entity, never changed; a workspace's starts
            with `x_`.
        kind (DefinitionKind): What a change changed.
        id (str): The definition's ID (`ent_…`, `prp_…`, `rel_…`): a replaced one has a new ID.
        op (DefinitionOp): How a definition changed.
        at (datetime.datetime):
        before (DefinitionChangeBefore | Unset): The definition as stored before (none for a creation): its columns,
            camelCase.
        after (DefinitionChangeAfter | Unset): The definition as stored after (none for a deletion).
    """

    version: int
    entity: str
    kind: DefinitionKind
    id: str
    op: DefinitionOp
    at: datetime.datetime
    before: DefinitionChangeBefore | Unset = UNSET
    after: DefinitionChangeAfter | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.definition_change_after import DefinitionChangeAfter  # noqa: PLC0415
        from ..models.definition_change_before import DefinitionChangeBefore  # noqa: PLC0415

        version = self.version

        entity = self.entity

        kind = self.kind.value

        id = self.id

        op = self.op.value

        at = self.at.isoformat()

        before: dict[str, Any] | Unset = UNSET
        if not isinstance(self.before, Unset):
            before = self.before.to_dict()

        after: dict[str, Any] | Unset = UNSET
        if not isinstance(self.after, Unset):
            after = self.after.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "version": version,
                "entity": entity,
                "kind": kind,
                "id": id,
                "op": op,
                "at": at,
            }
        )
        if before is not UNSET:
            field_dict["before"] = before
        if after is not UNSET:
            field_dict["after"] = after

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.definition_change_after import DefinitionChangeAfter  # noqa: PLC0415
        from ..models.definition_change_before import DefinitionChangeBefore  # noqa: PLC0415

        d = dict(src_dict)
        version = d.pop("version")

        entity = d.pop("entity")

        kind = DefinitionKind(d.pop("kind"))

        id = d.pop("id")

        op = DefinitionOp(d.pop("op"))

        at = datetime.datetime.fromisoformat(d.pop("at"))

        _before = d.pop("before", UNSET)
        before: DefinitionChangeBefore | Unset
        if isinstance(_before, Unset):
            before = UNSET
        else:
            before = DefinitionChangeBefore.from_dict(_before)

        _after = d.pop("after", UNSET)
        after: DefinitionChangeAfter | Unset
        if isinstance(_after, Unset):
            after = UNSET
        else:
            after = DefinitionChangeAfter.from_dict(_after)

        definition_change = cls(
            version=version,
            entity=entity,
            kind=kind,
            id=id,
            op=op,
            at=at,
            before=before,
            after=after,
        )

        definition_change.additional_properties = d
        return definition_change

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
