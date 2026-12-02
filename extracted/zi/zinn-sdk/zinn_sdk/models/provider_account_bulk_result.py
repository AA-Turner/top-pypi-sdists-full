from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.provider_account_bulk_result_entry import ProviderAccountBulkResultEntry


T = TypeVar("T", bound="ProviderAccountBulkResult")


@_attrs_define
class ProviderAccountBulkResult:
    """The per-entry verdicts plus the counts. The counts are computed server-side rather than tallied by the client, for
    the same reason the pool summary is: two implementations of "how many succeeded?" is how a console comes to report a
    number the database disagrees with.

        Attributes:
            submitted (int):
            created (int):
            validated (int):
            skipped (int):
            failed (int):
            unreachable (int): How many entries the **vendor refused**, across `created` and `validated` alike. Not one of
                the outcomes above and not a subset of `failed`: the entry succeeded at what this endpoint does — the row exists
                and the credential is in Vault — and the vendor still says the credential is no good. A client must treat
                `failed == 0 && unreachable > 0` as a batch that needs attention, not as a clean sweep. Excludes vendors with no
                probe implemented, which is our gap rather than a verdict on the credential.
            results (list[ProviderAccountBulkResultEntry]): One entry per submitted account, in **submission order**. The
                probes run concurrently; the order is restored so entry 7's "credential rejected" can never print against entry
                3's label.
    """

    submitted: int
    created: int
    validated: int
    skipped: int
    failed: int
    unreachable: int
    results: list[ProviderAccountBulkResultEntry]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        submitted = self.submitted

        created = self.created

        validated = self.validated

        skipped = self.skipped

        failed = self.failed

        unreachable = self.unreachable

        results = []
        for results_item_data in self.results:
            results_item = results_item_data.to_dict()
            results.append(results_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "submitted": submitted,
                "created": created,
                "validated": validated,
                "skipped": skipped,
                "failed": failed,
                "unreachable": unreachable,
                "results": results,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.provider_account_bulk_result_entry import ProviderAccountBulkResultEntry  # noqa: PLC0415

        d = dict(src_dict)
        submitted = d.pop("submitted")

        created = d.pop("created")

        validated = d.pop("validated")

        skipped = d.pop("skipped")

        failed = d.pop("failed")

        unreachable = d.pop("unreachable")

        results = []
        _results = d.pop("results")
        for results_item_data in _results:
            results_item = ProviderAccountBulkResultEntry.from_dict(results_item_data)

            results.append(results_item)

        provider_account_bulk_result = cls(
            submitted=submitted,
            created=created,
            validated=validated,
            skipped=skipped,
            failed=failed,
            unreachable=unreachable,
            results=results,
        )

        provider_account_bulk_result.additional_properties = d
        return provider_account_bulk_result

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
