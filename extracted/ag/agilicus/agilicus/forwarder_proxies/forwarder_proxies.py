import uuid

import agilicus
from .. import apps
from .. import context
from ..forwarders import parse_resource_group_ids
from ..input_helpers import get_org_from_input_or_ctx, update_if_not_none
from ..output.table import (
    format_table,
    metadata_column,
    spec_column,
)

PROXY_FORWARDING_MODES = ("proxy", "sni")


def _default_proxy_name(forwarding_mode, connector_id=None):
    prefix = "sni_proxy" if forwarding_mode == "sni" else "forward_proxy"
    suffix = uuid.uuid4().hex[:8]
    if connector_id:
        return f"{prefix}_{connector_id}_{suffix}"
    return f"{prefix}_{suffix}"


def _first_port_from_ranges(port_ranges):
    if not port_ranges:
        return None
    first = port_ranges[0].port
    if not first:
        return None
    return int(str(first).split("-")[0])


def add_forwarder_proxy(
    ctx,
    name=None,
    forwarding_mode="proxy",
    connector_id=None,
    bind_address=None,
    source_port=None,
    port=None,
    resource_group_ids=None,
    allow_unauthenticated_clients=True,
    protocol="tcp",
    **kwargs,
):
    token = context.get_token(ctx)
    apiclient = context.get_apiclient(ctx, token)
    org_id = get_org_from_input_or_ctx(ctx, **kwargs)

    mode_str = (forwarding_mode or "proxy").lower()
    if not name:
        name = _default_proxy_name(mode_str, connector_id=connector_id)

    spec_kwargs = {
        "name": name,
        "org_id": org_id,
        "protocol": protocol or "tcp",
        "forwarding_mode": agilicus.ServiceForwarderMode(mode_str),
        "allow_unauthenticated_clients": (
            True
            if allow_unauthenticated_clients is None
            else bool(allow_unauthenticated_clients)
        ),
    }

    if bind_address is not None:
        spec_kwargs["bind_address"] = bind_address
    else:
        spec_kwargs["bind_address"] = ""

    if connector_id is not None:
        spec_kwargs["connector_id"] = connector_id

    parsed_rgs = parse_resource_group_ids(resource_group_ids)
    spec_kwargs["resource_group_ids"] = parsed_rgs if parsed_rgs is not None else []

    config = None
    if bind_address:
        config = agilicus.NetworkServiceConfig(source_address_override=bind_address)

    if source_port is not None and str(source_port).strip() != "":
        source_ports = apps.parse_ports(str(source_port))
        if config is None:
            config = agilicus.NetworkServiceConfig()
        config.source_port_override = source_ports
        if port is None:
            port = _first_port_from_ranges(source_ports)

    if config is not None:
        spec_kwargs["config"] = config

    if port is not None:
        spec_kwargs["port"] = port

    spec = agilicus.ServiceForwarderSpec(**spec_kwargs)
    forwarder = agilicus.ServiceForwarder(spec=spec)
    return apiclient.app_services_api.create_service_forwarder(forwarder)


def list_forwarder_proxies(ctx, **kwargs):
    token = context.get_token(ctx)
    apiclient = context.get_apiclient(ctx, token)
    org_id = get_org_from_input_or_ctx(ctx, **kwargs)
    kwargs.pop("org_id", None)

    modes = kwargs.pop("forwarding_mode", None)
    if modes:
        forwarding_modes = [agilicus.ServiceForwarderMode(m.lower()) for m in modes]
    else:
        forwarding_modes = [
            agilicus.ServiceForwarderMode(m) for m in PROXY_FORWARDING_MODES
        ]

    includes_any_label = kwargs.pop("includes_any_label", None)
    if includes_any_label == () or not includes_any_label:
        includes_any_label = None
    else:
        includes_any_label = list(includes_any_label)

    params = {
        "org_id": org_id,
        "forwarding_modes": forwarding_modes,
    }
    if includes_any_label is not None:
        params["includes_any_label"] = includes_any_label
    update_if_not_none(params, kwargs)
    query_results = apiclient.app_services_api.list_service_forwarders(**params)
    return query_results.service_forwarders


def update_forwarder_proxy(
    ctx,
    id,
    name=None,
    forwarding_mode=None,
    connector_id=None,
    bind_address=None,
    source_port=None,
    port=None,
    resource_group_ids=None,
    allow_unauthenticated_clients=None,
    protocol=None,
    **kwargs,
):
    token = context.get_token(ctx)
    apiclient = context.get_apiclient(ctx, token)
    org_id = get_org_from_input_or_ctx(ctx, **kwargs)

    spec = {}
    if name is not None:
        spec["name"] = name
    if connector_id is not None:
        spec["connector_id"] = connector_id or None
    if protocol is not None:
        spec["protocol"] = protocol
    if forwarding_mode is not None:
        spec["forwarding_mode"] = forwarding_mode.lower()

    config = {}
    if bind_address is not None:
        spec["bind_address"] = bind_address
        config["source_address_override"] = bind_address or None

    if source_port is not None:
        if str(source_port).strip() == "":
            config["source_port_override"] = None
            if port is None:
                spec["port"] = None
        else:
            source_ports = apps.parse_ports(str(source_port))
            config["source_port_override"] = [item.to_dict() for item in source_ports]
            if port is None:
                spec["port"] = _first_port_from_ranges(source_ports)

    if config:
        spec["config"] = config

    if port is not None:
        spec["port"] = port

    if resource_group_ids is not None and resource_group_ids != ():
        parsed_rgs = parse_resource_group_ids(resource_group_ids)
        if parsed_rgs is not None:
            spec["resource_group_ids"] = parsed_rgs

    if allow_unauthenticated_clients is not None:
        spec["allow_unauthenticated_clients"] = bool(allow_unauthenticated_clients)

    patch = {"spec": spec} if spec else {}
    return apiclient.app_services_api.patch_service_forwarder_merge(
        id, patch, org_id=org_id
    )


def delete_forwarder_proxy(ctx, id, **kwargs):
    token = context.get_token(ctx)
    apiclient = context.get_apiclient(ctx, token)
    org_id = get_org_from_input_or_ctx(ctx, **kwargs)
    return apiclient.app_services_api.delete_service_forwarder(id, org_id=org_id)


def format_forwarder_proxies_as_text(ctx, proxies):
    columns = [
        metadata_column("id"),
        spec_column("name"),
        spec_column("org_id"),
        spec_column("forwarding_mode", "mode"),
        spec_column("bind_address"),
        spec_column("port"),
        spec_column("connector_id"),
        spec_column("resource_group_ids"),
        spec_column("allow_unauthenticated_clients", "allow_unauth"),
    ]
    return format_table(ctx, proxies, columns)
