from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="AgencyBoardActor")


@_attrs_define
class AgencyBoardActor:
    """One person, resolved to something a human recognises. ⛔ Every `*_by` field on the AGENCY's side of this API carries
    one of these rather than a bare id — the People drawer rendered a raw UUID at a colleague's name until 2026-09-01,
    and an object with no id-shaped field to reach for is what stops that recurring.

        Attributes:
            id (None | UUID): Null when a member of staff did this from an impersonated session — `name` is then `support`
                and no person is named (VERIFY-ACTORS6).
            name (str): Display name, falling back to the email address when the account has never set one. Never blank.
                `support` for an act a member of staff did while impersonating.
            email (str | Unset):
    """

    id: None | UUID
    name: str
    email: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id: None | str
        if isinstance(self.id, UUID):
            id = str(self.id)
        else:
            id = self.id

        name = self.name

        email = self.email

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "name": name,
            }
        )
        if email is not UNSET:
            field_dict["email"] = email

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)

        def _parse_id(data: object) -> None | UUID:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                id_type_1 = UUID(data)

                return id_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | UUID, data)

        id = _parse_id(d.pop("id"))

        name = d.pop("name")

        email = d.pop("email", UNSET)

        agency_board_actor = cls(
            id=id,
            name=name,
            email=email,
        )

        agency_board_actor.additional_properties = d
        return agency_board_actor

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
