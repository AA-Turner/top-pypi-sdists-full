import agilicus
import operator
import sys
import json

from typing import List

from . import context
from .general_helpers import find_object
from .input_helpers import get_org_from_input_or_ctx
from .input_helpers import update_org_from_input_or_ctx
from .input_helpers import pop_item_if_none
from .input_helpers import strip_none
from .input_helpers import build_updated_model
from .input_helpers import update_attrs_if_not_none
from .model_helpers.patch import NO_CHANGE, diff_model
from .output.table import (
    column,
    mapped_column,
    metadata_column,
    spec_column,
    subtable,
    format_table,
)


def _org_query_kwargs(org_id):
    return {"org_id": org_id} if org_id is not None else {}


def _patch_issuer_diff(apiclient, issuer_id, before, issuer_obj, **kwargs):
    patch = diff_model(before, issuer_obj.to_dict())
    if patch is NO_CHANGE:
        return issuer_obj.to_dict()
    return apiclient.issuers_api.patch_issuer_merge(issuer_id, patch, **kwargs).to_dict()


def _get_issuer(ctx, id, client, **kwargs):
    org_id = get_org_from_input_or_ctx(ctx, **kwargs)
    issuer = client.issuers_api.get_issuer(id, org_id=org_id)

    return issuer


def list_issuer_roots(ctx, **kwargs):
    token = context.get_token(ctx)
    apiclient = context.get_apiclient(ctx, token)
    pop_item_if_none(kwargs)
    query_results = apiclient.issuers_api.list_issuer_roots(**kwargs)
    if query_results:
        return query_results.issuer_roots


def query(ctx, **kwargs):
    token = context.get_token(ctx)
    apiclient = context.get_apiclient(ctx, token)
    update_org_from_input_or_ctx(kwargs, ctx, **kwargs)
    pop_item_if_none(kwargs)
    query_results = apiclient.issuers_api.list_issuers(**kwargs)
    if query_results:
        return query_results.issuer_extensions
    return


def format_issuers_for_garbage_collection(ctx, issuers):
    columns = [
        column("id"),
        column("issuer"),
        mapped_column("org_id", "org id"),
        column("enabled"),
    ]
    return format_table(ctx, issuers, columns)


def show(ctx, issuer_id, **kwargs):
    token = context.get_token(ctx)
    apiclient = context.get_apiclient(ctx, token)
    update_org_from_input_or_ctx(kwargs, ctx, **kwargs)
    return _get_issuer(ctx, issuer_id, apiclient, **kwargs).to_dict()


def reset_service_account(ctx, issuer_id, **kwargs):
    apiclient = context.get_apiclient_from_ctx(ctx)
    update_org_from_input_or_ctx(kwargs, ctx, **kwargs)
    body = agilicus.ServiceAccountResetBody(issuer_id=issuer_id, org_id=kwargs["org_id"])
    return apiclient.issuers_api.reset_service_account(body).to_dict()


def show_well_known(ctx, issuer_id, **kwargs):
    apiclient = context.get_apiclient_from_ctx(ctx)
    update_org_from_input_or_ctx(kwargs, ctx, **kwargs)
    return apiclient.issuers_api.get_wellknown_issuer_info(issuer_id, **kwargs).to_dict()


def format_well_known_issuer_info(ctx, info):
    columns = [
        column("issuer_id"),
        column("supported_mfa_methods"),
    ]
    return format_table(ctx, info, columns)


def list_well_known(ctx, **kwargs):
    apiclient = context.get_apiclient_from_ctx(ctx)
    update_org_from_input_or_ctx(kwargs, ctx, **kwargs)
    kwargs = strip_none(kwargs)
    return apiclient.issuers_api.list_wellknown_issuer_info(**kwargs).well_known_info


def add(ctx, issuer, org_id, parent_issuer=None, upstream_redirect_uri=None, **kwargs):
    token = context.get_token(ctx)
    apiclient = context.get_apiclient(ctx, token)
    issuer_model = agilicus.Issuer(issuer=issuer, org_id=org_id)
    if parent_issuer is not None:
        issuer_model.parent_issuer = parent_issuer
    if upstream_redirect_uri is not None:
        issuer_model.upstream_redirect_uri = upstream_redirect_uri
    try:
        return apiclient.issuers_api.create_issuer(issuer_model).to_dict()
    except agilicus.ApiException as e:
        if e.status == 409:
            print(f"error creating issuer reason: {e.reason}", file=sys.stderr)
            iss = _get_issuer_helper(apiclient, org_id, issuer)
            if not iss:
                # If there's a conflict
                return json.loads(e.body)
            return iss
        else:
            raise


def _get_issuer_helper(apiclient, org_id, issuer):
    params = {}
    params["org_id"] = org_id
    issuers = apiclient.issuers_api.list_issuers(**params)["issuer_extensions"]
    for iss in issuers:
        if iss.issuer == issuer:
            return {"id": iss.id}
    return {}


def update_root(ctx, issuer_id, **kwargs):
    apiclient = context.get_apiclient_from_ctx(ctx)
    kwargs.pop("org_id", None)
    patch = {k: v for k, v in kwargs.items() if v is not None}
    return apiclient.issuers_api.patch_root_merge(issuer_id, patch).to_dict()


def update_extension(ctx, issuer_id, **kwargs):
    apiclient = context.get_apiclient_from_ctx(ctx)
    org_id = get_org_from_input_or_ctx(ctx, **kwargs)
    kwargs.pop("org_id", None)
    patch = {k: v for k, v in kwargs.items() if v is not None}
    patch_kwargs = {"org_id": org_id} if org_id is not None else {}
    return apiclient.issuers_api.patch_issuer_merge(
        issuer_id, patch, **patch_kwargs
    ).to_dict()


def delete(ctx, issuer_id, **kwargs):
    token = context.get_token(ctx)
    org_id = get_org_from_input_or_ctx(ctx, **kwargs)
    apiclient = context.get_apiclient(ctx, token)
    return apiclient.issuers_api.delete_root(issuer_id, org_id=org_id)


def update_managed_upstreams(
    ctx, issuer_id, name, status, org_id=None, prompt_select_account=None, **kwargs
):
    token = context.get_token(ctx)
    org_id = get_org_from_input_or_ctx(ctx, org_id=org_id)
    apiclient = context.get_apiclient(ctx, token)
    issuer = _get_issuer(ctx, issuer_id, apiclient, org_id=org_id, **kwargs)

    if not issuer:
        print(f"Cannot find issuer {issuer_id}")
        return

    before = issuer.to_dict()
    for upstream in issuer.managed_upstreams:
        if upstream.name == name:
            if status is not None:
                upstream.enabled = status
            if prompt_select_account is not None:
                upstream.prompt_select_account = prompt_select_account

            patch_kwargs = {"org_id": org_id} if org_id is not None else {}
            patch_kwargs.update(kwargs)
            return _patch_issuer_diff(
                apiclient, issuer_id, before, issuer, **patch_kwargs
            )
    print(f"{name} is not a managed upstream. Options are:")
    print([x.name for x in issuer.managed_upstreams])
    return


