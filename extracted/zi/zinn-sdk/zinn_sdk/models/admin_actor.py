from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.admin_actor_kind import AdminActorKind

T = TypeVar("T", bound="AdminActor")


@_attrs_define
class AdminActor:
    """One accountable-actor reference, resolved. `kind` is the field that carries the distinction the screen needs and
    `label` alone cannot: `user`, `apikey` and `org` mean the reference resolved and `label` names it; `system` means
    the value was never an id (`workflow`, `system`) and `label` repeats it verbatim; `unknown` means it IS an id and no
    row matches it — a deleted colleague, a revoked key, an id from another environment. An unresolvable reference is
    returned as an `unknown` ROW and is never omitted, because a screen that renders nothing where an actor exists reads
    as "nobody did this".

        Attributes:
            ref (str): The reference exactly as it was supplied.
            kind (AdminActorKind):
            label (str): What to show an operator — a user's email address, an API key's name, or the literal for a `system`
                reference. Empty for `unknown`, which is the signal to fall back to the raw reference rather than to render a
                blank cell.
            name (str): The person's display name where one is set; empty otherwise.
    """

    ref: str
    kind: AdminActorKind
    label: str
    name: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        ref = self.ref

        kind = self.kind.value

        label = self.label

        name = self.name

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "ref": ref,
                "kind": kind,
                "label": label,
                "name": name,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        ref = d.pop("ref")

        kind = AdminActorKind(d.pop("kind"))

        label = d.pop("label")

        name = d.pop("name")

        admin_actor = cls(
            ref=ref,
            kind=kind,
            label=label,
            name=name,
        )

        admin_actor.additional_properties = d
        return admin_actor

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
