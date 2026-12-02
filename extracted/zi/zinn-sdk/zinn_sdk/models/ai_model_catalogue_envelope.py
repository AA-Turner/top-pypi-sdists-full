from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

from ..models.ai_model_catalogue_envelope_format import AiModelCatalogueEnvelopeFormat

T = TypeVar("T", bound="AiModelCatalogueEnvelope")


@_attrs_define
class AiModelCatalogueEnvelope:
    """A signed AI model catalogue. Verify `signature` over the base64-decoded `payload` bytes with the Ed25519 public key
    for `key_id`, then decode `payload` as JSON (schema 1: `providers.<name>.models[]` with `id`, `label`, `context`,
    `price.input`/`price.output` in USD per million tokens, `structured`, `vision`;
    `providers.<name>.recommended.<task>.{best,cheap,fast}`; and `published_at`).

        Attributes:
            format_ (AiModelCatalogueEnvelopeFormat): The envelope format. A client refuses any other value.
            key_id (str): Which signing key produced `signature`, e.g. `zd-cat-2026-09`.
            payload (str): Base64 of the exact catalogue JSON bytes that were signed.
            signature (str): Base64 of the 64-byte Ed25519 detached signature over the payload bytes.
    """

    format_: AiModelCatalogueEnvelopeFormat
    key_id: str
    payload: str
    signature: str

    def to_dict(self) -> dict[str, Any]:
        format_ = self.format_.value

        key_id = self.key_id

        payload = self.payload

        signature = self.signature

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "format": format_,
                "key_id": key_id,
                "payload": payload,
                "signature": signature,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        format_ = AiModelCatalogueEnvelopeFormat(d.pop("format"))

        key_id = d.pop("key_id")

        payload = d.pop("payload")

        signature = d.pop("signature")

        ai_model_catalogue_envelope = cls(
            format_=format_,
            key_id=key_id,
            payload=payload,
            signature=signature,
        )

        return ai_model_catalogue_envelope