def update_oidc_upstreams(
    ctx,
    issuer_id,
    name,
    icon,
    issuer_uri,
    client_id,
    client_secret,
    issuer_external_host,
    username_key,
    user_id_key,
    email_key,
    email_verification_required,
    request_user_info,
    auto_create_status,
    prompt_mode,
    oidc_flavor,
    client_authorization_type=None,
    **kwargs,
):
    token = context.get_token(ctx)
    apiclient = context.get_apiclient(ctx, token)
    org_id = get_org_from_input_or_ctx(ctx, **kwargs)
    kwargs.pop("org_id", None)
    issuer = _get_issuer(ctx, issuer_id, apiclient, org_id=org_id, **kwargs)

    if not issuer:
        print(f"Cannot find issuer {issuer_id}")
        return

    before = issuer.to_dict()
    for upstream in issuer.oidc_upstreams:
        if upstream.name == name:
            if icon is not None:
                upstream.icon = icon
            if issuer_uri is not None:
                upstream.issuer = issuer_uri
            if client_id is not None:
                upstream.client_id = client_id
            if client_secret is not None:
                upstream.client_secret = client_secret
            if issuer_external_host is not None:
                upstream.issuer_external_host = issuer_external_host
            if username_key is not None:
                upstream.username_key = username_key
            if user_id_key is not None:
                upstream.user_id_key = user_id_key
            if email_key is not None:
                upstream.email_key = email_key
            if email_verification_required is not None:
                upstream.email_verification_required = email_verification_required
            if request_user_info is not None:
                upstream.request_user_info = request_user_info
            if auto_create_status is not None:
                auto_create_status = agilicus.AutoCreateStatus(auto_create_status)
                upstream.auto_create_status = auto_create_status
            if prompt_mode is not None:
                upstream.prompt_mode = prompt_mode
            if oidc_flavor is not None:
                upstream.oidc_flavor = oidc_flavor
            if client_authorization_type is not None:
                upstream.client_authorization_type = client_authorization_type
            patch_kwargs = {"org_id": org_id} if org_id is not None else {}
            patch_kwargs.update(kwargs)
            return _patch_issuer_diff(
                apiclient, issuer_id, before, issuer, **patch_kwargs
            )
    print(f"{name} is not an oidc upstream")
    return


def add_oidc_upstreams(
    ctx,
    issuer_id,
    name,
    icon,
    issuer_uri,
    client_id,
    client_secret,
    issuer_external_host,
    username_key,
    user_id_key,
    email_key,
    email_verification_required,
    request_user_info,
    auto_create_status,
    oidc_flavor,
    **kwargs,
):
    token = context.get_token(ctx)
    apiclient = context.get_apiclient(ctx, token)
    org_id = get_org_from_input_or_ctx(ctx, **kwargs)
    issuer = _get_issuer(ctx, issuer_id, apiclient, **kwargs)

    if not issuer:
        print(f"Cannot find issuer {issuer_id}")
        return

    before = issuer.to_dict()

    upstream = agilicus.OIDCUpstreamIdentityProvider(
        name,
        issuer_uri,
        client_id,
        icon=icon,
        client_secret=client_secret,
        email_verification_required=email_verification_required,
        request_user_info=request_user_info,
        oidc_flavor=oidc_flavor,
    )
    if issuer_external_host:
        upstream.issuer_external_host = issuer_external_host
    if username_key:
        upstream.username_key = username_key
    if email_key:
        upstream.email_key = email_key
    if user_id_key:
        upstream.user_id_key = user_id_key
    if auto_create_status:
        upstream.auto_create_status = agilicus.AutoCreateStatus(auto_create_status)

    issuer.oidc_upstreams.append(upstream)
    kwargs.pop("org_id", None)
    patch_kwargs = {"org_id": org_id} if org_id is not None else {}
    patch_kwargs.update(kwargs)
    return _patch_issuer_diff(apiclient, issuer_id, before, issuer, **patch_kwargs)


def delete_oidc_upstreams(ctx, issuer_id, name, **kwargs):
    token = context.get_token(ctx)
    apiclient = context.get_apiclient(ctx, token)
    org_id = get_org_from_input_or_ctx(ctx, **kwargs)
    kwargs.pop("org_id", None)
    issuer = _get_issuer(ctx, issuer_id, apiclient, org_id=org_id, **kwargs)

    if not issuer:
        print(f"Cannot find issuer {issuer_id}")
        return

    before = issuer.to_dict()
    for upstream in issuer.oidc_upstreams:
        if upstream.name == name:
            issuer.oidc_upstreams.remove(upstream)
            patch_kwargs = {"org_id": org_id} if org_id is not None else {}
            patch_kwargs.update(kwargs)
            _patch_issuer_diff(apiclient, issuer_id, before, issuer, **patch_kwargs)
            return

    print(f"{name} is not an oidc upstream")
    return


def query_clients(ctx, **kwargs):
    token = context.get_token(ctx)
    apiclient = context.get_apiclient(ctx, token)
    org_id = get_org_from_input_or_ctx(ctx, **kwargs)
    pop_item_if_none(kwargs)
    if org_id:
        kwargs["org_id"] = org_id
    query_results = apiclient.issuers_api.list_clients(**kwargs)
    if query_results:
        return query_results.clients
    return


def show_client(ctx, client_id, **kwargs):
    token = context.get_token(ctx)
    apiclient = context.get_apiclient(ctx, token)
    update_org_from_input_or_ctx(kwargs, ctx, **kwargs)
    return apiclient.issuers_api.get_client(client_id, **kwargs).to_dict()


def _get_metadata_contents(metadata_file, metadata_text):
    if metadata_text is not None:
        return metadata_text

    if not metadata_file:
        return None

    with open(metadata_file, "r") as metadata_input:
        return metadata_input.read()


def add_client(
    ctx,
    issuer_id,
    name,
    metadata_file,
    metadata_text,
    **kwargs,
):
    token = context.get_token(ctx)
    apiclient = context.get_apiclient(ctx, token)
    update_org_from_input_or_ctx(kwargs, ctx, **kwargs)
    client_model = agilicus.IssuerClient._from_openapi_data(
        issuer_id=issuer_id, name=name, **kwargs
    )
    if metadata_file or metadata_text:
        client_model.saml_metadata_file = _get_metadata_contents(
            metadata_file, metadata_text
        )
    return apiclient.issuers_api.create_client(client_model).to_dict()


def _get_client(ctx, apiclient, client_id, **kwargs):
    apiclient = context.get_apiclient(ctx)
    org_id = get_org_from_input_or_ctx(ctx, **kwargs)

    client = apiclient.issuers_api.get_client(client_id, org_id=org_id)

    # Note: the api raises a 404 if it's not found

    return client


