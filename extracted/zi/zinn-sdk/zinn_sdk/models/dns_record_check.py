from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.dns_record_plan_type import DnsRecordPlanType

T = TypeVar("T", bound="DnsRecordCheck")


@_attrs_define
class DnsRecordCheck:
    """
    Attributes:
        name (str):
        type_ (DnsRecordPlanType):
        value (str):
        ttl (int):
        observed (list[str] | None): What a public resolver answers for this name and type. `null` means the resolver
            did not answer at all (SERVFAIL, REFUSED, a transport failure); `[]` means it answered that nothing is published
            there. These are NOT the same and a client must not render both as a failure — the first is unknown.
        ok (bool): Whether the wanted value is live. False when the resolver did not answer, so read `answered` first.
        answered (bool): Whether the resolver gave any answer, including NXDOMAIN.
    """

    name: str
    type_: DnsRecordPlanType
    value: str
    ttl: int
    observed: list[str] | None
    ok: bool
    answered: bool
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        name = self.name

        type_ = self.type_.value

        value = self.value

        ttl = self.ttl

        observed: list[str] | None
        if isinstance(self.observed, list):
            observed = self.observed

        else:
            observed = self.observed

        ok = self.ok

        answered = self.answered

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "name": name,
                "type": type_,
                "value": value,
                "ttl": ttl,
                "observed": observed,
                "ok": ok,
                "answered": answered,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        name = d.pop("name")

        type_ = DnsRecordPlanType(d.pop("type"))

        value = d.pop("value")

        ttl = d.pop("ttl")

        def _parse_observed(data: object) -> list[str] | None:
            if data is None:
                return data
            try:
                if not isinstance(data, list):
                    raise TypeError()
                observed_type_0 = cast(list[str], data)

                return observed_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(list[str] | None, data)

        observed = _parse_observed(d.pop("observed"))

        ok = d.pop("ok")

        answered = d.pop("answered")

        dns_record_check = cls(
            name=name,
            type_=type_,
            value=value,
            ttl=ttl,
            observed=observed,
            ok=ok,
            answered=answered,
        )

        dns_record_check.additional_properties = d
        return dns_record_check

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
