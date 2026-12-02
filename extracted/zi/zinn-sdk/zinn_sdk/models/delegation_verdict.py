from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define

from ..models.delegation_verdict_outcome import DelegationVerdictOutcome

T = TypeVar("T", bound="DelegationVerdict")


@_attrs_define
class DelegationVerdict:
    """One press of the verify button on a signed-in domain's instruction card. The authenticated twin of
    `PublicNameserverCheck`'s verdict fields — same four outcomes, classified by the same code, so the two surfaces
    cannot drift.

        Attributes:
            outcome (DelegationVerdictOutcome): `delegated` = done. `propagating` = the registry has our pair and public DNS
                has not caught up; the customer did it right and must simply wait. `not_delegated` = a real reading that it
                points elsewhere or nowhere. `unknown` = we could not find out. ⛔ `unknown` is not `not_delegated`, and
                `propagating` is not a failure.
            expected (list[str]): The pair to set, resolved **per domain** from the zone's own nameservers where the
                provider assigns them — never a platform constant (D1034).
            observed (list[str]): Where it points right now — public DNS where that answered, the registry's record
                otherwise. Empty means the reading was positive and there was nothing there, not that the reading failed.
            recheck_after_seconds (int | None): Roughly how long to wait before pressing again, or `null` when there is
                nothing to wait for. A hint about the interface, not a claim about DNS propagation.
    """

    outcome: DelegationVerdictOutcome
    expected: list[str]
    observed: list[str]
    recheck_after_seconds: int | None

    def to_dict(self) -> dict[str, Any]:
        outcome = self.outcome.value

        expected = self.expected

        observed = self.observed

        recheck_after_seconds: int | None
        recheck_after_seconds = self.recheck_after_seconds

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "outcome": outcome,
                "expected": expected,
                "observed": observed,
                "recheck_after_seconds": recheck_after_seconds,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        outcome = DelegationVerdictOutcome(d.pop("outcome"))

        expected = cast(list[str], d.pop("expected"))

        observed = cast(list[str], d.pop("observed"))

        def _parse_recheck_after_seconds(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        recheck_after_seconds = _parse_recheck_after_seconds(d.pop("recheck_after_seconds"))

        delegation_verdict = cls(
            outcome=outcome,
            expected=expected,
            observed=observed,
            recheck_after_seconds=recheck_after_seconds,
        )

        return delegation_verdict
