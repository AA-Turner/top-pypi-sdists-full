from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.container_abuse_state_kind import ContainerAbuseStateKind
from ..models.container_abuse_state_state import ContainerAbuseStateState
from ..types import UNSET, Unset

T = TypeVar("T", bound="ContainerAbuseState")


@_attrs_define
class ContainerAbuseState:
    """
    Attributes:
        state (ContainerAbuseStateState):
        held (bool):
        appealed_at (datetime.datetime | None):
        appeal_text (str):
        kind (ContainerAbuseStateKind | Unset): The class of hold only, so the notice can name the kind of use that is
            not allowed (an open proxy or VPN tunnel on the free plan, or phishing/fraud). Never the reasons or the
            evidence, which stay staff-only.
    """

    state: ContainerAbuseStateState
    held: bool
    appealed_at: datetime.datetime | None
    appeal_text: str
    kind: ContainerAbuseStateKind | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        state = self.state.value

        held = self.held

        appealed_at: None | str
        if isinstance(self.appealed_at, datetime.datetime):
            appealed_at = self.appealed_at.isoformat()
        else:
            appealed_at = self.appealed_at

        appeal_text = self.appeal_text

        kind: str | Unset = UNSET
        if not isinstance(self.kind, Unset):
            kind = self.kind.value

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "state": state,
                "held": held,
                "appealed_at": appealed_at,
                "appeal_text": appeal_text,
            }
        )
        if kind is not UNSET:
            field_dict["kind"] = kind

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        state = ContainerAbuseStateState(d.pop("state"))

        held = d.pop("held")

        def _parse_appealed_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                appealed_at_type_0 = datetime.datetime.fromisoformat(data)

                return appealed_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        appealed_at = _parse_appealed_at(d.pop("appealed_at"))

        appeal_text = d.pop("appeal_text")

        _kind = d.pop("kind", UNSET)
        kind: ContainerAbuseStateKind | Unset
        if isinstance(_kind, Unset):
            kind = UNSET
        else:
            kind = ContainerAbuseStateKind(_kind)

        container_abuse_state = cls(
            state=state,
            held=held,
            appealed_at=appealed_at,
            appeal_text=appeal_text,
            kind=kind,
        )

        container_abuse_state.additional_properties = d
        return container_abuse_state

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
