from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ads_google_change_actor import AdsGoogleChangeActor
from ..models.ads_google_change_operation import AdsGoogleChangeOperation
from ..models.ads_google_change_verdict import AdsGoogleChangeVerdict

if TYPE_CHECKING:
    from ..models.ads_google_change_new import AdsGoogleChangeNew
    from ..models.ads_google_change_old import AdsGoogleChangeOld
    from ..models.ads_google_change_undo_type_1 import AdsGoogleChangeUndoType1


T = TypeVar("T", bound="AdsGoogleChange")


@_attrs_define
class AdsGoogleChange:
    """
    Attributes:
        id (UUID):
        changed_at (datetime.datetime):
        actor (AdsGoogleChangeActor):
        client_type (str):
        resource_type (str):
        resource_name (str):
        operation (AdsGoogleChangeOperation):
        changed_fields (list[str]):
        old (AdsGoogleChangeOld):
        new (AdsGoogleChangeNew):
        action_class (str):
        verdict (AdsGoogleChangeVerdict):
        reasons (list[str]):
        undoable (bool):
        undo (AdsGoogleChangeUndoType1 | None):
    """

    id: UUID
    changed_at: datetime.datetime
    actor: AdsGoogleChangeActor
    client_type: str
    resource_type: str
    resource_name: str
    operation: AdsGoogleChangeOperation
    changed_fields: list[str]
    old: AdsGoogleChangeOld
    new: AdsGoogleChangeNew
    action_class: str
    verdict: AdsGoogleChangeVerdict
    reasons: list[str]
    undoable: bool
    undo: AdsGoogleChangeUndoType1 | None
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.ads_google_change_undo_type_1 import AdsGoogleChangeUndoType1  # noqa: PLC0415

        id = str(self.id)

        changed_at = self.changed_at.isoformat()

        actor = self.actor.value

        client_type = self.client_type

        resource_type = self.resource_type

        resource_name = self.resource_name

        operation = self.operation.value

        changed_fields = self.changed_fields

        old = self.old.to_dict()

        new = self.new.to_dict()

        action_class = self.action_class

        verdict = self.verdict.value

        reasons = self.reasons

        undoable = self.undoable

        undo: dict[str, Any] | None
        if isinstance(self.undo, AdsGoogleChangeUndoType1):
            undo = self.undo.to_dict()
        else:
            undo = self.undo

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "changed_at": changed_at,
                "actor": actor,
                "client_type": client_type,
                "resource_type": resource_type,
                "resource_name": resource_name,
                "operation": operation,
                "changed_fields": changed_fields,
                "old": old,
                "new": new,
                "action_class": action_class,
                "verdict": verdict,
                "reasons": reasons,
                "undoable": undoable,
                "undo": undo,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ads_google_change_new import AdsGoogleChangeNew  # noqa: PLC0415
        from ..models.ads_google_change_old import AdsGoogleChangeOld  # noqa: PLC0415
        from ..models.ads_google_change_undo_type_1 import AdsGoogleChangeUndoType1  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        changed_at = datetime.datetime.fromisoformat(d.pop("changed_at"))

        actor = AdsGoogleChangeActor(d.pop("actor"))

        client_type = d.pop("client_type")

        resource_type = d.pop("resource_type")

        resource_name = d.pop("resource_name")

        operation = AdsGoogleChangeOperation(d.pop("operation"))

        changed_fields = cast(list[str], d.pop("changed_fields"))

        old = AdsGoogleChangeOld.from_dict(d.pop("old"))

        new = AdsGoogleChangeNew.from_dict(d.pop("new"))

        action_class = d.pop("action_class")

        verdict = AdsGoogleChangeVerdict(d.pop("verdict"))

        reasons = cast(list[str], d.pop("reasons"))

        undoable = d.pop("undoable")

        def _parse_undo(data: object) -> AdsGoogleChangeUndoType1 | None:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                undo_type_1 = AdsGoogleChangeUndoType1.from_dict(data)

                return undo_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(AdsGoogleChangeUndoType1 | None, data)

        undo = _parse_undo(d.pop("undo"))

        ads_google_change = cls(
            id=id,
            changed_at=changed_at,
            actor=actor,
            client_type=client_type,
            resource_type=resource_type,
            resource_name=resource_name,
            operation=operation,
            changed_fields=changed_fields,
            old=old,
            new=new,
            action_class=action_class,
            verdict=verdict,
            reasons=reasons,
            undoable=undoable,
            undo=undo,
        )

        ads_google_change.additional_properties = d
        return ads_google_change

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
