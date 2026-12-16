from typing import Union

from agilicus import agilicus_api
from agilicus.agilicus_api import (
    AuditDestination,
    AuditDestinationSpec,
    AuditDestinationFilter,
    AuditDestinationEventLevelFilter,
    AuditDestinationDelivery,
    AuditDestinationAuthentication,
    AuditDestinationWebhookSettings,
    AuditDestinationSplunkSettings,
    HTTPBasicAuth,
    HTTPBearerAuth,
    ObjectCredential,
    ObjectCredentialSpec,
    ObjectCredentialSecrets,
    ObjectType,
    CredentialPurpose,
)

from .credentials_commands import get_oauth2_auth

from . import context
from .model_helpers import model_enum_to_list
from .model_helpers.patch import NO_CHANGE, diff_model
from .input_helpers import build_updated_model_from_dict
from .input_helpers import update_org_from_input_or_ctx
from .input_helpers import strip_none
from .pagination import normalize_page_args
from .output.table import (
    column,
    spec_column,
    format_table,
    metadata_column,
    subtable,
)

# Mirrors the destination types audit-config accepts.
DESTINATION_TYPES = [
    "file",
    "webhook",
    "graylog",
    "connector",
    "syslog",
    "google_secops",
    "splunk",
]
FILTER_TYPES = ["subsystem", "audit_agent_type", "audit_agent_id", "hostname"]
AUTH_TYPES = [
    "none",
    "http_basic",
    "http_bearer",
    "agilicus_bearer",
    "oauth2",
    "google_service_account",
]
WEBHOOK_FORMATS = ["agilicus", "unified"]
EVENT_TYPES = model_enum_to_list(AuditDestinationEventLevelFilter)
DELIVERIES = model_enum_to_list(AuditDestinationDelivery)

# The CLI uses `--google-*` options; the API model uses these field names.
GOOGLE_SECOPS_SETTINGS_FIELDS = {
    "google_project_id": "project_id",
    "google_location": "gcp_location",
    "google_instance_id": "instance_id",
}
GOOGLE_SECOPS_AUTH_TYPE = "google_service_account"

# The CLI uses --splunk-* options; the API model uses these field names.
SPLUNK_SETTINGS_FIELDS = {
    "splunk_sourcetype": "sourcetype",
    "splunk_index": "index",
    "splunk_source": "source",
    "splunk_host": "host",
    "splunk_use_ack": "use_ack",
    "splunk_event_format": "event_format",
}
SPLUNK_AUTH_TYPE = "http_basic"
SPLUNK_USERNAME = "x"
SPLUNK_EVENT_FORMATS = list(
    AuditDestinationSplunkSettings.allowed_values[("event_format",)].values()
)

AUDIT_DESTINATION_OBJECT_TYPE = "audit_destination"
AUDIT_DESTINATION_CREDENTIAL_PURPOSE = "audit_destination_auth"
# Kept for callers that imported the Google-specific names.
GOOGLE_SECOPS_OBJECT_TYPE = AUDIT_DESTINATION_OBJECT_TYPE
GOOGLE_SECOPS_CREDENTIAL_PURPOSE = AUDIT_DESTINATION_CREDENTIAL_PURPOSE

page_fields = ["id", "name", "org_id"]


def _get_properties(property_names, properties) -> dict:
    result = {}
    no_entry = object()
    for key in property_names:
        val = properties.get(key, no_entry)
        if val != no_entry:
            result[key] = val
    return result


def _get_audit_destination_properties(properties) -> dict:
    result = _get_properties(
        [
            "name",
            "org_id",
            "comment",
            "destination_type",
            "location",
            "enabled",
            "event_level_filter",
            "delivery",
        ],
        properties,
    )
    # The generated model rejects a plain string for these enum fields, both
    # when the spec is created and when it is rebuilt for an update.
    if result.get("delivery") is not None:
        result["delivery"] = AuditDestinationDelivery(result["delivery"])
    if result.get("event_level_filter") is not None:
        result["event_level_filter"] = AuditDestinationEventLevelFilter(
            result["event_level_filter"]
        )
    return result


def _get_basic_auth(properties):
    existing = properties.get("http_basic", {})
    props = _get_properties(["username", "password"], properties)
    existing.update(props)

    if not existing:
        return None

    return HTTPBasicAuth(
        username=existing.get("username", ""), password=existing.get("password", "")
    )


