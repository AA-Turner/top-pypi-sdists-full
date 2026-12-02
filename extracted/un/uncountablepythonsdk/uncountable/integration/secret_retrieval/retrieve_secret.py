import time
from dataclasses import dataclass, field
from typing import assert_never

from opentelemetry.trace import get_current_span

from uncountable.core.client import Client
from uncountable.core.query.column import get_column_base
from uncountable.integration import construct_client
from uncountable.integration.secret_retrieval.basic_secret import (
    SecretRetrievalError,
    retrieve_basic_secret,
    secret_override,
)
from uncountable.integration.telemetry import Logger
from uncountable.types import entity_t, identifier_t, listing_t
from uncountable.types.job_definition_t import ProfileMetadata
from uncountable.types.secret_retrieval_t import (
    SecretRetrieval,
    SecretRetrievalAWS,
    SecretRetrievalEntityColumn,
    SecretRetrievalEnv,
)

_ENTITY_COLUMN_SECRET_CACHE_TTL_SECONDS = 60


@dataclass(kw_only=True, frozen=True)
class _CachedEntityColumnSecret:
    value: str = field(repr=False)
    expires_at_monotonic: float


_ENTITY_COLUMN_SECRET_CACHE: dict[
    tuple[str, SecretRetrievalEntityColumn], _CachedEntityColumnSecret
] = {}


def _entity_key_filter(
    *, entity_key: identifier_t.IdentifierKey, entity_type: entity_t.EntityType
) -> listing_t.FilterSpec:
    match entity_key:
        case identifier_t.IdentifierKeyRefName():
            return listing_t.FilterSpecEquals(
                column=listing_t.ColumnIdentifierEntityRefName(
                    entity_type=entity_type, ref_name="refName"
                ),
                value=entity_key.ref_name,
            )
        case identifier_t.IdentifierKeyId():
            return listing_t.FilterSpecEquals(
                column=listing_t.ColumnIdentifierEntityRefName(
                    entity_type=entity_type, ref_name="id"
                ),
                value=entity_key.id,
            )
        case identifier_t.IdentifierKeyBatchReference():
            raise ValueError(
                "batch reference identifiers are not supported for entity column retrieval"
            )
        case _:
            assert_never(entity_key)


def _read_entity_column_secret(
    secret_retrieval: SecretRetrievalEntityColumn, *, client: Client
) -> str:
    entity_type = get_column_base(secret_retrieval.column_identifier)
    listing = client.fetch_listing(
        entity_type=entity_type,
        columns=[secret_retrieval.column_identifier],
        filters=listing_t.FilterNodeColumnAnd(
            filters=(
                _entity_key_filter(
                    entity_key=secret_retrieval.entity_key, entity_type=entity_type
                ),
            )
        ),
    )
    if len(listing.results) != 1:
        raise SecretRetrievalError(
            secret_retrieval,
            f"expected exactly one matching entity, found {len(listing.results)}",
        )
    value = listing.results[0].column_values[0]
    if not isinstance(value, str):
        raise SecretRetrievalError(
            secret_retrieval, "entity column value is not a text value"
        )
    return value


def _retrieve_entity_column_secret(
    secret_retrieval: SecretRetrievalEntityColumn, profile_metadata: ProfileMetadata
) -> str:
    value_from_override = secret_override(secret_retrieval, profile_metadata)
    if value_from_override is not None:
        return value_from_override

    cache_key = (profile_metadata.name, secret_retrieval)
    cached = _ENTITY_COLUMN_SECRET_CACHE.get(cache_key)
    if cached is not None and cached.expires_at_monotonic > time.monotonic():
        return cached.value

    client = construct_client.construct_uncountable_client(
        profile_metadata, Logger(get_current_span())
    )
    value = _read_entity_column_secret(secret_retrieval, client=client)
    _ENTITY_COLUMN_SECRET_CACHE[cache_key] = _CachedEntityColumnSecret(
        value=value,
        expires_at_monotonic=time.monotonic() + _ENTITY_COLUMN_SECRET_CACHE_TTL_SECONDS,
    )
    return value


def retrieve_secret(
    secret_retrieval: SecretRetrieval, profile_metadata: ProfileMetadata
) -> str:
    match secret_retrieval:
        case SecretRetrievalEnv() | SecretRetrievalAWS():
            return retrieve_basic_secret(secret_retrieval, profile_metadata)
        case SecretRetrievalEntityColumn():
            return _retrieve_entity_column_secret(secret_retrieval, profile_metadata)
        case _:
            assert_never(secret_retrieval)
