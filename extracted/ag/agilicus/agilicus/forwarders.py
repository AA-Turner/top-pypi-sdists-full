import agilicus
from . import apps
from . import context
from .input_helpers import get_org_from_input_or_ctx, update_if_not_none
from .output.table import (
    spec_column,
    format_table,
    metadata_column,
)


def parse_resource_group_ids(rgs):
    if rgs is None:
        return None
    if rgs == ():
        return None
    if isinstance(rgs, str):
        if not rgs.strip():
            return []
        return [rg.strip() for rg in rgs.split(",") if rg.strip()]
    if isinstance(rgs, (list, tuple)):
        result = []
        for item in rgs:
            if isinstance(item, str):
                result.extend([rg.strip() for rg in item.split(",") if rg.strip()])
            elif item is not None:
                result.append(item)
        return result
    return list(rgs)


def add(ctx, **kwargs):
    token = context.get_token(ctx)
    apiclient = context.get_apiclient(ctx, token)

    org_id = get_org_from_input_or_ctx(ctx, **kwargs)
    kwargs.pop("org_id", None)

    forwarding_mode = kwargs.pop("forwarding_mode", None)
    if forwarding_mode:
        if isinstance(forwarding_mode, str):
            forwarding_mode = agilicus.ServiceForwarderMode(forwarding_mode)
        kwargs["forwarding_mode"] = forwarding_mode

    resource_group_ids = kwargs.pop("resource_group_ids", None)
    if resource_group_ids is not None and resource_group_ids != ():
        parsed_rgs = parse_resource_group_ids(resource_group_ids)
        if parsed_rgs is not None:
            kwargs["resource_group_ids"] = parsed_rgs

    allow_unauthenticated = kwargs.pop("allow_unauthenticated_clients", None)
    if allow_unauthenticated is not None:
        kwargs["allow_unauthenticated_clients"] = bool(allow_unauthenticated)

    clean_kwargs = {k: v for k, v in kwargs.items() if v is not None}
    spec = agilicus.ServiceForwarderSpec(org_id=org_id, **clean_kwargs)
    forwarder = agilicus.ServiceForwarder(spec=spec)
    return apiclient.app_services_api.create_service_forwarder(forwarder)


def query(ctx, **kwargs):
    token = context.get_token(ctx)
    apiclient = context.get_apiclient(ctx, token)
    org_id = get_org_from_input_or_ctx(ctx, **kwargs)

    kwargs["org_id"] = org_id
    params = {}
    update_if_not_none(params, kwargs)
    query_results = apiclient.app_services_api.list_service_forwarders(**params)
    return query_results.service_forwarders


def get(ctx, id, **kwargs):
    token = context.get_token(ctx)
    apiclient = context.get_apiclient(ctx, token)

    org_id = get_org_from_input_or_ctx(ctx, **kwargs)
    kwargs.pop("org_id", None)
    clean_kwargs = {k: v for k, v in kwargs.items() if v is not None}
    return apiclient.app_services_api.get_service_forwarder(
        id, org_id=org_id, **clean_kwargs
    )


def delete(ctx, id, **kwargs):
    token = context.get_token(ctx)
    apiclient = context.get_apiclient(ctx, token)

    org_id = get_org_from_input_or_ctx(ctx, **kwargs)
    kwargs.pop("org_id", None)
    return apiclient.app_services_api.delete_service_forwarder(
        id, org_id=org_id, **kwargs
    )


def replace(
    ctx,
    id,
    name=None,
    port=None,
    connector_id=None,
    application_service_id=None,
    bind_address=None,
    protocol=None,
    port_range=None,
    source_port_override=None,
    forwarding_mode=None,
    resource_group_ids=None,
    allow_unauthenticated_clients=None,
    **kwargs,
):
    token = context.get_token(ctx)
    apiclient = context.get_apiclient(ctx, token)

    org_id = get_org_from_input_or_ctx(ctx, **kwargs)
    kwargs.pop("org_id", None)

    forwarder = apiclient.app_services_api.get_service_forwarder(
        id, org_id=org_id, **kwargs
    )

    if name:
        forwarder.spec.name = name

    if port:
        forwarder.spec.port = port

    if connector_id:
        forwarder.spec.connector_id = connector_id

    if application_service_id:
        forwarder.spec.application_service_id = application_service_id

    if bind_address:
        forwarder.spec.bind_address = bind_address

    if protocol:
        forwarder.spec.protocol = protocol

    if port_range is not None:
        forwarder.spec.config = apps.configure_port(forwarder.spec.config, port_range)

    if source_port_override is not None:
        if forwarder.spec.config is None:
            forwarder.spec.config = agilicus.NetworkServiceConfig()
        forwarder.spec.config.source_port_override = apps.parse_ports(
            source_port_override
        )

    if forwarding_mode:
        if isinstance(forwarding_mode, str):
            forwarding_mode = agilicus.ServiceForwarderMode(forwarding_mode)
        forwarder.spec.forwarding_mode = forwarding_mode

    if resource_group_ids is not None and resource_group_ids != ():
        parsed_rgs = parse_resource_group_ids(resource_group_ids)
        if parsed_rgs is not None:
            forwarder.spec.resource_group_ids = parsed_rgs

    if allow_unauthenticated_clients is not None:
        forwarder.spec.allow_unauthenticated_clients = bool(
            allow_unauthenticated_clients
        )

    return apiclient.app_services_api.replace_service_forwarder(
        id, service_forwarder=forwarder
    )


def format_forwarders_as_text(ctx, forwarders):
    columns = [
        metadata_column("id"),
        spec_column("name"),
        spec_column("org_id"),
        spec_column("forwarding_mode", "mode"),
        spec_column("bind_address"),
        spec_column("port"),
        spec_column("protocol"),
        spec_column("connector_id"),
        spec_column("application_service_id", "app_service_id"),
    ]
    return format_table(ctx, forwarders, columns)
