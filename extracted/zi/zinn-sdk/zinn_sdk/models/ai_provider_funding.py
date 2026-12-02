from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ai_provider_funding_credential_state import AiProviderFundingCredentialState
from ..models.ai_provider_funding_funding import AiProviderFundingFunding
from ..models.ai_provider_funding_provider import AiProviderFundingProvider

T = TypeVar("T", bound="AiProviderFunding")


@_attrs_define
class AiProviderFunding:
    """Who pays for the next call **to one named provider**.

    This exists because one word cannot answer the question, and answering it with one word put two contradictory
    sentences on a live customer screen: `/ai` said *"Your own provider key — we charge you nothing"* directly above
    *"You have run out of AI credit"*. Both were produced correctly — the first from the org's oldest key of any
    provider, the second from whether a key exists for *every* provider — and a scalar has to be wrong for three
    providers out of four.

        Attributes:
            provider (AiProviderFundingProvider):
            funding (AiProviderFundingFunding):
            has_key (bool):
            credential_state (AiProviderFundingCredentialState): The key's own state, or empty when there is no key. A
                **broken key still wins the route** — funding selects on whether a key is revoked and nothing else — so this is
                reported beside `funding` rather than folded into it. Production on 2026-08-24 showed "we charge you nothing"
                above a key badged *Not working*.
    """

    provider: AiProviderFundingProvider
    funding: AiProviderFundingFunding
    has_key: bool
    credential_state: AiProviderFundingCredentialState
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        provider = self.provider.value

        funding = self.funding.value

        has_key = self.has_key

        credential_state = self.credential_state.value

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "provider": provider,
                "funding": funding,
                "has_key": has_key,
                "credential_state": credential_state,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        provider = AiProviderFundingProvider(d.pop("provider"))

        funding = AiProviderFundingFunding(d.pop("funding"))

        has_key = d.pop("has_key")

        credential_state = AiProviderFundingCredentialState(d.pop("credential_state"))

        ai_provider_funding = cls(
            provider=provider,
            funding=funding,
            has_key=has_key,
            credential_state=credential_state,
        )

        ai_provider_funding.additional_properties = d
        return ai_provider_funding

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
