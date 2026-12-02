from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ai_driver_health_detail_code import AiDriverHealthDetailCode
from ..models.ai_driver_health_role import AiDriverHealthRole
from ..models.ai_driver_health_status import AiDriverHealthStatus

T = TypeVar("T", bound="AiDriverHealth")


@_attrs_define
class AiDriverHealth:
    """One link of the LLM fallback chain and its live health.

    Attributes:
        name (str):  Example: cloudflare_ai_gateway.
        role (AiDriverHealthRole):
        model (str):
        status (AiDriverHealthStatus):
        detail (str): The English sentence. A client that renders another language composes it from `detail_code`,
            `calls`, `failures`, `looked_under` and `usage.since` instead.
        detail_code (AiDriverHealthDetailCode): Which sentence `detail` is. `usage` = calls and failures recorded since
            `usage.since`; `no_calls` = nothing recorded under `looked_under`; `health` = the driver's own probe text (an
            unhealthy driver), passed through as data.
        calls (int): Calls recorded since `usage.since`
        failures (int):
        looked_under (list[str]): The usage names (leaf drivers) the counts were summed under.
    """

    name: str
    role: AiDriverHealthRole
    model: str
    status: AiDriverHealthStatus
    detail: str
    detail_code: AiDriverHealthDetailCode
    calls: int
    failures: int
    looked_under: list[str]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        name = self.name

        role = self.role.value

        model = self.model

        status = self.status.value

        detail = self.detail

        detail_code = self.detail_code.value

        calls = self.calls

        failures = self.failures

        looked_under = self.looked_under

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "name": name,
                "role": role,
                "model": model,
                "status": status,
                "detail": detail,
                "detail_code": detail_code,
                "calls": calls,
                "failures": failures,
                "looked_under": looked_under,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        name = d.pop("name")

        role = AiDriverHealthRole(d.pop("role"))

        model = d.pop("model")

        status = AiDriverHealthStatus(d.pop("status"))

        detail = d.pop("detail")

        detail_code = AiDriverHealthDetailCode(d.pop("detail_code"))

        calls = d.pop("calls")

        failures = d.pop("failures")

        looked_under = cast(list[str], d.pop("looked_under"))

        ai_driver_health = cls(
            name=name,
            role=role,
            model=model,
            status=status,
            detail=detail,
            detail_code=detail_code,
            calls=calls,
            failures=failures,
            looked_under=looked_under,
        )

        ai_driver_health.additional_properties = d
        return ai_driver_health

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