def update_client(
    ctx,
    client_id,
    metadata_file=None,
    metadata_text=None,
    **kwargs,
):
    apiclient = context.get_apiclient(ctx)
    org_id = get_org_from_input_or_ctx(ctx, **kwargs)
    kwargs.pop("org_id", None)

    metadata_contents = _get_metadata_contents(metadata_file, metadata_text)
    if metadata_contents is not None:
        kwargs["saml_metadata_file"] = metadata_contents

    patch = {k: v for k, v in kwargs.items() if v is not None}
    patch_kwargs = {"org_id": org_id} if org_id is not None else {}
    return apiclient.issuers_api.patch_client_merge(
        client_id, patch, **patch_kwargs
    ).to_dict()


def delete_client(ctx, client_id, **kwargs):
    token = context.get_token(ctx)
    apiclient = context.get_apiclient(ctx, token)
    update_org_from_input_or_ctx(kwargs, ctx, **kwargs)
    return apiclient.issuers_api.delete_client(client_id, **kwargs)


def _add_to_client_list_and_replace(ctx, client_id, list_name, value, **kwargs):
    apiclient = context.get_apiclient(ctx)
    org_id = get_org_from_input_or_ctx(ctx, **kwargs)

    client = _get_client(ctx, apiclient, client_id, **kwargs)
    items = getattr(client, list_name) or []
    if value in items:
        return client.to_dict()

    before = client.to_dict()
    items.append(value)
    setattr(client, list_name, items)
    patch = diff_model(before, client.to_dict())
    if patch is NO_CHANGE:
        return client.to_dict()
    patch_kwargs = {"org_id": org_id} if org_id is not None else {}
    return apiclient.issuers_api.patch_client_merge(
        client.id, patch, **patch_kwargs
    ).to_dict()


def _remove_from_client_list_and_replace(ctx, client_id, list_name, value, **kwargs):
    apiclient = context.get_apiclient(ctx)
    org_id = get_org_from_input_or_ctx(ctx, **kwargs)

    client = _get_client(ctx, apiclient, client_id, **kwargs)
    items = getattr(client, list_name) or []
    if value not in items:
        return client.to_dict()

    before = client.to_dict()
    items.remove(value)
    setattr(client, list_name, items)
    patch = diff_model(before, client.to_dict())
    if patch is NO_CHANGE:
        return client.to_dict()
    patch_kwargs = {"org_id": org_id} if org_id is not None else {}
    return apiclient.issuers_api.patch_client_merge(
        client.id, patch, **patch_kwargs
    ).to_dict()


def add_redirect(ctx, client_id, redirect_url, **kwargs):
    return _add_to_client_list_and_replace(
        ctx, client_id, "redirects", redirect_url, **kwargs
    )


def delete_redirect(ctx, client_id, redirect_url, **kwargs):
    return _remove_from_client_list_and_replace(
        ctx, client_id, "redirects", redirect_url, **kwargs
    )


def add_restricted_organisation(ctx, client_id, restricted_org_id, **kwargs):
    return _add_to_client_list_and_replace(
        ctx, client_id, "restricted_organisations", restricted_org_id, **kwargs
    )


def delete_restricted_organisation(ctx, client_id, restricted_org_id, **kwargs):
    return _remove_from_client_list_and_replace(
        ctx, client_id, "restricted_organisations", restricted_org_id, **kwargs
    )


def format_policy_table(ctx, policies):
    columns = [
        metadata_column("id"),
        spec_column("name"),
        spec_column("issuer_id"),
        spec_column("org_id"),
        spec_column("supported_mfa_methods"),
        spec_column("default_action"),
    ]
    return format_table(ctx, policies, columns)


def format_policy_rules_table(ctx, policies):
    conditions_column = [
        column("condition_type"),
        column("operator"),
        column("field"),
        column("value"),
        column("input_is_list"),
    ]
    rules_columns = [
        metadata_column("id"),
        spec_column("action"),
        subtable(ctx, "conditions", conditions_column, subobject_name="spec"),
    ]
    columns = [
        metadata_column("id", out_name="policy id"),
        spec_column("default_action"),
        subtable(ctx, "rules", rules_columns, subobject_name="spec"),
    ]
    return format_table(ctx, policies, columns)


def format_policy_groups_table(ctx, policies):
    groups_columns = [
        metadata_column("id"),
        spec_column("name"),
        spec_column("rule_ids"),
    ]
    columns = [
        metadata_column("id", out_name="policy id"),
        spec_column("default_action"),
        subtable(ctx, "policy_groups", groups_columns, subobject_name="spec"),
    ]
    return format_table(ctx, policies, columns)


def list_auth_policies(ctx, **kwargs):
    apiclient = context.get_apiclient_from_ctx(ctx)
    update_org_from_input_or_ctx(kwargs, ctx, **kwargs)
    query_results = apiclient.issuers_api.list_policies(**kwargs)
    return query_results.authentication_policies


def add_auth_policy(ctx, issuer_id, default_action, supported_mfa_methods, **kwargs):
    apiclient = context.get_apiclient_from_ctx(ctx)
    update_org_from_input_or_ctx(kwargs, ctx, **kwargs)
    spec = agilicus.PolicySpec(
        issuer_id=issuer_id,
        default_action=default_action,
        supported_mfa_methods=[*supported_mfa_methods],
        **kwargs,
    )
    model = agilicus.Policy(spec=spec)
    return apiclient.issuers_api.create_policy(model).to_dict()


def update_auth_policy(
    ctx,
    policy_id,
    supported_mfa_methods=None,
    name=None,
    token_lifetime_scopes=None,
    token_lifetime_default=None,
    **kwargs,
):
    apiclient = context.get_apiclient_from_ctx(ctx)
    update_org_from_input_or_ctx(kwargs, ctx, **kwargs)
    org_id = kwargs.pop("org_id", None)
    policy = _get_auth_policy(apiclient, policy_id, org_id)
    before = policy.to_dict()

    if supported_mfa_methods:
        policy.spec.supported_mfa_methods = [*supported_mfa_methods]
    if name is not None:
        policy.spec.name = name

    token_policy = policy.spec.token_policy or agilicus.TokenPolicy(
        token_lifetime_policy=agilicus.TokenLifetimePolicy(
            global_default_maximum=None,
            scope_class_defaults=[],
        )
    )

    if token_lifetime_default is not None:
        # Map an empty string to "clear it out"
        if token_lifetime_default == "":
            token_lifetime_default = None

        token_policy.token_lifetime_policy.global_default_maximum = (
            agilicus.NullableISO8601Duration(token_lifetime_default)
        )
    if token_lifetime_scopes is not None:
        _update_lifetime_scopes(
            token_policy.token_lifetime_policy, token_lifetime_scopes
        )

    policy.spec.token_policy = token_policy

    patch = diff_model(before, policy.to_dict())
    if patch is NO_CHANGE:
        return policy.to_dict()
    return apiclient.issuers_api.patch_policy_merge(
        policy_id, patch, **_org_query_kwargs(org_id)
    ).to_dict()


