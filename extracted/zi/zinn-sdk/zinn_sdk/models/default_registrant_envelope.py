from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.registrant import Registrant


T = TypeVar("T", bound="DefaultRegistrantEnvelope")


@_attrs_define
class DefaultRegistrantEnvelope:
    """
    Attributes:
        registrant (None | Registrant): The organization's default registrant, or `null` when none is set.
        complete (bool): Whether a registrar would accept it. A checkout that registers or transfers a domain needs
            `true` here or a `registrant` in its own body.
        missing (list[str]): The required fields that are blank. Empty when `complete`.
    """

    registrant: None | Registrant
    complete: bool
    missing: list[str]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.registrant import Registrant  # noqa: PLC0415

        registrant: dict[str, Any] | None
        if isinstance(self.registrant, Registrant):
            registrant = self.registrant.to_dict()
        else:
            registrant = self.registrant

        complete = self.complete

        missing = self.missing

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "registrant": registrant,
                "complete": complete,
                "missing": missing,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.registrant import Registrant  # noqa: PLC0415

        d = dict(src_dict)

        def _parse_registrant(data: object) -> None | Registrant:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                registrant_type_0 = Registrant.from_dict(data)

                return registrant_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Registrant, data)

        registrant = _parse_registrant(d.pop("registrant"))

        complete = d.pop("complete")

        missing = cast(list[str], d.pop("missing"))

        default_registrant_envelope = cls(
            registrant=registrant,
            complete=complete,
            missing=missing,
        )

        default_registrant_envelope.additional_properties = d
        return default_registrant_envelope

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
