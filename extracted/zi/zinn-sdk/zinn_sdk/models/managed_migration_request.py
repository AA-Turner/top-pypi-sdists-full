from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

from ..types import UNSET, Unset

T = TypeVar("T", bound="ManagedMigrationRequest")


@_attrs_define
class ManagedMigrationRequest:
    """⛔ Carries **no credentials, by design**. A staff-run migration collects them out of band, from a human who can
    verify who they are talking to; accepting them here would put a stranger's root password into a purchase record that
    outlives the job.

        Attributes:
            source_host (str | Unset): Where the site is hosted today, so the fulfilment queue is actionable without a round
                trip. A hostname, never a login. Optional.
            note (str | Unset): Anything else staff should know before they start.
            currency (str | Unset): The currency the customer was quoted in. Validated and refused if no gateway can charge
                it — this is a charge, and silently substituting the base currency would bill a different number from the one
                they agreed to.
    """

    source_host: str | Unset = UNSET
    note: str | Unset = UNSET
    currency: str | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        source_host = self.source_host

        note = self.note

        currency = self.currency

        field_dict: dict[str, Any] = {}

        field_dict.update({})
        if source_host is not UNSET:
            field_dict["source_host"] = source_host
        if note is not UNSET:
            field_dict["note"] = note
        if currency is not UNSET:
            field_dict["currency"] = currency

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        source_host = d.pop("source_host", UNSET)

        note = d.pop("note", UNSET)

        currency = d.pop("currency", UNSET)

        managed_migration_request = cls(
            source_host=source_host,
            note=note,
            currency=currency,
        )

        return managed_migration_request
