from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define

if TYPE_CHECKING:
    from ..models.admin_void_unbuilt_compute_server_response_200_data_returned_minor import (
        AdminVoidUnbuiltComputeServerResponse200DataReturnedMinor,
    )


T = TypeVar("T", bound="AdminVoidUnbuiltComputeServerResponse200Data")


@_attrs_define
class AdminVoidUnbuiltComputeServerResponse200Data:
    """
    Attributes:
        server_id (UUID):
        already (bool): True when an earlier void already did this; nothing was returned twice.
        hours_voided (int):
        micros_voided (int): Unsettled usage voided, in micro-units of `currency`.
        returned_minor (AdminVoidUnbuiltComputeServerResponse200DataReturnedMinor): Zinn® credit returned per purse
            (`trial`, `general`), integer minor units.
        currency (str):
        metered_until (str):
        supplier_answer (str):
    """

    server_id: UUID
    already: bool
    hours_voided: int
    micros_voided: int
    returned_minor: AdminVoidUnbuiltComputeServerResponse200DataReturnedMinor
    currency: str
    metered_until: str
    supplier_answer: str

    def to_dict(self) -> dict[str, Any]:
        server_id = str(self.server_id)

        already = self.already

        hours_voided = self.hours_voided

        micros_voided = self.micros_voided

        returned_minor = self.returned_minor.to_dict()

        currency = self.currency

        metered_until = self.metered_until

        supplier_answer = self.supplier_answer

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "server_id": server_id,
                "already": already,
                "hours_voided": hours_voided,
                "micros_voided": micros_voided,
                "returned_minor": returned_minor,
                "currency": currency,
                "metered_until": metered_until,
                "supplier_answer": supplier_answer,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.admin_void_unbuilt_compute_server_response_200_data_returned_minor import (
            AdminVoidUnbuiltComputeServerResponse200DataReturnedMinor,  # noqa: PLC0415
        )

        d = dict(src_dict)
        server_id = UUID(d.pop("server_id"))

        already = d.pop("already")

        hours_voided = d.pop("hours_voided")

        micros_voided = d.pop("micros_voided")

        returned_minor = AdminVoidUnbuiltComputeServerResponse200DataReturnedMinor.from_dict(d.pop("returned_minor"))

        currency = d.pop("currency")

        metered_until = d.pop("metered_until")

        supplier_answer = d.pop("supplier_answer")

        admin_void_unbuilt_compute_server_response_200_data = cls(
            server_id=server_id,
            already=already,
            hours_voided=hours_voided,
            micros_voided=micros_voided,
            returned_minor=returned_minor,
            currency=currency,
            metered_until=metered_until,
            supplier_answer=supplier_answer,
        )

        return admin_void_unbuilt_compute_server_response_200_data