def _get_bearer_auth(properties):
    existing = properties.get("http_bearer", {})
    props = _get_properties(["token"], properties)
    existing.update(props)

    if not existing:
        return None

    return HTTPBearerAuth(**existing)


def _build_webhook_settings(existing, properties):
    for key, value in properties.items():
        parts = key.split("webhook_", 2)
        if len(parts) != 2 or value is None:
            continue
        existing[parts[1]] = value
    if not existing:
        return None

    return AuditDestinationWebhookSettings(**existing)


def _build_routing(existing, properties):
    if existing is None:
        existing = {}
    for key, value in properties.items():
        parts = key.split("routing_", 2)
        if len(parts) != 2 or value is None:
            continue
        if isinstance(value, tuple):
            value = list(value)
        existing[parts[1]] = value
    if not existing:
        return None

    if not isinstance(existing, dict):
        existing = existing.to_dict()
    if existing:
        existing.setdefault("external", False)
    return agilicus_api.AuditDestinationRouting(**existing)


def _build_authentication(properties):
    auth_type = properties.get("authentication_type", None)
    if not auth_type:
        return None

    auth = AuditDestinationAuthentication(authentication_type=auth_type)

    basic_auth = _get_basic_auth(properties)
    bearer_auth = _get_bearer_auth(properties)
    oauth2_auth = get_oauth2_auth({}, properties)

    if basic_auth is not None:
        auth.http_basic = basic_auth

    if bearer_auth is not None:
        auth.http_bearer = bearer_auth

    if oauth2_auth is not None:
        auth.oauth2 = oauth2_auth

    return auth


def _update_authentication(
    auth: Union[AuditDestinationAuthentication, None], properties: dict
):
    as_dict = {} if auth is None else auth.to_dict()

    as_dict.update(properties)

    return _build_authentication(as_dict)


def _update_webhook_settings(
    settings: AuditDestinationWebhookSettings | None, properties: dict
):
    if settings is None:
        as_dict = {}
    else:
        as_dict = settings.to_dict()

    result = _build_webhook_settings(as_dict, properties)
    return result


def _build_google_secops_settings(existing, properties):
    if existing is None:
        existing = {}
    elif not isinstance(existing, dict):
        existing = existing.to_dict()

    for key, field in GOOGLE_SECOPS_SETTINGS_FIELDS.items():
        value = properties.get(key)
        if value is not None:
            existing[field] = value

    if not existing:
        return None

    return agilicus_api.AuditDestinationSpecGoogleSecopsSettings(**existing)


def _build_splunk_settings(existing, properties):
    if existing is None:
        existing = {}
    elif not isinstance(existing, dict):
        existing = existing.to_dict()

    for key, field in SPLUNK_SETTINGS_FIELDS.items():
        value = properties.get(key)
        if value is not None:
            existing[field] = value

    if not existing:
        return None

    return AuditDestinationSplunkSettings(**existing)


def _destination_id_from_result(result) -> str | None:
    if not isinstance(result, dict):
        return None
    metadata = result.get("metadata") or {}
    return metadata.get("id")


def _object_credential_id(credential) -> str | None:
    metadata = credential.metadata
    if metadata is None:
        return None
    return metadata.id


def _store_audit_destination_credential(
    ctx, destination_id, secrets, org_id=None, apiclient=None
):
    """Store an object credential the auditor reads for a destination.

    The credential is stored as ``object_type=audit_destination`` and
    ``purpose=audit_destination_auth``, matching what the auditor expects.
    """
    if apiclient is None:
        apiclient = context.get_apiclient_from_ctx(ctx)

    spec = ObjectCredentialSpec(
        object_id=destination_id,
        object_type=ObjectType(AUDIT_DESTINATION_OBJECT_TYPE),
        purpose=CredentialPurpose(AUDIT_DESTINATION_CREDENTIAL_PURPOSE),
        priority=0,
        secrets=secrets,
    )
    if org_id is not None:
        spec.org_id = org_id

    credential = ObjectCredential(spec=spec)
    return apiclient.credentials_api.create_object_credential(credential).to_dict()


