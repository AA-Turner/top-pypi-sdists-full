from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.reseller_serving_change_error_code_type_1 import ResellerServingChangeErrorCodeType1
from ..models.reseller_serving_change_error_code_type_2_type_1 import ResellerServingChangeErrorCodeType2Type1
from ..models.reseller_serving_change_error_code_type_3_type_1 import ResellerServingChangeErrorCodeType3Type1
from ..models.reseller_serving_change_kind import ResellerServingChangeKind
from ..models.reseller_serving_change_state import ResellerServingChangeState

T = TypeVar("T", bound="ResellerServingChange")


@_attrs_define
class ResellerServingChange:
    """
    Attributes:
        id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        kind (ResellerServingChangeKind):
        state (ResellerServingChangeState):
        error_code (None | ResellerServingChangeErrorCodeType1 | ResellerServingChangeErrorCodeType2Type1 |
            ResellerServingChangeErrorCodeType3Type1):
        created_at (datetime.datetime):
    """

    id: UUID
    kind: ResellerServingChangeKind
    state: ResellerServingChangeState
    error_code: (
        None
        | ResellerServingChangeErrorCodeType1
        | ResellerServingChangeErrorCodeType2Type1
        | ResellerServingChangeErrorCodeType3Type1
    )
    created_at: datetime.datetime
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        kind = self.kind.value

        state = self.state.value

        error_code: None | str
        if isinstance(self.error_code, ResellerServingChangeErrorCodeType1):
            error_code = self.error_code.value
        elif isinstance(self.error_code, ResellerServingChangeErrorCodeType2Type1):
            error_code = self.error_code.value
        elif isinstance(self.error_code, ResellerServingChangeErrorCodeType3Type1):
            error_code = self.error_code.value
        else:
            error_code = self.error_code

        created_at = self.created_at.isoformat()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "kind": kind,
                "state": state,
                "error_code": error_code,
                "created_at": created_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        kind = ResellerServingChangeKind(d.pop("kind"))

        state = ResellerServingChangeState(d.pop("state"))

        def _parse_error_code(
            data: object,
        ) -> (
            None
            | ResellerServingChangeErrorCodeType1
            | ResellerServingChangeErrorCodeType2Type1
            | ResellerServingChangeErrorCodeType3Type1
        ):
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                error_code_type_1 = ResellerServingChangeErrorCodeType1(data)

                return error_code_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            try:
                if not isinstance(data, str):
                    raise TypeError()
                error_code_type_2_type_1 = ResellerServingChangeErrorCodeType2Type1(data)

                return error_code_type_2_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            try:
                if not isinstance(data, str):
                    raise TypeError()
                error_code_type_3_type_1 = ResellerServingChangeErrorCodeType3Type1(data)

                return error_code_type_3_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(
                None
                | ResellerServingChangeErrorCodeType1
                | ResellerServingChangeErrorCodeType2Type1
                | ResellerServingChangeErrorCodeType3Type1,
                data,
            )

        error_code = _parse_error_code(d.pop("error_code"))

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        reseller_serving_change = cls(
            id=id,
            kind=kind,
            state=state,
            error_code=error_code,
            created_at=created_at,
        )

        reseller_serving_change.additional_properties = d
        return reseller_serving_change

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
