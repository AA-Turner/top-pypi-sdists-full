from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.site_secrets_state import SiteSecretsState

T = TypeVar("T", bound="SiteSecrets")


@_attrs_define
class SiteSecrets:
    """Where one site's database-password and event-secret rotation is (docs/1235). Never carries a password or a secret.

    Attributes:
        site_id (UUID):
        epoch (int): How many rotations have finished. 0 is the values the site was created with.
        state (SiteSecretsState): `running` - the background job is changing the site; `failed` - the last rotation
            stopped (see `last_error`) and the site is on its current values.
        rotating (bool): True while `state` is `running`.
        rotated_at (datetime.datetime | None): When the site last moved to new values.
        last_error (str): Why the last rotation stopped, or empty.
    """

    site_id: UUID
    epoch: int
    state: SiteSecretsState
    rotating: bool
    rotated_at: datetime.datetime | None
    last_error: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        site_id = str(self.site_id)

        epoch = self.epoch

        state = self.state.value

        rotating = self.rotating

        rotated_at: None | str
        if isinstance(self.rotated_at, datetime.datetime):
            rotated_at = self.rotated_at.isoformat()
        else:
            rotated_at = self.rotated_at

        last_error = self.last_error

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "site_id": site_id,
                "epoch": epoch,
                "state": state,
                "rotating": rotating,
                "rotated_at": rotated_at,
                "last_error": last_error,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        site_id = UUID(d.pop("site_id"))

        epoch = d.pop("epoch")

        state = SiteSecretsState(d.pop("state"))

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

        last_error = d.pop("last_error")

        site_secrets = cls(
            site_id=site_id,
            epoch=epoch,
            state=state,
            rotating=rotating,
            rotated_at=rotated_at,
            last_error=last_error,
        )

        site_secrets.additional_properties = d
        return site_secrets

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