def _upsert_audit_destination_credential(
    ctx, destination_id, secrets, org_id=None, apiclient=None
):
    """Create or replace the auditor credential for a destination."""
    if apiclient is None:
        apiclient = context.get_apiclient_from_ctx(ctx)

    list_kwargs = {
        "object_type": AUDIT_DESTINATION_OBJECT_TYPE,
        "object_id": destination_id,
        "purpose": AUDIT_DESTINATION_CREDENTIAL_PURPOSE,
    }
    if org_id is not None:
        list_kwargs["org_id"] = org_id

    existing = apiclient.credentials_api.list_object_credentials(
        **list_kwargs
    ).object_credentials

    if not existing:
        return _store_audit_destination_credential(
            ctx,
            destination_id,
            secrets,
            org_id=org_id,
            apiclient=apiclient,
        )

    credential_id = _object_credential_id(existing[0])
    credential = apiclient.credentials_api.get_object_credential(
        credential_id, org_id=org_id
    )
    before = credential.to_dict()
    credential.spec.secrets = secrets
    patch = diff_model(before, credential.to_dict())
    if patch is NO_CHANGE:
        return before
    effective_org_id = (
        org_id
        if org_id is not None
        else getattr(getattr(credential, "spec", None), "org_id", None)
    )
    return apiclient.credentials_api.patch_object_credential_merge(
        credential_id, effective_org_id, patch
    ).to_dict()


def _delete_audit_destination_credentials(
    ctx, destination_id, org_id=None, apiclient=None
):
    """Delete the auditor credentials for a destination that no longer exists.

    Deleting an audit destination does not delete its object credential, and a
    stale HEC token or service-account key would stay usable in the credential
    store. Remove every credential bound to the destination id.
    """
    if apiclient is None:
        apiclient = context.get_apiclient_from_ctx(ctx)

    list_kwargs = {
        "object_type": AUDIT_DESTINATION_OBJECT_TYPE,
        "object_id": destination_id,
        "purpose": AUDIT_DESTINATION_CREDENTIAL_PURPOSE,
    }
    if org_id is not None:
        list_kwargs["org_id"] = org_id

    existing = apiclient.credentials_api.list_object_credentials(
        **list_kwargs
    ).object_credentials

    delete_kwargs = {}
    if org_id is not None:
        delete_kwargs["org_id"] = org_id

    for credential in existing:
        apiclient.credentials_api.delete_object_credential(
            _object_credential_id(credential), **delete_kwargs
        )

    return len(existing)


def _store_google_service_account_credential(
    ctx, destination_id, service_account_json, org_id=None, apiclient=None
):
    return _store_audit_destination_credential(
        ctx,
        destination_id,
        ObjectCredentialSecrets(service_account_json=service_account_json),
        org_id=org_id,
        apiclient=apiclient,
    )


def _upsert_google_service_account_credential(
    ctx, destination_id, service_account_json, org_id=None, apiclient=None
):
    return _upsert_audit_destination_credential(
        ctx,
        destination_id,
        ObjectCredentialSecrets(service_account_json=service_account_json),
        org_id=org_id,
        apiclient=apiclient,
    )


def list_audit_destinations(ctx, get_all=False, limit=None, **kwargs):
    apiclient = context.get_apiclient_from_ctx(ctx)
    update_org_from_input_or_ctx(kwargs, ctx, **kwargs)
    params = strip_none(kwargs)
    params = normalize_page_args(params)
    if not get_all:
        if limit is None:
            limit = 500
        return apiclient.audits_api.list_audit_destinations(
            limit=limit, **params
        ).audit_destinations
    return [
        x
        for x in apiclient.audits_api.list_audit_destinations.auto_paging_iter(
            limit=limit, **params
        )
    ]


def add_audit_destination(ctx, **kwargs):
    apiclient = context.get_apiclient_from_ctx(ctx)
    update_org_from_input_or_ctx(kwargs, ctx, **kwargs)
    kwargs = strip_none(kwargs)

    splunk_token = None
    if kwargs.get("destination_type") == "splunk":
        # The API rejects a HEC token in the destination spec. Keep it out and
        # store it as the object credential the auditor reads instead.
        splunk_token = kwargs.pop("password", None)
        kwargs.setdefault("authentication_type", SPLUNK_AUTH_TYPE)
        kwargs.setdefault("username", SPLUNK_USERNAME)

    audit_properties = _get_audit_destination_properties(kwargs)
    spec = AuditDestinationSpec(filters=[], **audit_properties)
    spec.authentication = _build_authentication(kwargs)
    webhook_settings = _build_webhook_settings({}, kwargs)
    if webhook_settings:
        spec.webhook_settings = webhook_settings

    google_secops_settings = _build_google_secops_settings(None, kwargs)
    if google_secops_settings is not None:
        spec.google_secops_settings = google_secops_settings

    splunk_settings = _build_splunk_settings(None, kwargs)
    if splunk_settings is not None:
        spec.splunk_settings = splunk_settings

    routing = _build_routing({}, kwargs)
    if routing is not None:
        spec.routing = routing

    model = AuditDestination(spec=spec)
    result = apiclient.audits_api.create_audit_destination(model).to_dict()

    service_account_json = kwargs.get("service_account_json")
    if service_account_json:
        _store_google_service_account_credential(
            ctx,
            _destination_id_from_result(result),
            service_account_json,
            org_id=kwargs.get("org_id"),
            apiclient=apiclient,
        )

    if splunk_token:
        _store_audit_destination_credential(
            ctx,
            _destination_id_from_result(result),
            ObjectCredentialSecrets(
                username=kwargs.get("username", SPLUNK_USERNAME),
                password=splunk_token,
                encrypt=False,
            ),
            org_id=kwargs.get("org_id"),
            apiclient=apiclient,
        )

    return result