def _update_lifetime_scopes(policy, to_update: list[tuple[str, str]]):
    to_remove = set()
    to_add_or_replace = {}
    for t in to_update:
        if t[1] == "":
            to_remove.add(t[0])
        else:
            to_add_or_replace[t[0]] = agilicus.ScopeClassLifetimePolicy(
                scope_class=t[0], maximum_lifetime=agilicus.ISO8601Duration(t[1])
            )
    new_items = []

    # Update or remove any existing
    for existing in policy.scope_class_defaults:
        if existing.scope_class in to_remove:
            continue

        modified = to_add_or_replace.pop(existing.scope_class, None)
        if not modified:
            new_items.append(existing)
        else:
            new_items.append(modified)

    # Now add any which are new
    for item in to_add_or_replace.values():
        new_items.append(item)

    policy.scope_class_defaults = new_items


def set_auth_policy(ctx, issuer_id, policy, org_id, **kwargs):
    token = context.get_token(ctx)

    apiclient = context.get_apiclient_from_ctx(ctx)
    update_org_from_input_or_ctx(kwargs, ctx, **kwargs)

    if not org_id:
        org_id = context.get_org_id(ctx, token)

    policy["org_id"] = org_id
    policy["issuer_id"] = issuer_id

    return apiclient.issuers_api.set_policy(issuer_id, policy).to_dict()


def reset_auth_policy(ctx, issuer_id, **kwargs):
    apiclient = context.get_apiclient_from_ctx(ctx)
    update_org_from_input_or_ctx(kwargs, ctx, **kwargs)
    model = agilicus.ResetPolicyRequest(org_id=kwargs["org_id"])
    return apiclient.issuers_api.reset_to_default_policy(issuer_id, model).to_dict()


def _get_auth_policy(apiclient, policy_id, org_id):
    return apiclient.issuers_api.get_policy(policy_id, org_id=org_id)


def get_auth_policy(ctx, policy_id, formatted, **kwargs):
    apiclient = context.get_apiclient_from_ctx(ctx)
    org_id = get_org_from_input_or_ctx(ctx, **kwargs)
    policy = _get_auth_policy(apiclient, policy_id, org_id)

    if not formatted:
        return policy.to_dict()

    return format_policy_table_joined(ctx, policy)


def delete_auth_policy(ctx, policy_id, **kwargs):
    apiclient = context.get_apiclient_from_ctx(ctx)
    org_id = get_org_from_input_or_ctx(ctx, **kwargs)
    return apiclient.issuers_api.delete_policy(policy_id, org_id=org_id)


def add_auth_policy_rule(ctx, policy_id, action, **kwargs):
    apiclient = context.get_apiclient_from_ctx(ctx)
    update_org_from_input_or_ctx(kwargs, ctx, **kwargs)
    spec = agilicus.PolicyRuleSpec(action=action, conditions=[], **kwargs)
    model = agilicus.PolicyRule(spec=spec)
    return apiclient.issuers_api.create_policy_rule(policy_id, model).to_dict()


def update_auth_policy_rule(ctx, policy_id, policy_rule_id, **kwargs):
    apiclient = context.get_apiclient_from_ctx(ctx)
    update_org_from_input_or_ctx(kwargs, ctx, **kwargs)
    org_id = kwargs.pop("org_id", None)
    spec_patch = {k: v for k, v in kwargs.items() if v is not None}
    patch = {"spec": spec_patch} if spec_patch else {}
    return apiclient.issuers_api.patch_policy_rule_merge(
        policy_id, policy_rule_id, patch, **_org_query_kwargs(org_id)
    ).to_dict()


def _get_auth_policy_rule(apiclient, policy_id, policy_rule_id, org_id):
    return apiclient.issuers_api.get_policy_rule(
        policy_id, policy_rule_id, org_id=org_id
    )


def get_auth_policy_rule(ctx, policy_id, policy_rule_id, **kwargs):
    apiclient = context.get_apiclient_from_ctx(ctx)
    org_id = get_org_from_input_or_ctx(ctx, **kwargs)
    return _get_auth_policy_rule(apiclient, policy_id, policy_rule_id, org_id).to_dict()


def delete_auth_policy_rule(ctx, policy_id, policy_rule_id, **kwargs):
    apiclient = context.get_apiclient_from_ctx(ctx)
    org_id = get_org_from_input_or_ctx(ctx, **kwargs)
    return apiclient.issuers_api.delete_policy_rule(
        policy_id, policy_rule_id, org_id=org_id
    )


def convert_condition_list_to_dict(conditions):
    retval = {}
    for index, cond in enumerate(conditions):
        retval[cond.condition_type] = index
    return retval


def add_auth_policy_condition(ctx, policy_id, policy_rule_id, condition_type, **kwargs):
    apiclient = context.get_apiclient_from_ctx(ctx)
    update_org_from_input_or_ctx(kwargs, ctx, **kwargs)
    org_id = kwargs.pop("org_id", None)
    policy_rule = _get_auth_policy_rule(apiclient, policy_id, policy_rule_id, org_id)
    before = policy_rule.to_dict()

    condition_dict = convert_condition_list_to_dict(policy_rule.spec.conditions)
    index = condition_dict.get(condition_type, None)
    if index is not None:
        policy_rule.spec.conditions[index] = build_updated_model(
            agilicus.PolicyCondition, policy_rule.spec.conditions[index], kwargs
        )
    else:
        new_cond = agilicus.PolicyCondition(condition_type=condition_type, **kwargs)
        policy_rule.spec.conditions.append(new_cond)

    patch = diff_model(before, policy_rule.to_dict())
    if patch is NO_CHANGE:
        return policy_rule.to_dict()
    return apiclient.issuers_api.patch_policy_rule_merge(
        policy_id, policy_rule_id, patch, **_org_query_kwargs(org_id)
    ).to_dict()


def delete_auth_policy_condition(
    ctx, policy_id, policy_rule_id, condition_type, **kwargs
):
    apiclient = context.get_apiclient_from_ctx(ctx)
    update_org_from_input_or_ctx(kwargs, ctx, **kwargs)
    org_id = kwargs.pop("org_id", None)
    policy_rule = _get_auth_policy_rule(apiclient, policy_id, policy_rule_id, org_id)
    before = policy_rule.to_dict()
    for cond in policy_rule.spec.conditions:
        if cond.condition_type == condition_type:
            policy_rule.spec.conditions.remove(cond)
            patch = diff_model(before, policy_rule.to_dict())
            if patch is NO_CHANGE:
                return policy_rule.to_dict()
            return apiclient.issuers_api.patch_policy_rule_merge(
                policy_id, policy_rule_id, patch, org_id=org_id
            ).to_dict()
    return None


def add_auth_policy_group(ctx, policy_id, **kwargs):
    apiclient = context.get_apiclient_from_ctx(ctx)
    update_org_from_input_or_ctx(kwargs, ctx, **kwargs)
    org_id = kwargs.pop("org_id", None)
    policy = _get_auth_policy(apiclient, policy_id, org_id)
    before = policy.to_dict()
    insertion_index = kwargs.pop("insertion_index", None)
    if insertion_index is None or insertion_index < 0:
        insertion_index = len(policy.spec.policy_groups)
    group_spec = agilicus.PolicyGroupSpec(**kwargs)
    policy.spec.policy_groups.insert(
        insertion_index, agilicus.PolicyGroup(spec=group_spec)
    )
    patch = diff_model(before, policy.to_dict())
    if patch is NO_CHANGE:
        return policy.to_dict()
    return apiclient.issuers_api.patch_policy_merge(
        policy_id, patch, **_org_query_kwargs(org_id)
    ).to_dict()


