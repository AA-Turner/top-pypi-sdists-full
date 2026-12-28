from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define

from ..models.compute_metered_quote_request_architecture import ComputeMeteredQuoteRequestArchitecture
from ..models.compute_metered_quote_request_management import ComputeMeteredQuoteRequestManagement
from ..types import UNSET, Unset

T = TypeVar("T", bound="ComputeMeteredQuoteRequest")


@_attrs_define
class ComputeMeteredQuoteRequest:
    """
    Attributes:
        zone (str):
        plan_code (str | Unset):
        spec (str | Unset):
        provider (str | Unset):
        management (ComputeMeteredQuoteRequestManagement | Unset):
        architecture (ComputeMeteredQuoteRequestArchitecture | Unset):
        managed_care (bool | Unset):  Default: False.
        org_id (None | Unset | UUID):
    """

    zone: str
    plan_code: str | Unset = UNSET
    spec: str | Unset = UNSET
    provider: str | Unset = UNSET
    management: ComputeMeteredQuoteRequestManagement | Unset = UNSET
    architecture: ComputeMeteredQuoteRequestArchitecture | Unset = UNSET
    managed_care: bool | Unset = False
    org_id: None | Unset | UUID = UNSET

    def to_dict(self) -> dict[str, Any]:
        zone = self.zone

        plan_code = self.plan_code

        spec = self.spec

        provider = self.provider

        management: str | Unset = UNSET
        if not isinstance(self.management, Unset):
            management = self.management.value

        architecture: str | Unset = UNSET
        if not isinstance(self.architecture, Unset):
            architecture = self.architecture.value

        managed_care = self.managed_care

        org_id: None | str | Unset
        if isinstance(self.org_id, Unset):
            org_id = UNSET
        elif isinstance(self.org_id, UUID):
            org_id = str(self.org_id)
        else:
            org_id = self.org_id

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "zone": zone,
            }
        )
        if plan_code is not UNSET:
            field_dict["plan_code"] = plan_code
        if spec is not UNSET:
            field_dict["spec"] = spec
        if provider is not UNSET:
            field_dict["provider"] = provider
        if management is not UNSET:
            field_dict["management"] = management
        if architecture is not UNSET:
            field_dict["architecture"] = architecture
        if managed_care is not UNSET:
            field_dict["managed_care"] = managed_care
        if org_id is not UNSET:
            field_dict["org_id"] = org_id

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        zone = d.pop("zone")

        plan_code = d.pop("plan_code", UNSET)

        spec = d.pop("spec", UNSET)

        provider = d.pop("provider", UNSET)

        _management = d.pop("management", UNSET)
        management: ComputeMeteredQuoteRequestManagement | Unset
        if isinstance(_management, Unset):
            management = UNSET
        else:
            management = ComputeMeteredQuoteRequestManagement(_management)

        _architecture = d.pop("architecture", UNSET)
        architecture: ComputeMeteredQuoteRequestArchitecture | Unset
        if isinstance(_architecture, Unset):
            architecture = UNSET
        else:
            architecture = ComputeMeteredQuoteRequestArchitecture(_architecture)

        managed_care = d.pop("managed_care", UNSET)

        def _parse_org_id(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                org_id_type_0 = UUID(data)

                return org_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        org_id = _parse_org_id(d.pop("org_id", UNSET))

        compute_metered_quote_request = cls(
            zone=zone,
            plan_code=plan_code,
            spec=spec,
            provider=provider,
            management=management,
            architecture=architecture,
            managed_care=managed_care,
            org_id=org_id,
        )

        return compute_metered_quote_request