def _get_audit_destination(ctx, apiclient, destination_id, **kwargs):
    update_org_from_input_or_ctx(kwargs, ctx, **kwargs)
    return apiclient.audits_api.get_audit_destination(destination_id, **kwargs)


def show_audit_destination(ctx, destination_id, **kwargs):
    apiclient = context.get_apiclient_from_ctx(ctx)
    return _get_audit_destination(ctx, apiclient, destination_id, **kwargs).to_dict()


def delete_audit_destination(ctx, destination_id, **kwargs):
    apiclient = context.get_apiclient_from_ctx(ctx)
    update_org_from_input_or_ctx(kwargs, ctx, **kwargs)
    result = apiclient.audits_api.delete_audit_destination(destination_id, **kwargs)
    _delete_audit_destination_credentials(
        ctx, destination_id, org_id=kwargs.get("org_id"), apiclient=apiclient
    )
    return result


def update_audit_destination(ctx, destination_id, clear_extra_locations=False, **kwargs):
    apiclient = context.get_apiclient_from_ctx(ctx)
    get_args = {}
    update_org_from_input_or_ctx(get_args, ctx, **kwargs)
    mapping = _get_audit_destination(ctx, apiclient, destination_id, **get_args)
    before = mapping.to_dict()

    kwargs = strip_none(kwargs)

    previous_type = mapping.spec.destination_type
    destination_type = kwargs.get("destination_type") or previous_type
    splunk_token = None
    if destination_type == "splunk":
        # The API rejects a HEC token in the destination spec. Keep it out and
        # upsert it as the object credential the auditor reads instead.
        splunk_token = kwargs.pop("password", None)
        kwargs.setdefault("authentication_type", SPLUNK_AUTH_TYPE)
        kwargs.setdefault("username", SPLUNK_USERNAME)

    audit_properties = _get_audit_destination_properties(kwargs)
    auth = mapping.spec.authentication
    webhook_settings = mapping.spec.webhook_settings
    google_secops_settings = mapping.spec.google_secops_settings
    splunk_settings = mapping.spec.splunk_settings

    # Clear out the old auth which failds with build_updated_model
    del mapping.spec["authentication"]
    del mapping.spec["webhook_settings"]
    if "google_secops_settings" in mapping.spec:
        del mapping.spec["google_secops_settings"]
    if "splunk_settings" in mapping.spec:
        del mapping.spec["splunk_settings"]
    mapping.spec = build_updated_model_from_dict(
        AuditDestinationSpec, mapping.spec, audit_properties
    )
    # A splunk destination must not inherit the previous type's password or
    # bearer configuration, and the HEC token is stored as a credential, not in
    # the spec. Build its authentication from the options alone.
    if destination_type == "splunk":
        auth = _build_authentication(kwargs)
    else:
        auth = _update_authentication(auth, kwargs)
    if auth is not None:
        mapping.spec.authentication = auth

    # Only send settings for the type the destination will have. Sending the
    # old type's settings with a replacement makes the API conflict with the
    # row it is about to clear.
    if destination_type == "webhook":
        webhook_settings = _update_webhook_settings(webhook_settings, kwargs)
        if webhook_settings is not None:
            mapping.spec.webhook_settings = webhook_settings

    if destination_type == "google_secops":
        google_secops_settings = _build_google_secops_settings(
            google_secops_settings, kwargs
        )
        if google_secops_settings is not None:
            mapping.spec.google_secops_settings = google_secops_settings

    if destination_type == "splunk":
        splunk_settings = _build_splunk_settings(splunk_settings, kwargs)
        if splunk_settings is not None:
            mapping.spec.splunk_settings = splunk_settings

    if clear_extra_locations:
        kwargs["routing_extra_locations"] = []
    routing = _build_routing(mapping.spec.routing, kwargs)
    if routing is not None:
        mapping.spec.routing = routing

    patch = diff_model(before, mapping.to_dict())
    if patch is NO_CHANGE:
        result = before
    else:
        result = apiclient.audits_api.patch_audit_destination_merge(
            destination_id, get_args["org_id"], patch
        ).to_dict()

    # Credentials are bound to the destination id, not to its type, and the
    # auditor applies them whatever the type is. A HEC token left behind by a
    # type change would become another destination's basic-auth password.
    if destination_type != previous_type and previous_type in (
        "splunk",
        "google_secops",
    ):
        _delete_audit_destination_credentials(
            ctx,
            destination_id,
            org_id=get_args.get("org_id"),
            apiclient=apiclient,
        )

    service_account_json = kwargs.get("service_account_json")
    if service_account_json:
        _upsert_google_service_account_credential(
            ctx,
            destination_id,
            service_account_json,
            org_id=get_args.get("org_id"),
            apiclient=apiclient,
        )

    if splunk_token:
        _upsert_audit_destination_credential(
            ctx,
            destination_id,
            ObjectCredentialSecrets(
                username=kwargs.get("username", SPLUNK_USERNAME),
                password=splunk_token,
                encrypt=False,
            ),
            org_id=get_args.get("org_id"),
            apiclient=apiclient,
        )

    return result


