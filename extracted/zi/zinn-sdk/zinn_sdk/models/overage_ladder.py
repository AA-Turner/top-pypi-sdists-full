from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define

if TYPE_CHECKING:
    from ..models.overage_ladder_version import OverageLadderVersion


T = TypeVar("T", bound="OverageLadder")


@_attrs_define
class OverageLadder:
    """A named bandwidth-overage ladder — the platform's, or a reseller's own. Identity and presentation only; every rung,
    rate and bound lives on an immutable version.

        Attributes:
            id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
                0190f1a2-3b4c-7d8e-9f01-234567890abc.
            code (str):
            currency (str): ISO 4217. Every money figure on every version of this ladder is stated in it, and it is what the
                ladder is resolved by — a `$20` rung is not a `£20` rung.
            name (str):
            description (str):
            is_active (bool):
            version_count (int):
            active_version (None | OverageLadderVersion): The version new metering periods price against, or `null` when
                none has been published. `null` is not "no charging" — it is a ladder that has never been configured, and
                nothing on it meters anything.
    """

    id: UUID
    code: str
    currency: str
    name: str
    description: str
    is_active: bool
    version_count: int
    active_version: None | OverageLadderVersion

    def to_dict(self) -> dict[str, Any]:
        from ..models.overage_ladder_version import OverageLadderVersion  # noqa: PLC0415

        id = str(self.id)

        code = self.code

        currency = self.currency

        name = self.name

        description = self.description

        is_active = self.is_active

        version_count = self.version_count

        active_version: dict[str, Any] | None
        if isinstance(self.active_version, OverageLadderVersion):
            active_version = self.active_version.to_dict()
        else:
            active_version = self.active_version

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "id": id,
                "code": code,
                "currency": currency,
                "name": name,
                "description": description,
                "is_active": is_active,
                "version_count": version_count,
                "active_version": active_version,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.overage_ladder_version import OverageLadderVersion  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        code = d.pop("code")

        currency = d.pop("currency")

        name = d.pop("name")

        description = d.pop("description")

        is_active = d.pop("is_active")

        version_count = d.pop("version_count")

        def _parse_active_version(data: object) -> None | OverageLadderVersion:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                active_version_type_1 = OverageLadderVersion.from_dict(data)

                return active_version_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | OverageLadderVersion, data)

        active_version = _parse_active_version(d.pop("active_version"))

        overage_ladder = cls(
            id=id,
            code=code,
            currency=currency,
            name=name,
            description=description,
            is_active=is_active,
            version_count=version_count,
            active_version=active_version,
        )

        return overage_ladder