def delete_auth_policy_group(ctx, policy_id, policy_group_id, **kwargs):
    apiclient = context.get_apiclient_from_ctx(ctx)
    update_org_from_input_or_ctx(kwargs, ctx, **kwargs)
    org_id = kwargs.pop("org_id", None)
    policy = _get_auth_policy(apiclient, policy_id, org_id)
    before = policy.to_dict()
    for group in policy.spec.policy_groups:
        if group.metadata.id == policy_group_id:
            policy.spec.policy_groups.remove(group)
            patch = diff_model(before, policy.to_dict())
            if patch is NO_CHANGE:
                return policy.to_dict()
            return apiclient.issuers_api.patch_policy_merge(
                policy_id, patch, org_id=org_id
            ).to_dict()
    # ID not found return original object
    return policy.to_dict()


def format_attributes(ctx, attributes):
    columns = [
        column("attribute_name"),
        mapped_column("internal_attribute_path", "attribute_path"),
    ]
    return format_table(ctx, attributes, columns)


def set_attribute_mapping(
    ctx,
    client_id,
    attribute_name,
    attribute_path,
    **kwargs,
):
    token = context.get_token(ctx)
    apiclient = context.get_apiclient(ctx, token)
    update_org_from_input_or_ctx(kwargs, ctx, **kwargs)
    client = _get_client(ctx, apiclient, client_id, **kwargs)
    before = client.to_dict()
    attributes = client.attributes
    attr = find_object(attributes, "attribute_name", attribute_name)
    if not attr:
        attr = agilicus.AuthenticationAttribute(
            attribute_name=attribute_name, internal_attribute_path=attribute_path
        )
    else:
        attributes.remove(attr)
        attr.internal_attribute_path = attribute_path

    attributes.append(attr)

    patch = diff_model(before, client.to_dict())
    if patch is NO_CHANGE:
        return client.attributes
    return apiclient.issuers_api.patch_client_merge(
        client.id, patch, **_org_query_kwargs(kwargs.get("org_id"))
    ).attributes


def delete_attribute_mapping(
    ctx,
    client_id,
    attribute_name,
    **kwargs,
):
    token = context.get_token(ctx)
    apiclient = context.get_apiclient(ctx, token)
    update_org_from_input_or_ctx(kwargs, ctx, **kwargs)
    client = _get_client(ctx, apiclient, client_id, **kwargs)
    before = client.to_dict()
    attributes = client.attributes
    attr = find_object(attributes, "attribute_name", attribute_name)
    if not attr:
        return client.attributes

    attributes.remove(attr)
    patch = diff_model(before, client.to_dict())
    if patch is NO_CHANGE:
        return client.attributes
    return apiclient.issuers_api.patch_client_merge(
        client.id, patch, **_org_query_kwargs(kwargs.get("org_id"))
    ).attributes


def format_issuer_upstreams(ctx, info):
    columns = [
        column("name"),
        column("issuer"),
        column("upstream_tenant_id"),
        column("upstream_type"),
        column("icon"),
        column("auto_create_status"),
    ]
    return format_table(ctx, info, columns)


def update_local_upstream(
    ctx, issuer_id, name, admin_status=None, org_id=None, **kwargs
):
    token = context.get_token(ctx)
    org_id = get_org_from_input_or_ctx(ctx, org_id=org_id)
    apiclient = context.get_apiclient(ctx, token)
    issuer = _get_issuer(ctx, issuer_id, apiclient, org_id=org_id, **kwargs)

    if not issuer:
        print(f"Cannot find issuer {issuer_id}")
        return

    before = issuer.to_dict()
    for upstream in issuer.local_auth_upstreams:
        if upstream.name == name and admin_status is not None:
            upstream.admin_status = admin_status
            patch_kwargs = {"org_id": org_id} if org_id is not None else {}
            patch_kwargs.update(kwargs)
            return _patch_issuer_diff(
                apiclient, issuer_id, before, issuer, **patch_kwargs
            )


def list_issuer_upstreams(ctx, issuer_id, **kwargs):
    apiclient = context.get_apiclient_from_ctx(ctx)
    update_org_from_input_or_ctx(kwargs, ctx, **kwargs)
    return apiclient.issuers_api.get_upstreams(issuer_id, **kwargs).upstreams


def format_all_issuer_upstreams(ctx, info):
    columns = [
        column("name"),
        column("upstream_issuer"),
        column("upstream_type"),
        column("org_id"),
        column("admin_status"),
        column("operational_status"),
    ]
    return format_table(ctx, info, columns)


def list_all_issuer_upstreams(ctx, **kwargs):
    apiclient = context.get_apiclient_from_ctx(ctx)
    update_org_from_input_or_ctx(kwargs, ctx, **kwargs)
    pop_item_if_none(kwargs)
    return apiclient.issuers_api.list_issuer_upstreams(**kwargs).issuer_upstreams


def format_local_auth_upstreams(ctx, info):
    columns = [
        column("name"),
        column("upstream_id"),
        column("issuer"),
        column("upstream_type"),
        column("icon"),
        column("auto_create_status"),
    ]
    return format_table(ctx, info, columns, getter=operator.itemgetter)


def update_local_auth_upstream(
    ctx,
    issuer_id,
    name,
    upstream_id=None,
    issuer=None,
    icon=None,
    auto_create_status=None,
    upstream_domain_name=None,
    **kwargs,
):
    token = context.get_token(ctx)
    apiclient = context.get_apiclient(ctx, token)
    org_id = get_org_from_input_or_ctx(ctx, **kwargs)
    kwargs.pop("org_id", None)
    issuer_obj = _get_issuer(ctx, issuer_id, apiclient, org_id=org_id, **kwargs)

    if not issuer_obj:
        print(f"Cannot find issuer {issuer_id}")
        return

    before = issuer_obj.to_dict()
    for upstream in issuer_obj.local_auth_upstreams:
        if upstream.name == name:
            if upstream_id is not None:
                upstream.upstream_id = upstream_id
            if icon is not None:
                upstream.icon = icon
            if issuer is not None:
                upstream.issuer = issuer
            if auto_create_status is not None:
                auto_create_status = agilicus.AutoCreateStatus(auto_create_status)
                upstream.auto_create_status = auto_create_status
            if upstream_domain_name is not None:
                upstream.upstream_domain_name = upstream_domain_name
            patch_kwargs = {"org_id": org_id} if org_id is not None else {}
            patch_kwargs.update(kwargs)
            return _patch_issuer_diff(
                apiclient, issuer_id, before, issuer_obj, **patch_kwargs
            )
    print(f"{name} is not a local authentication upstream")
    return


