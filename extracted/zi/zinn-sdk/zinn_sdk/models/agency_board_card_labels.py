from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.agency_board_actor import AgencyBoardActor


T = TypeVar("T", bound="AgencyBoardCardLabels")


@_attrs_define
class AgencyBoardCardLabels:
    """
    Attributes:
        label_ids (list[UUID]): The COMPLETE set the card should wear afterwards — this replaces, it does not add. An
            empty array takes every label off, which is why the array may be empty: an add/remove pair could not express
            "remove the last one" in a single request, and the picker is one interaction.
        created_by (AgencyBoardActor | None | Unset):
        updated_by (AgencyBoardActor | None | Unset): Who last edited this card. Moves exactly when `updated_at` does.
        assignee (AgencyBoardActor | None | Unset): The resolved form of `assignee_id`.
    """

    label_ids: list[UUID]
    created_by: AgencyBoardActor | None | Unset = UNSET
    updated_by: AgencyBoardActor | None | Unset = UNSET
    assignee: AgencyBoardActor | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.agency_board_actor import AgencyBoardActor  # noqa: PLC0415

        label_ids = []
        for label_ids_item_data in self.label_ids:
            label_ids_item = str(label_ids_item_data)
            label_ids.append(label_ids_item)

        created_by: dict[str, Any] | None | Unset
        if isinstance(self.created_by, Unset):
            created_by = UNSET
        elif isinstance(self.created_by, AgencyBoardActor):
            created_by = self.created_by.to_dict()
        else:
            created_by = self.created_by

        updated_by: dict[str, Any] | None | Unset
        if isinstance(self.updated_by, Unset):
            updated_by = UNSET
        elif isinstance(self.updated_by, AgencyBoardActor):
            updated_by = self.updated_by.to_dict()
        else:
            updated_by = self.updated_by

        assignee: dict[str, Any] | None | Unset
        if isinstance(self.assignee, Unset):
            assignee = UNSET
        elif isinstance(self.assignee, AgencyBoardActor):
            assignee = self.assignee.to_dict()
        else:
            assignee = self.assignee

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "label_ids": label_ids,
            }
        )
        if created_by is not UNSET:
            field_dict["created_by"] = created_by
        if updated_by is not UNSET:
            field_dict["updated_by"] = updated_by
        if assignee is not UNSET:
            field_dict["assignee"] = assignee

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.agency_board_actor import AgencyBoardActor  # noqa: PLC0415

        d = dict(src_dict)
        label_ids = []
        _label_ids = d.pop("label_ids")
        for label_ids_item_data in _label_ids:
            label_ids_item = UUID(label_ids_item_data)

            label_ids.append(label_ids_item)

        def _parse_created_by(data: object) -> AgencyBoardActor | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                created_by_type_1 = AgencyBoardActor.from_dict(data)

                return created_by_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(AgencyBoardActor | None | Unset, data)

        created_by = _parse_created_by(d.pop("created_by", UNSET))

        def _parse_updated_by(data: object) -> AgencyBoardActor | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                updated_by_type_1 = AgencyBoardActor.from_dict(data)

                return updated_by_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(AgencyBoardActor | None | Unset, data)

        updated_by = _parse_updated_by(d.pop("updated_by", UNSET))

        def _parse_assignee(data: object) -> AgencyBoardActor | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                assignee_type_1 = AgencyBoardActor.from_dict(data)

                return assignee_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(AgencyBoardActor | None | Unset, data)

        assignee = _parse_assignee(d.pop("assignee", UNSET))

        agency_board_card_labels = cls(
            label_ids=label_ids,
            created_by=created_by,
            updated_by=updated_by,
            assignee=assignee,
        )

        agency_board_card_labels.additional_properties = d
        return agency_board_card_labels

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
