from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.site_origin_key_state import SiteOriginKeyState

T = TypeVar("T", bound="SiteOriginKey")


@_attrs_define
class SiteOriginKey:
    """Where one site's origin-lock key rotation is (docs/1211). Never carries the key.

    Attributes:
        site_id (UUID):
        generation (int): How many rotations have finished. 0 is the key the site was created with.
        state (SiteOriginKeyState): `staged` - the server is learning the new key; `overlap` - the platform sends the
            new key and the old one is still accepted until `previous_valid_until`; `failed` - the last rotation stopped
            (see `last_error`) and the site is on its current key.
        rotating (bool): True while `state` is `staged` or `overlap`.
        rotated_at (datetime.datetime | None): When the platform last switched to a new key.
        previous_valid_until (datetime.datetime | None): During `overlap`, when the old key stops being accepted.
        last_error (str): Why the last rotation failed, or empty.
    """

    site_id: UUID
    generation: int
    state: SiteOriginKeyState
    rotating: bool
    rotated_at: datetime.datetime | None
    previous_valid_until: datetime.datetime | None
    last_error: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        site_id = str(self.site_id)

        generation = self.generation

        state = self.state.value

        rotating = self.rotating

        rotated_at: None | str
        if isinstance(self.rotated_at, datetime.datetime):
            rotated_at = self.rotated_at.isoformat()
        else:
            rotated_at = self.rotated_at

        previous_valid_until: None | str
        if isinstance(self.previous_valid_until, datetime.datetime):
            previous_valid_until = self.previous_valid_until.isoformat()
        else:
            previous_valid_until = self.previous_valid_until

        last_error = self.last_error

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "site_id": site_id,
                "generation": generation,
                "state": state,
                "rotating": rotating,
                "rotated_at": rotated_at,
                "previous_valid_until": previous_valid_until,
                "last_error": last_error,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        site_id = UUID(d.pop("site_id"))

        generation = d.pop("generation")

        state = SiteOriginKeyState(d.pop("state"))

        rotating = d.pop("rotating")

        def _parse_rotated_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                rotated_at_type_0 = datetime.datetime.fromisoformat(data)

                return rotated_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        rotated_at = _parse_rotated_at(d.pop("rotated_at"))

        def _parse_previous_valid_until(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                previous_valid_until_type_0 = datetime.datetime.fromisoformat(data)

                return previous_valid_until_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        previous_valid_until = _parse_previous_valid_until(d.pop("previous_valid_until"))

        last_error = d.pop("last_error")

        site_origin_key = cls(
            site_id=site_id,
            generation=generation,
            state=state,
            rotating=rotating,
            rotated_at=rotated_at,
            previous_valid_until=previous_valid_until,
            last_error=last_error,
        )

        site_origin_key.additional_properties = d
        return site_origin_key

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
