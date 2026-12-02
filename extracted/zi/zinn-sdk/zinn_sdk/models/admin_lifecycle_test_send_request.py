from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define

from ..types import UNSET, Unset

T = TypeVar("T", bound="AdminLifecycleTestSendRequest")


@_attrs_define
class AdminLifecycleTestSendRequest:
    """
    Attributes:
        org_id (UUID): One of our own internal or test organisations.
        step (int):
        product (str | Unset): For the trial nurture, the TrialTemplate code to promote (defaults to the first one
            offered); for a cross-sell, the rule key (defaults to the first platform rule).
    """

    org_id: UUID
    step: int
    product: str | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        org_id = str(self.org_id)

        step = self.step

        product = self.product

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "org_id": org_id,
                "step": step,
            }
        )
        if product is not UNSET:
            field_dict["product"] = product

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        org_id = UUID(d.pop("org_id"))

        step = d.pop("step")

        product = d.pop("product", UNSET)

        admin_lifecycle_test_send_request = cls(
            org_id=org_id,
            step=step,
            product=product,
        )

        return admin_lifecycle_test_send_request