def add_local_auth_upstream(
    ctx,
    issuer_id,
    name,
    upstream_id=None,
    issuer=None,
    icon=None,
    auto_create_status=None,
    upstream_domain_name=None,
    **kwargs,
):
    token = context.get_token(ctx)
    apiclient = context.get_apiclient(ctx, token)
    org_id = get_org_from_input_or_ctx(ctx, **kwargs)
    issuer_obj = _get_issuer(ctx, issuer_id, apiclient, **kwargs)

    if not issuer_obj:
        print(f"Cannot find issuer {issuer_id}")
        return

    before = issuer_obj.to_dict()
    auto_create_status = agilicus.AutoCreateStatus(auto_create_status)

    upstream = agilicus.LocalAuthUpstreamIdentityProvider(
        name=name,
        issuer=issuer,
        upstream_type="local_auth",
        icon=icon,
        auto_create_status=auto_create_status,
        upstream_id=upstream_id,
        upstream_domain_name=upstream_domain_name,
    )

    issuer_obj.local_auth_upstreams.append(upstream)

    kwargs.pop("org_id", None)
    patch_kwargs = {"org_id": org_id} if org_id is not None else {}
    patch_kwargs.update(kwargs)
    return _patch_issuer_diff(apiclient, issuer_id, before, issuer_obj, **patch_kwargs)


def delete_local_auth_upstream(ctx, issuer_id, name, **kwargs):
    token = context.get_token(ctx)
    apiclient = context.get_apiclient(ctx, token)
    org_id = get_org_from_input_or_ctx(ctx, **kwargs)
    kwargs.pop("org_id", None)
    issuer = _get_issuer(ctx, issuer_id, apiclient, org_id=org_id, **kwargs)

    if not issuer:
        print(f"Cannot find issuer {issuer_id}")
        return

    before = issuer.to_dict()
    for upstream in issuer.local_auth_upstreams:
        if upstream.name == name:
            issuer.local_auth_upstreams.remove(upstream)
            patch_kwargs = {"org_id": org_id} if org_id is not None else {}
            patch_kwargs.update(kwargs)
            _patch_issuer_diff(apiclient, issuer_id, before, issuer, **patch_kwargs)
            return

    print(f"{name} is not a local authentication upstream")
    return


def format_upstream_group_mappings_table(ctx, upstream_group_mappings):
    mapping_column = [
        column("upstream_group_name"),
        column("agilicus_group_name"),
        column("priority"),
        mapped_column("upstream_name_is_a_guid", "guid"),
        column("group_org_id"),
    ]
    excluded_column = [
        column("upstream_group_name"),
        mapped_column("upstream_name_is_a_guid", "guid"),
    ]
    columns = [
        metadata_column("id"),
        spec_column("upstream_issuer"),
        spec_column("org_id"),
        subtable(ctx, "group_mappings", mapping_column, subobject_name="spec"),
        subtable(ctx, "excluded_groups", excluded_column, subobject_name="spec"),
    ]
    return format_table(ctx, upstream_group_mappings, columns)


def list_upstream_group_mappings(ctx, issuer_id, **kwargs):
    apiclient = context.get_apiclient_from_ctx(ctx)
    update_org_from_input_or_ctx(kwargs, ctx, **kwargs)
    query_results = apiclient.issuers_api.list_upstream_group_mappings(
        issuer_id=issuer_id, **kwargs
    )
    return query_results.upstream_group_mapping


def add_upstream_group_mapping(ctx, issuer_id, upstream_issuer, **kwargs):
    apiclient = context.get_apiclient_from_ctx(ctx)
    update_org_from_input_or_ctx(kwargs, ctx, **kwargs)
    spec = agilicus.UpstreamGroupMappingSpec(
        upstream_issuer=upstream_issuer,
        **kwargs,
    )
    model = agilicus.UpstreamGroupMapping(spec=spec)
    return apiclient.issuers_api.create_upstream_group_mapping(issuer_id, model)


def _get_upstream_group_mapping(apiclient, issuer_id, upstream_group_mapping_id, org_id):
    return apiclient.issuers_api.get_upstream_group_mapping(
        issuer_id, upstream_group_mapping_id, org_id=org_id
    )


def get_upstream_group_mapping(ctx, issuer_id, upstream_group_mapping_id, **kwargs):
    apiclient = context.get_apiclient_from_ctx(ctx)
    org_id = get_org_from_input_or_ctx(ctx, **kwargs)
    return _get_upstream_group_mapping(
        apiclient, issuer_id, upstream_group_mapping_id, org_id
    )


def update_upstream_group_mapping(ctx, issuer_id, upstream_group_mapping_id, **kwargs):
    apiclient = context.get_apiclient_from_ctx(ctx)
    update_org_from_input_or_ctx(kwargs, ctx, **kwargs)
    org_id = kwargs.pop("org_id", None)
    spec_patch = {k: v for k, v in kwargs.items() if v is not None}
    patch = {"spec": spec_patch} if spec_patch else {}
    return apiclient.issuers_api.patch_upstream_group_mapping_merge(
        issuer_id, upstream_group_mapping_id, patch, **_org_query_kwargs(org_id)
    )


def delete_upstream_group_mapping(ctx, issuer_id, upstream_group_mapping_id, **kwargs):
    apiclient = context.get_apiclient_from_ctx(ctx)
    org_id = get_org_from_input_or_ctx(ctx, **kwargs)
    return apiclient.issuers_api.delete_upstream_group_mapping(
        issuer_id, upstream_group_mapping_id, org_id=org_id
    )


def add_upstream_group_mapping_entry(
    ctx,
    issuer_id,
    upstream_group_mapping_id,
    upstream_group_name,
    agilicus_group_name,
    priority,
    **kwargs,
):
    apiclient = context.get_apiclient(ctx)
    update_org_from_input_or_ctx(kwargs, ctx, **kwargs)
    org_id = kwargs.pop("org_id", None)
    upstream_mapping = _get_upstream_group_mapping(
        apiclient, issuer_id, upstream_group_mapping_id, org_id
    )
    before = upstream_mapping.to_dict()

    model = agilicus.UpstreamGroupMappingEntry(
        upstream_group_name=upstream_group_name,
        agilicus_group_name=agilicus_group_name,
        priority=priority,
        **kwargs,
    )

    upstream_mapping.spec.group_mappings.append(model)
    patch = diff_model(before, upstream_mapping.to_dict())
    if patch is NO_CHANGE:
        return upstream_mapping
    return apiclient.issuers_api.patch_upstream_group_mapping_merge(
        issuer_id, upstream_group_mapping_id, patch, **_org_query_kwargs(org_id)
    )


