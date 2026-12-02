from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.admin_hostile_signal_code import AdminHostileSignalCode
from ..models.admin_hostile_signal_kind import AdminHostileSignalKind
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.admin_hostile_signal_params import AdminHostileSignalParams


T = TypeVar("T", bound="AdminHostileSignal")


@_attrs_define
class AdminHostileSignal:
    """
    Attributes:
        kind (AdminHostileSignalKind):
        weight (int):
        summary (str): One-line evidence (method, path, what matched). Never an IP or a raw e-mail.
        at (datetime.datetime | None | Unset):
        linked_org_id (None | Unset | UUID): Same-actor link: the banned account whose identifiers this account shares
            (banned_ip / banned_fingerprint).
        code (AdminHostileSignalCode | Unset): The evidence as a code the console translates (ADMINWALK F46,
            engine/abuseguard/signal_text.py). Empty: no code, show `summary` as it is.
        params (AdminHostileSignalParams | Unset): The code's values: same_actor {matched:
            [email|email_stem|device|ip|company|name|domain]}; burst_404 {count}; burst_admin_403 {count, path};
            burst_write_errors {count, method, path, status}.
    """

    kind: AdminHostileSignalKind
    weight: int
    summary: str
    at: datetime.datetime | None | Unset = UNSET
    linked_org_id: None | Unset | UUID = UNSET
    code: AdminHostileSignalCode | Unset = UNSET
    params: AdminHostileSignalParams | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        kind = self.kind.value

        weight = self.weight

        summary = self.summary

        at: None | str | Unset
        if isinstance(self.at, Unset):
            at = UNSET
        elif isinstance(self.at, datetime.datetime):
            at = self.at.isoformat()
        else:
            at = self.at

        linked_org_id: None | str | Unset
        if isinstance(self.linked_org_id, Unset):
            linked_org_id = UNSET
        elif isinstance(self.linked_org_id, UUID):
            linked_org_id = str(self.linked_org_id)
        else:
            linked_org_id = self.linked_org_id

        code: str | Unset = UNSET
        if not isinstance(self.code, Unset):
            code = self.code.value

        params: dict[str, Any] | Unset = UNSET
        if not isinstance(self.params, Unset):
            params = self.params.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "kind": kind,
                "weight": weight,
                "summary": summary,
            }
        )
        if at is not UNSET:
            field_dict["at"] = at
        if linked_org_id is not UNSET:
            field_dict["linked_org_id"] = linked_org_id
        if code is not UNSET:
            field_dict["code"] = code
        if params is not UNSET:
            field_dict["params"] = params

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.admin_hostile_signal_params import AdminHostileSignalParams  # noqa: PLC0415

        d = dict(src_dict)
        kind = AdminHostileSignalKind(d.pop("kind"))

        weight = d.pop("weight")

        summary = d.pop("summary")

        def _parse_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                at_type_0 = datetime.datetime.fromisoformat(data)

                return at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        at = _parse_at(d.pop("at", UNSET))

        def _parse_linked_org_id(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                linked_org_id_type_0 = UUID(data)

                return linked_org_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        linked_org_id = _parse_linked_org_id(d.pop("linked_org_id", UNSET))

        _code = d.pop("code", UNSET)
        code: AdminHostileSignalCode | Unset
        if isinstance(_code, Unset):
            code = UNSET
        else:
            code = AdminHostileSignalCode(_code)

        _params = d.pop("params", UNSET)
        params: AdminHostileSignalParams | Unset
        if isinstance(_params, Unset):
            params = UNSET
        else:
            params = AdminHostileSignalParams.from_dict(_params)

        admin_hostile_signal = cls(
            kind=kind,
            weight=weight,
            summary=summary,
            at=at,
            linked_org_id=linked_org_id,
            code=code,
            params=params,
        )

        admin_hostile_signal.additional_properties = d
        return admin_hostile_signal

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
