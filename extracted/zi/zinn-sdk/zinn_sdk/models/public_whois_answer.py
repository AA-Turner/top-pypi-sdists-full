from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define

from ..models.public_whois_answer_state import PublicWhoisAnswerState

if TYPE_CHECKING:
    from ..models.registry_profile import RegistryProfile


T = TypeVar("T", bound="PublicWhoisAnswer")


@_attrs_define
class PublicWhoisAnswer:
    """One public WHOIS lookup. ⛔ `state` carries the meaning; `registry` is only ever populated when `state` is
    `registered`.

        Attributes:
            fqdn (str): The normalised name that was looked up (lower-cased, no trailing dot).
            state (PublicWhoisAnswerState): `registered` — the registry returned a record. `not_registered` — the registry
                answered `404`. `unknown` — we could not find out (no RDAP service for the extension, a timeout, a rate limit,
                an unreadable body). ⛔ `unknown` is not `not_registered`.
            registry (None | RegistryProfile): The registry record, or `null` for any state other than `registered`.
    """

    fqdn: str
    state: PublicWhoisAnswerState
    registry: None | RegistryProfile

    def to_dict(self) -> dict[str, Any]:
        from ..models.registry_profile import RegistryProfile  # noqa: PLC0415

        fqdn = self.fqdn

        state = self.state.value

        registry: dict[str, Any] | None
        if isinstance(self.registry, RegistryProfile):
            registry = self.registry.to_dict()
        else:
            registry = self.registry

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "fqdn": fqdn,
                "state": state,
                "registry": registry,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.registry_profile import RegistryProfile  # noqa: PLC0415

        d = dict(src_dict)
        fqdn = d.pop("fqdn")

        state = PublicWhoisAnswerState(d.pop("state"))

        def _parse_registry(data: object) -> None | RegistryProfile:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                registry_type_1 = RegistryProfile.from_dict(data)

                return registry_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | RegistryProfile, data)

        registry = _parse_registry(d.pop("registry"))

        public_whois_answer = cls(
            fqdn=fqdn,
            state=state,
            registry=registry,
        )

        return public_whois_answer