def delete_upstream_group_mapping_entry(
    ctx, issuer_id, upstream_group_mapping_id, upstream_group_name, **kwargs
):
    apiclient = context.get_apiclient(ctx)
    update_org_from_input_or_ctx(kwargs, ctx, **kwargs)
    org_id = kwargs.pop("org_id", None)
    upstream_mapping = _get_upstream_group_mapping(
        apiclient, issuer_id, upstream_group_mapping_id, org_id
    )

    value_to_remove = None
    for map_entry in upstream_mapping.spec.group_mappings:
        if map_entry.upstream_group_name == upstream_group_name:
            value_to_remove = map_entry
            break

    if not value_to_remove:
        return upstream_mapping

    before = upstream_mapping.to_dict()
    upstream_mapping.spec.group_mappings.remove(value_to_remove)
    patch = diff_model(before, upstream_mapping.to_dict())
    if patch is NO_CHANGE:
        return upstream_mapping
    return apiclient.issuers_api.patch_upstream_group_mapping_merge(
        issuer_id, upstream_group_mapping_id, patch, **_org_query_kwargs(org_id)
    )


def add_upstream_excluded_group(
    ctx, issuer_id, upstream_group_mapping_id, upstream_group_name, **kwargs
):
    apiclient = context.get_apiclient(ctx)
    update_org_from_input_or_ctx(kwargs, ctx, **kwargs)
    org_id = kwargs.pop("org_id", None)
    upstream_mapping = _get_upstream_group_mapping(
        apiclient, issuer_id, upstream_group_mapping_id, org_id
    )
    before = upstream_mapping.to_dict()

    model = agilicus.UpstreamGroupExcludedEntry(
        upstream_group_name=upstream_group_name, **kwargs
    )

    upstream_mapping.spec.excluded_groups.append(model)
    patch = diff_model(before, upstream_mapping.to_dict())
    if patch is NO_CHANGE:
        return upstream_mapping
    return apiclient.issuers_api.patch_upstream_group_mapping_merge(
        issuer_id, upstream_group_mapping_id, patch, **_org_query_kwargs(org_id)
    )


def delete_upstream_excluded_group(
    ctx, issuer_id, upstream_group_mapping_id, upstream_group_name, **kwargs
):
    apiclient = context.get_apiclient(ctx)
    update_org_from_input_or_ctx(kwargs, ctx, **kwargs)
    org_id = kwargs.pop("org_id", None)
    upstream_mapping = _get_upstream_group_mapping(
        apiclient, issuer_id, upstream_group_mapping_id, org_id
    )

    value_to_remove = None
    for group in upstream_mapping.spec.excluded_groups:
        if group.upstream_group_name == upstream_group_name:
            value_to_remove = group
            break

    if not value_to_remove:
        return upstream_mapping

    before = upstream_mapping.to_dict()
    upstream_mapping.spec.excluded_groups.remove(value_to_remove)
    patch = diff_model(before, upstream_mapping.to_dict())
    if patch is NO_CHANGE:
        return upstream_mapping
    return apiclient.issuers_api.patch_upstream_group_mapping_merge(
        issuer_id, upstream_group_mapping_id, patch, **_org_query_kwargs(org_id)
    )


def format_application_upstreams(ctx, info):
    validation_columns = [
        column("successful_response_code"),
        column("expected_cookies", optional=True),
    ]

    form_columns = [
        column("username_field", optional=True),
        column("password_field", optional=True),
    ]

    columns = [
        column("name"),
        column("issuer"),
        column("upstream_type"),
        column("icon", optional=True),
        column("auto_create_status", optional=True),
        subtable(ctx, "form_info", form_columns, table_getter=operator.itemgetter),
        subtable(
            ctx, "validation", validation_columns, table_getter=operator.itemgetter
        ),
    ]
    return format_table(ctx, info, columns, getter=operator.itemgetter)


def update_application_upstream(
    ctx,
    issuer_id,
    name,
    clear_cookies=None,
    **kwargs,
):
    token = context.get_token(ctx)
    apiclient = context.get_apiclient(ctx, token)
    org_id = get_org_from_input_or_ctx(ctx, **kwargs)
    kwargs.pop("org_id", None)
    issuer_obj = _get_issuer(ctx, issuer_id, apiclient, org_id=org_id, **kwargs)

    if not issuer_obj:
        print(f"Cannot find issuer {issuer_id}")
        return

    before = issuer_obj.to_dict()
    for upstream in issuer_obj.application_upstreams:
        if upstream.name == name:
            upstream = update_attrs_if_not_none(upstream, kwargs)
            upstream.validation = update_attrs_if_not_none(upstream.validation, kwargs)
            upstream.form_info = update_attrs_if_not_none(upstream.form_info, kwargs)

            if clear_cookies is not None:
                upstream.validation.expected_cookies = []

            patch_kwargs = {"org_id": org_id} if org_id is not None else {}
            return _patch_issuer_diff(
                apiclient, issuer_id, before, issuer_obj, **patch_kwargs
            )
    print(f"{name} is not an application upstream")
    return


def add_application_upstream(
    ctx,
    issuer_id,
    name,
    successful_response_code,
    username_field=None,
    password_field=None,
    **kwargs,
):
    token = context.get_token(ctx)
    apiclient = context.get_apiclient(ctx, token)
    org_id = get_org_from_input_or_ctx(ctx, **kwargs)
    issuer_obj = _get_issuer(ctx, issuer_id, apiclient, **kwargs)

    if not issuer_obj:
        print(f"Cannot find issuer {issuer_id}")
        return

    before = issuer_obj.to_dict()
    kwargs.pop("org_id", None)
    validation = agilicus.ApplicationUpstreamValidation(
        successful_response_code,
        expected_cookies=list(kwargs.pop("expected_cookies", [])),
    )

    upstream_args = {}
    for k, v in kwargs.items():
        if v is not None:
            upstream_args[k] = v

    upstream = agilicus.ApplicationUpstreamIdentityProvider(
        validation,
        name=name,
        upstream_type="application",
        **upstream_args,
    )

    if username_field or password_field:
        upstream.form_info = agilicus.ApplicationUpstreamFormInfo(
            username_field=username_field, password_field=password_field
        )

    issuer_obj.application_upstreams.append(upstream)

    patch_kwargs = {"org_id": org_id} if org_id is not None else {}
    return _patch_issuer_diff(apiclient, issuer_id, before, issuer_obj, **patch_kwargs)


def delete_application_upstream(ctx, issuer_id, name, **kwargs):
    token = context.get_token(ctx)
    apiclient = context.get_apiclient(ctx, token)
    org_id = get_org_from_input_or_ctx(ctx, **kwargs)
    kwargs.pop("org_id", None)
    issuer = _get_issuer(ctx, issuer_id, apiclient, org_id=org_id, **kwargs)

    if not issuer:
        print(f"Cannot find issuer {issuer_id}")
        return

    before = issuer.to_dict()
    for upstream in issuer.application_upstreams:
        if upstream.name == name:
            issuer.application_upstreams.remove(upstream)
            patch_kwargs = {"org_id": org_id} if org_id is not None else {}
            patch_kwargs.update(kwargs)
            _patch_issuer_diff(apiclient, issuer_id, before, issuer, **patch_kwargs)
            return

    print(f"{name} is not an application upstream")
    return


