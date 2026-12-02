from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.migration_discovery_result_outcome import MigrationDiscoveryResultOutcome

if TYPE_CHECKING:
    from ..models.migration_discovery_candidate import MigrationDiscoveryCandidate
    from ..models.migration_discovery_route import MigrationDiscoveryRoute


T = TypeVar("T", bound="MigrationDiscoveryResult")


@_attrs_define
class MigrationDiscoveryResult:
    """
    Attributes:
        outcome (MigrationDiscoveryResultOutcome): `pending` while the discovery workflow is still probing — poll
            `getMigrationDiscovery` until it is one of the other three (D19865). ⛔ Three answers and never a boolean.
            `unidentified` means something answered and we cannot place it — a candidate for the managed migration.
            `unreachable` means nothing answered at all — usually a typo or a firewall. Opposite remedies; folding them
            hands both populations the same wrong advice.
        host (str): The hostname as it was normalised, which may differ from what was typed.
        source (str): The best candidate's `MigrationSource`, or `""` when there is none.
        port (int): The **login** port for that source, which is not necessarily the port the evidence came from: a
            banner read from cPanel's plaintext 2082 reports 2083, because that is where the credential must go.
        confidence (int):
        confident (bool): May the credential form be pre-filled from this?
        candidates (list[MigrationDiscoveryCandidate]):
        expectations (list[str]): Machine codes for what to expect from the winning source — e.g. `ftp_files_only`. ⛔
            Expectations, not a capability claim: the authoritative answer comes from the credentialed probe that follows.
        routes (list[MigrationDiscoveryRoute]): Every way in that was tried. Read it when a panel is firewalled — a host
            with 2083 closed and 22 open can still have everything moved.
        proxy_fronted (bool): This address is a CDN in front of a website, not a hosting account — several different
            panels' login ports accepted a connection at once and none of them answered with its own name, which is a proxy
            rather than a host. Almost always means the customer typed their web address instead of the server address their
            host gave them. When true, `source` is deliberately empty rather than a guess.
        refused (str): A customer-readable reason the hostname could not be checked, or what to do when nothing answered
            — a typo, an e-mail address, a private address, a name that does not exist, or a website address with no panel
            behind it (P4-040). `""` otherwise.
        agent_used (bool): Whether a language model was asked to read the sign-in page. It is asked only when the
            deterministic table produced no confident panel.
        agent_unavailable (str): Machine code when the model was asked and could not answer (`ai_unavailable`,
            `ai_timeout`, …). `""` when it was not asked or it answered. ⛔ The deterministic answer stands either way.
        timed_out (bool): The check hit its 120 s hard deadline before it finished. `outcome` is `unreachable`, but the
            host was slow rather than silent, so a screen must say "too slow to check, try again" and never "nothing
            answered".
        discovery_id (str): The recorded run, for support. `""` when the row could not be written — which never costs
            the customer their answer.
    """

    outcome: MigrationDiscoveryResultOutcome
    host: str
    source: str
    port: int
    confidence: int
    confident: bool
    candidates: list[MigrationDiscoveryCandidate]
    expectations: list[str]
    routes: list[MigrationDiscoveryRoute]
    proxy_fronted: bool
    refused: str
    agent_used: bool
    agent_unavailable: str
    timed_out: bool
    discovery_id: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        outcome = self.outcome.value

        host = self.host

        source = self.source

        port = self.port

        confidence = self.confidence

        confident = self.confident

        candidates = []
        for candidates_item_data in self.candidates:
            candidates_item = candidates_item_data.to_dict()
            candidates.append(candidates_item)

        expectations = self.expectations

        routes = []
        for routes_item_data in self.routes:
            routes_item = routes_item_data.to_dict()
            routes.append(routes_item)

        proxy_fronted = self.proxy_fronted

        refused = self.refused

        agent_used = self.agent_used

        agent_unavailable = self.agent_unavailable

        timed_out = self.timed_out

        discovery_id = self.discovery_id

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "outcome": outcome,
                "host": host,
                "source": source,
                "port": port,
                "confidence": confidence,
                "confident": confident,
                "candidates": candidates,
                "expectations": expectations,
                "routes": routes,
                "proxy_fronted": proxy_fronted,
                "refused": refused,
                "agent_used": agent_used,
                "agent_unavailable": agent_unavailable,
                "timed_out": timed_out,
                "discovery_id": discovery_id,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.migration_discovery_candidate import MigrationDiscoveryCandidate  # noqa: PLC0415
        from ..models.migration_discovery_route import MigrationDiscoveryRoute  # noqa: PLC0415

        d = dict(src_dict)
        outcome = MigrationDiscoveryResultOutcome(d.pop("outcome"))

        host = d.pop("host")

        source = d.pop("source")

        port = d.pop("port")

        confidence = d.pop("confidence")

        confident = d.pop("confident")

        candidates = []
        _candidates = d.pop("candidates")
        for candidates_item_data in _candidates:
            candidates_item = MigrationDiscoveryCandidate.from_dict(candidates_item_data)

            candidates.append(candidates_item)

        expectations = cast(list[str], d.pop("expectations"))

        routes = []
        _routes = d.pop("routes")
        for routes_item_data in _routes:
            routes_item = MigrationDiscoveryRoute.from_dict(routes_item_data)

            routes.append(routes_item)

        proxy_fronted = d.pop("proxy_fronted")

        refused = d.pop("refused")

        agent_used = d.pop("agent_used")

        agent_unavailable = d.pop("agent_unavailable")

        timed_out = d.pop("timed_out")

        discovery_id = d.pop("discovery_id")

        migration_discovery_result = cls(
            outcome=outcome,
            host=host,
            source=source,
            port=port,
            confidence=confidence,
            confident=confident,
            candidates=candidates,
            expectations=expectations,
            routes=routes,
            proxy_fronted=proxy_fronted,
            refused=refused,
            agent_used=agent_used,
            agent_unavailable=agent_unavailable,
            timed_out=timed_out,
            discovery_id=discovery_id,
        )

        migration_discovery_result.additional_properties = d
        return migration_discovery_result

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