def add_audit_destination_filter(ctx, destination_id, filter_type, value, **kwargs):
    apiclient = context.get_apiclient_from_ctx(ctx)
    get_args = {}
    update_org_from_input_or_ctx(get_args, ctx, **kwargs)
    mapping = _get_audit_destination(ctx, apiclient, destination_id, **get_args)
    before = mapping.to_dict()
    filter = AuditDestinationFilter(filter_type, or_list=list(value))

    mapping.spec.filters.append(filter)
    patch = diff_model(before, mapping.to_dict())
    if patch is NO_CHANGE:
        return before
    return apiclient.audits_api.patch_audit_destination_merge(
        destination_id, get_args["org_id"], patch
    ).to_dict()


def delete_audit_destination_filter(ctx, destination_id, filter_type, value, **kwargs):
    apiclient = context.get_apiclient_from_ctx(ctx)
    get_args = {}
    update_org_from_input_or_ctx(get_args, ctx, **kwargs)
    mapping = _get_audit_destination(ctx, apiclient, destination_id, **get_args)
    before = mapping.to_dict()
    remaining = []
    total = 0
    for filter in mapping.spec.filters:
        if filter.filter_type != filter_type:
            remaining.append(filter)
            continue
        if value is not None:
            values = set()
            if filter.value is not None:
                values.add(filter.value)
            if filter.or_list is not None:
                values.update(filter.or_list)

            if set(value) != values:
                remaining.append(filter)
            continue
        total += 1
    mapping.spec.filters = remaining

    patch = diff_model(before, mapping.to_dict())
    if patch is NO_CHANGE:
        return before
    return apiclient.audits_api.patch_audit_destination_merge(
        destination_id, get_args["org_id"], patch
    ).to_dict()


def format_audit_destinations_as_text(ctx, resources):
    filter_columns = [
        column("filter_type"),
        column("value"),
        column("or_list"),
    ]
    columns = [
        metadata_column("id"),
        spec_column("org_id"),
        spec_column("name"),
        spec_column("destination_type"),
        spec_column("delivery"),
        spec_column("splunk_settings.sourcetype", "splunk_sourcetype"),
        spec_column("splunk_settings.index", "splunk_index"),
        spec_column("location"),
        spec_column("comment"),
        spec_column("enabled"),
        spec_column("authentication.authentication_type", "authentication_type"),
        spec_column("google_secops_settings.project_id", "secops_project"),
        spec_column("google_secops_settings.gcp_location", "secops_location"),
        spec_column("google_secops_settings.instance_id", "secops_instance"),
        subtable(ctx, "filters", filter_columns, subobject_name="spec"),
    ]

    return format_table(ctx, resources, columns)