def format_upstream_aliases_table(ctx, upstream_aliases):
    mapping_column = [
        column("upstream_provider_name"),
        column("aliased_upstream_provider_names"),
    ]
    columns = [
        metadata_column("id"),
        spec_column("client_id"),
        spec_column("org_id"),
        subtable(ctx, "aliases", mapping_column, subobject_name="spec"),
    ]
    return format_table(ctx, upstream_aliases, columns)


def list_upstream_aliases(ctx, issuer_id, **kwargs):
    apiclient = context.get_apiclient_from_ctx(ctx)
    update_org_from_input_or_ctx(kwargs, ctx, **kwargs)
    query_results = apiclient.issuers_api.list_upstream_aliases(
        issuer_id=issuer_id, **kwargs
    )
    return query_results.upstream_aliases


def add_upstream_alias(ctx, issuer_id, client_id, **kwargs):
    apiclient = context.get_apiclient_from_ctx(ctx)
    update_org_from_input_or_ctx(kwargs, ctx, **kwargs)
    spec = agilicus.UpstreamAliasSpec(
        client_id=client_id,
        aliases=[],
        **kwargs,
    )
    model = agilicus.UpstreamAlias(spec=spec)
    return apiclient.issuers_api.create_upstream_alias(issuer_id, model)


def _get_upstream_alias(apiclient, issuer_id, upstream_alias_id, org_id):
    return apiclient.issuers_api.get_upstream_alias(
        issuer_id, upstream_alias_id, org_id=org_id
    )


def get_upstream_alias(ctx, issuer_id, upstream_alias_id, **kwargs):
    apiclient = context.get_apiclient_from_ctx(ctx)
    org_id = get_org_from_input_or_ctx(ctx, **kwargs)
    return _get_upstream_alias(apiclient, issuer_id, upstream_alias_id, org_id)


def update_upstream_alias(ctx, issuer_id, upstream_alias_id, **kwargs):
    apiclient = context.get_apiclient_from_ctx(ctx)
    update_org_from_input_or_ctx(kwargs, ctx, **kwargs)
    org_id = kwargs.pop("org_id", None)
    spec_patch = {k: v for k, v in kwargs.items() if v is not None}
    patch = {"spec": spec_patch} if spec_patch else {}
    return apiclient.issuers_api.patch_upstream_alias_merge(
        issuer_id, upstream_alias_id, patch, **_org_query_kwargs(org_id)
    )


def delete_upstream_alias(ctx, issuer_id, upstream_alias_id, **kwargs):
    apiclient = context.get_apiclient_from_ctx(ctx)
    org_id = get_org_from_input_or_ctx(ctx, **kwargs)
    return apiclient.issuers_api.delete_upstream_alias(
        issuer_id, upstream_alias_id, org_id=org_id
    )


def add_upstream_alias_mapping(
    ctx,
    issuer_id,
    upstream_alias_id,
    upstream_provider_name,
    **kwargs,
):
    apiclient = context.get_apiclient(ctx)
    update_org_from_input_or_ctx(kwargs, ctx, **kwargs)
    org_id = kwargs.pop("org_id", None)
    upstream_mapping = _get_upstream_alias(
        apiclient, issuer_id, upstream_alias_id, org_id
    )
    before = upstream_mapping.to_dict()

    model = agilicus.UpstreamAliasMapping(
        upstream_provider_name=upstream_provider_name,
        aliased_upstream_provider_names=list(
            kwargs.pop("aliased_upstream_provider_names", [])
        ),
        **kwargs,
    )

    add_new = True
    for idx, obj in enumerate(upstream_mapping.spec.aliases, start=0):
        if obj.upstream_provider_name == upstream_provider_name:
            upstream_mapping.spec.aliases[idx] = model
            add_new = False

    if add_new:
        upstream_mapping.spec.aliases.append(model)

    patch = diff_model(before, upstream_mapping.to_dict())
    if patch is NO_CHANGE:
        return upstream_mapping
    return apiclient.issuers_api.patch_upstream_alias_merge(
        issuer_id, upstream_alias_id, patch, **_org_query_kwargs(org_id)
    )


def delete_upstream_alias_mapping(
    ctx, issuer_id, upstream_alias_id, upstream_provider_name, **kwargs
):
    apiclient = context.get_apiclient(ctx)
    update_org_from_input_or_ctx(kwargs, ctx, **kwargs)
    org_id = kwargs.pop("org_id", None)
    upstream_mapping = _get_upstream_alias(
        apiclient, issuer_id, upstream_alias_id, org_id
    )

    value_to_remove = None
    for map_entry in upstream_mapping.spec.aliases:
        if map_entry.upstream_provider_name == upstream_provider_name:
            value_to_remove = map_entry
            break

    if not value_to_remove:
        return upstream_mapping

    before = upstream_mapping.to_dict()
    upstream_mapping.spec.aliases.remove(value_to_remove)
    patch = diff_model(before, upstream_mapping.to_dict())
    if patch is NO_CHANGE:
        return upstream_mapping
    return apiclient.issuers_api.patch_upstream_alias_merge(
        issuer_id, upstream_alias_id, patch, **_org_query_kwargs(org_id)
    )


class RuleDisplay:
    def __init__(self, rule: agilicus.PolicyRule):
        self.action = rule.spec.action
        self.name = rule.spec.name
        self.conditions = rule.spec.conditions

    def to_dict(self):
        return {
            "action": self.action,
            "name": self.name,
            "conditions": [cond.to_dict() for cond in self.conditions],
        }


class GroupDisplay:
    def __init__(self, group, rules: List[RuleDisplay]):
        self.name = group.spec.name
        self.rules = rules

    def to_dict(self):
        return {"name": self.name, "rules": [rule.to_dict() for rule in self.rules]}


def groups_from_api(policy: agilicus.PolicySpec):
    rules_by_id = {rule.metadata.id: RuleDisplay(rule) for rule in policy.spec.rules}
    groups = []
    for group in policy.spec.policy_groups:
        rules = [
            rules_by_id[rule_id]
            for rule_id in group.spec.rule_ids
            if rule_id in rules_by_id
        ]
        groups.append(GroupDisplay(group, rules))

    return groups


def format_policy_table_joined(ctx, policy: agilicus.PolicySpec):
    cond_columns = [
        column("condition_type"),
        column("field"),
        column("operator"),
        column("value"),
    ]
    rule_columns = [
        column("action"),
        column("name"),
        subtable(ctx, "conditions", cond_columns),
    ]

    columns = [column("name"), subtable(ctx, "rules", rule_columns)]

    data = groups_from_api(policy)
    return format_table(ctx, data, columns)


def add_fake_upstream(ctx, issuer_id, **kwargs):
    return add_oidc_upstreams(
        ctx,
        issuer_id,
        "fake-oidc",
        "fake-oidc",
        "https://fake-oidc-server.local.agilicus.dev",
        "lms",
        "fos-secret",
        None,
        None,
        None,
        None,
        False,
        True,
        None,
        "oidc",
        **kwargs,
    )
