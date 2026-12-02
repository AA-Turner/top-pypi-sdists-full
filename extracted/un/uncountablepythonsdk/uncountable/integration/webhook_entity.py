import secrets
from collections.abc import Sequence

from uncountable.core.client import Client
from uncountable.core.query.builder import QueryBuilder
from uncountable.core.query.column import (
    NullableColumn,
    TextColumn,
)
from uncountable.core.query.row import QueryRow
from uncountable.types import (
    create_or_update_entities_t,
    entity_t,
    field_values_t,
    identifier_t,
    listing_t,
)
from uncountable.types.job_definition_t import (
    ProfileMetadata,
    UncountableWebhookJobDefinition,
)
from uncountable.types.secret_retrieval_t import SecretRetrievalEntityColumn

_WEBHOOK_DEFINITION_REF_NAME = "unc_webhook_definition"
_WEBHOOK_REF_NAME_FIELD_REF_NAME = "refName"
_WEBHOOK_NAME_FIELD_REF_NAME = "name"
_WEBHOOK_URL_FIELD_REF_NAME = "core_webhook_url"
_WEBHOOK_SIGNATURE_KEY_FIELD_REF_NAME = "core_webhook_signatureKey"
_WEBHOOK_PURPOSE_FIELD_REF_NAME = "core_webhook_purpose"
_SIGNATURE_KEY_NUM_BYTES = 32


class _WebhookEntityQueryRow(QueryRow):
    ref_name = TextColumn(
        identifier=listing_t.ColumnIdentifierEntityRefName(
            entity_type=entity_t.EntityType.WEBHOOK,
            ref_name=_WEBHOOK_REF_NAME_FIELD_REF_NAME,
        ),
        nullable=NullableColumn,
    )


def webhook_signature_key_retrieval(*, job_id: str) -> SecretRetrievalEntityColumn:
    return SecretRetrievalEntityColumn(
        entity_key=identifier_t.IdentifierKeyRefName(ref_name=job_id),
        column_identifier=listing_t.ColumnIdentifierEntityRefName(
            entity_type=entity_t.EntityType.WEBHOOK,
            ref_name=_WEBHOOK_SIGNATURE_KEY_FIELD_REF_NAME,
        ),
    )


def _resolve_webhook_url(*, profile_metadata: ProfileMetadata, job_id: str) -> str:
    integration_server_base_url = profile_metadata.integration_server_base_url
    if integration_server_base_url is None:
        raise ValueError(
            "integration_server_base_url is required to resolve the webhook entity "
            f"for {profile_metadata.name}/{job_id}"
        )
    return f"{integration_server_base_url.rstrip('/')}/{profile_metadata.name}/{job_id}"


def _fetch_existing_webhook_ref_names(
    *, client: Client, job_ids: Sequence[str]
) -> set[str]:
    existing_webhooks = (
        QueryBuilder(client=client, model=_WebhookEntityQueryRow)
        .filter(_WebhookEntityQueryRow.ref_name.includes(tuple(job_ids)))
        .all()
    )
    return {
        webhook.ref_name
        for webhook in existing_webhooks
        if webhook.ref_name is not None
    }


def _text_field_value(
    *, field_ref_name: str, value: str
) -> field_values_t.FieldArgumentValue:
    return field_values_t.FieldArgumentValue(
        field_key=identifier_t.IdentifierKeyRefName(ref_name=field_ref_name),
        value=field_values_t.FieldValueText(value=value),
    )


def _build_webhook_operation(
    *, profile_metadata: ProfileMetadata, job: UncountableWebhookJobDefinition
) -> create_or_update_entities_t.EntityToCreateOrUpdate:
    # entity_key is deliberately omitted so the operation always takes the create
    # path. Supplying a ref_name key that resolves to nothing raises not-found
    # rather than creating the entity, and callers only pass jobs already known
    # to have no webhook entity.
    return create_or_update_entities_t.EntityToCreateOrUpdate(
        field_values=[],
        on_create_init_field_values=[
            _text_field_value(
                field_ref_name=_WEBHOOK_REF_NAME_FIELD_REF_NAME, value=job.id
            ),
            _text_field_value(
                field_ref_name=_WEBHOOK_NAME_FIELD_REF_NAME,
                value=f"{profile_metadata.name}/{job.id}",
            ),
            _text_field_value(
                field_ref_name=_WEBHOOK_URL_FIELD_REF_NAME,
                value=_resolve_webhook_url(
                    profile_metadata=profile_metadata, job_id=job.id
                ),
            ),
            _text_field_value(
                field_ref_name=_WEBHOOK_SIGNATURE_KEY_FIELD_REF_NAME,
                value=secrets.token_urlsafe(_SIGNATURE_KEY_NUM_BYTES),
            ),
            field_values_t.FieldArgumentValue(
                field_key=identifier_t.IdentifierKeyRefName(
                    ref_name=_WEBHOOK_PURPOSE_FIELD_REF_NAME
                ),
                value=field_values_t.FieldValueFieldOption(value=job.purpose.value),
            ),
        ],
    )


def create_missing_webhook_entities(
    *,
    client: Client,
    profile_metadata: ProfileMetadata,
    jobs: Sequence[UncountableWebhookJobDefinition],
) -> list[str]:
    existing_ref_names = _fetch_existing_webhook_ref_names(
        client=client, job_ids=[job.id for job in jobs]
    )
    missing_jobs = [job for job in jobs if job.id not in existing_ref_names]
    if len(missing_jobs) == 0:
        return []

    client.create_or_update_entities(
        entity_type=entity_t.EntityType.WEBHOOK,
        definition_key=identifier_t.IdentifierKeyRefName(
            ref_name=_WEBHOOK_DEFINITION_REF_NAME
        ),
        operations=[
            _build_webhook_operation(profile_metadata=profile_metadata, job=job)
            for job in missing_jobs
        ],
    )
    return [job.id for job in missing_jobs]
