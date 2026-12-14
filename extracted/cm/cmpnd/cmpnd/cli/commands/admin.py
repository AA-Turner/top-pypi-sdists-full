"""Platform-operator commands, listed for a key from ``cmpnd login --admin``.

`cmpnd admin org create|invite|set-owner|list|show|set-limit|set-github-login|elect-owner`
is the closed-beta org bootstrap and steward surface:
stand up a shared org with its GitHub auto-join key, prepare one for a customer
with a pre-approved owner invite (``create --owner-email`` or ``invite``), anoint an owner,
adjust its member cap or GitHub link, and grant ownership from the election
queue. `cmpnd admin user …` is the operator's user-lifecycle surface (list,
inspect, create, approve/reject the pending-signup queue, promote/demote admin,
disable/enable, reset a password, and manage a user's API-key scopes). `cmpnd
admin org plan …` and `cmpnd admin org overrides …` move an org between plans
and override one of its limits, `cmpnd admin org comp` gives an org a plan until a
date and `--end` ends it, `cmpnd admin org plan-payer update` names the user
whose subscription sets an org's plan, `cmpnd admin user billing …` shows a user's
subscription and, outside production, simulates one, `cmpnd admin user personal-org create`
gives a user who pays for no org one they pay for, `cmpnd admin org flags …` pins a feature flag
for one org, `cmpnd admin plans …` edits a plan's draft, publishes it as a new
version, moves orgs between versions and pins a plan's feature flags, and `cmpnd admin signup …` sets who may sign up
and the plan a new account's org lands on. `cmpnd admin feature-flags …` reads and
toggles the server's runtime flags. `cmpnd admin feedback …` lists the feedback sent to the Cmpnd
team and acknowledges it. `cmpnd admin trace-storage show` reads whether the install is ready
for the trace storage swap release. These hit
/api/v1/admin/* and require an API key carrying the admin:* scopes — the server
is the real authority. The CLI lists the group only while the stored key in use
came from ``cmpnd login --admin``; that keeps it out of customers' --help and
grants nothing.
"""

from __future__ import annotations

import sys
from argparse import ArgumentParser, ArgumentTypeError, _SubParsersAction
from typing import Any
from urllib.parse import quote

from .. import api_client, credentials, deprecation, pagination


def register(subparsers: _SubParsersAction[ArgumentParser]) -> None:
    parser = subparsers.add_parser("admin", help="Platform-operator commands (after `cmpnd login --admin`)")
    sub = parser.add_subparsers(dest="action")

    _register_org(sub)
    _register_user(sub)
    _register_plans(sub)
    _register_signup(sub)
    _register_feature_flags(sub)
    _register_feedback(sub)
    _register_trace_storage(sub)


# The signup modes, as serve names them. argparse refuses a typo before the request,
# and the server still validates it. Plan names are serve's alone: the CLI sends the
# name as typed, and serve's refusal lists the plans it has, so a new plan needs no
# CLI release.
SIGNUP_MODES = ("closed", "invite", "open")
PLAN_HELP = "The plan, as `cmpnd admin plans list` names it"


def _limit_value(raw: str) -> int | None:
    """A limit is a whole number, or ``none`` for no limit, which sends null."""
    if raw.lower() == "none":
        return None
    try:
        return int(raw)
    except ValueError:
        raise ArgumentTypeError(f"{raw!r} is not a whole number or 'none'") from None


def _register_org(sub: _SubParsersAction[ArgumentParser]) -> None:
    org = sub.add_parser("org", help="Organization bootstrap")
    osub = org.add_subparsers(dest="org_action")

    create = osub.add_parser("create", help="Create an organization")
    create.add_argument("name", help="Organization name")
    create.add_argument(
        "--github-login",
        dest="github_login",
        default="",
        help="GitHub org login for OAuth auto-join (optional)",
    )
    create.add_argument(
        "--owner-email",
        dest="owner_email",
        default="",
        help="Prepare the org for this customer: mail them a pre-approved owner invite (optional)",
    )
    create.set_defaults(func=handle_org_create)

    invite_owner = osub.add_parser(
        "invite", help="Mail someone a pre-approved invite that makes them an owner of the org when they accept"
    )
    invite_owner.add_argument("org_id", help="Organization id")
    invite_owner.add_argument("email", help="The customer's email")
    invite_owner.set_defaults(func=handle_org_invite_owner)

    revoke_invite = osub.add_parser(
        "revoke-invite", help="Withdraw the open owner invites sent to an email, so the link stops working"
    )
    revoke_invite.add_argument("org_id", help="Organization id")
    revoke_invite.add_argument("email", help="The email the invite was sent to")
    revoke_invite.set_defaults(func=handle_org_revoke_invite)

    set_owner = osub.add_parser("set-owner", help="Make an existing user the org's owner")
    set_owner.add_argument("org_id", help="Organization id")
    set_owner.add_argument("email", help="Owner email (must already be a provisioned user)")
    set_owner.set_defaults(func=handle_org_set_owner)

    ls = osub.add_parser("list", help="List organizations")
    ls.add_argument("--plan", help="Only the organizations on this plan")
    ls.set_defaults(func=handle_org_list)

    def _org_id_arg(p: ArgumentParser) -> None:
        p.add_argument("org_id", help="Organization id")

    show = osub.add_parser("show", help="Show one organization")
    _org_id_arg(show)
    show.set_defaults(func=handle_org_show)

    deprecation.alias(osub, "get", "show", func=handle_org_show, configure=_org_id_arg)

    enter = osub.add_parser("enter", help="Enter an organization for one hour of support access")
    _org_id_arg(enter)
    enter.add_argument("--reason", required=True, help="Reason to record in the audit log")
    enter.set_defaults(func=handle_org_enter, _skip_resolve_config=True)

    leave = osub.add_parser("leave", help="End support access and return to your previous organization")
    leave.add_argument("--local", action="store_true", help="Clear the local selection without contacting serve")
    leave.set_defaults(func=handle_org_leave, _skip_resolve_config=True)

    set_limit = osub.add_parser("set-limit", help="Set an org's member cap")
    set_limit.add_argument("org_id", help="Organization id")
    set_limit.add_argument("max", type=int, help="Maximum members")
    set_limit.set_defaults(func=handle_org_set_limit)

    set_github_login = osub.add_parser("set-github-login", help="Set (or clear) an org's GitHub login")
    set_github_login.add_argument("org_id", help="Organization id")
    set_github_login.add_argument("login", help='GitHub org login (pass "" to unlink)')
    set_github_login.set_defaults(func=handle_org_set_github_login)

    elect_owner = osub.add_parser("elect-owner", help="Grant ownership from the election queue")
    elect_owner.add_argument("github_login", help="The org's GitHub login")
    elect_owner.add_argument("user_id", help="User id to make owner")
    elect_owner.set_defaults(func=handle_org_elect_owner)

    usage = osub.add_parser(
        "usage", help="Show the org's limits in use and its activity over 24 hours, 7 days and 30 days"
    )
    _org_id_arg(usage)
    usage.set_defaults(func=handle_org_usage)

    plan = osub.add_parser("plan", help="An org's plan and its limits")
    plsub = plan.add_subparsers(dest="org_plan_action")
    plan_show = plsub.add_parser("show", help="Show the org's plan and every limit as it resolves for the org")
    _org_id_arg(plan_show)
    plan_show.set_defaults(func=handle_org_plan_show)
    plan_update = plsub.add_parser("update", help="Move the org to a plan")
    _org_id_arg(plan_update)
    plan_update.add_argument("plan", help=PLAN_HELP)
    plan_update.set_defaults(func=handle_org_plan_update)

    comp = osub.add_parser(
        "comp",
        help="Comp the org a plan until a date or for some days; the user it displaces pays for the org again "
        "when it ends, on Free until they upgrade. --end ends it now",
    )
    _org_id_arg(comp)
    comp.add_argument("--plan", help=PLAN_HELP)
    comp_end = comp.add_mutually_exclusive_group()
    comp_end.add_argument("--until", help="The day the comp ends, YYYY-MM-DD (at 00:00 UTC), or an RFC 3339 time")
    comp_end.add_argument("--days", type=int, help="How many days the comp lasts, from now; one or more")
    comp.add_argument("--reason", help="Why the org gets the comp, recorded with it")
    comp.add_argument("--end", action="store_true", help="End the org's comp now")
    comp.set_defaults(func=handle_org_comp)

    plan_payer = osub.add_parser("plan-payer", help="The user whose subscription sets an org's plan")
    ppsub = plan_payer.add_subparsers(dest="org_plan_payer_action")
    plan_payer_update = ppsub.add_parser(
        "update",
        help="Name the user whose subscription sets the org's plan. Clears the org's attestation and sets its plan "
        "from the user's subscription at once",
    )
    _org_id_arg(plan_payer_update)
    plan_payer_update.add_argument("user_id", help="The paying user's id")
    plan_payer_update.set_defaults(func=handle_org_plan_payer_update)

    overrides = osub.add_parser("overrides", help="An org's overrides of its plan's limits")
    ovsub = overrides.add_subparsers(dest="org_overrides_action")
    override_update = ovsub.add_parser(
        "update", help="Override one of the org's limits; 'none' lifts the plan's limit for the org"
    )
    _org_id_arg(override_update)
    override_update.add_argument("name", help="Limit name, such as optimizations.concurrent")
    override_update.add_argument("value", type=_limit_value, help="A whole number, or 'none' for no limit")
    override_update.set_defaults(func=handle_org_overrides_update)
    override_delete = ovsub.add_parser(
        "delete", help="Delete the org's override so it follows its plan for the limit again"
    )
    _org_id_arg(override_delete)
    override_delete.add_argument("name", help="Limit name")
    override_delete.set_defaults(func=handle_org_overrides_delete)

    flags = osub.add_parser("flags", help="An org's own feature flags")
    fsub = flags.add_subparsers(dest="org_flags_action")
    flags_list = fsub.add_parser(
        "list", help="List every flag with the org's, its plan's and the global value, and what serve resolves"
    )
    _org_id_arg(flags_list)
    flags_list.set_defaults(func=handle_org_flags_list)
    flag_update = fsub.add_parser("update", help="Pin a feature flag on (or, with --disabled, off) for the org")
    _org_id_arg(flag_update)
    flag_update.add_argument("name", help="Flag name; the flag must already exist")
    flag_update.add_argument("--disabled", action="store_true", help="Pin the flag off (default is on)")
    flag_update.set_defaults(func=handle_org_flags_update)
    flag_delete = fsub.add_parser(
        "delete", help="Delete the org's row for a flag so it follows its plan and the global value"
    )
    _org_id_arg(flag_delete)
    flag_delete.add_argument("name", help="Flag name")
    flag_delete.set_defaults(func=handle_org_flags_delete)


def _register_user(sub: _SubParsersAction[ArgumentParser]) -> None:
    user = sub.add_parser("user", help="User lifecycle management")
    usub = user.add_subparsers(dest="user_action")

    ls = usub.add_parser("list", help="List users")
    ls.set_defaults(func=handle_user_list)

    def _user_id_arg(p: ArgumentParser) -> None:
        p.add_argument("id", help="User id")

    show = usub.add_parser("show", help="Show one user")
    _user_id_arg(show)
    show.set_defaults(func=handle_user_show)

    activity = usub.add_parser("activity", help="Show a user's milestones, memberships and recorded changes")
    _user_id_arg(activity)
    activity.set_defaults(func=handle_user_activity)

    billing = usub.add_parser("billing", help="A user's subscription, refunds and simulations")
    bsub = billing.add_subparsers(dest="user_billing_action")
    billing_show = bsub.add_parser(
        "show", help="Show the user's subscription for each org they pay for, with Stripe's ids"
    )
    _user_id_arg(billing_show)
    billing_show.set_defaults(func=handle_user_billing_show)
    billing_refund = bsub.add_parser("refund", help="Refund the remaining payment on a paid Pro invoice")
    _user_id_arg(billing_refund)
    billing_refund.add_argument("invoice_id", metavar="INVOICE_ID", help="Stripe invoice id beginning with in_")
    billing_refund.add_argument("--reason", required=True, help="Reason to record in the operator audit")
    billing_refund.add_argument("--yes", action="store_true", help="Confirm the quoted refund amount without a prompt")
    billing_refund.set_defaults(func=handle_user_billing_refund)
    billing_simulate = bsub.add_parser(
        "simulate",
        help="Put the user's orgs into a subscription state without Stripe. Serve offers this only outside production",
    )
    _user_id_arg(billing_simulate)
    billing_simulate.add_argument(
        "status", help="A Stripe subscription status, such as active, past_due, canceled or unpaid"
    )
    billing_simulate.add_argument(
        "--cancelling", action="store_true", help="The subscription runs out its paid period, then ends"
    )
    billing_simulate.add_argument("--period-end", help="When the paid period ends, as an RFC 3339 time")
    billing_simulate.add_argument(
        "--org-id", help="The org the user pays for to simulate it for; every org they pay for when left out"
    )
    billing_simulate.set_defaults(func=handle_user_billing_simulate)

    personal_org = usub.add_parser("personal-org", help="An org the user pays for, so they can upgrade")
    posub = personal_org.add_subparsers(dest="user_personal_org_action")
    personal_org_create = posub.add_parser(
        "create",
        help="Create an org named after the user, on the signup plan, that they own and pay for. "
        "When they already pay for an org, show that one",
    )
    _user_id_arg(personal_org_create)
    personal_org_create.set_defaults(func=handle_user_personal_org_create)

    deprecation.alias(usub, "get", "show", func=handle_user_show, configure=_user_id_arg)

    create = usub.add_parser("create", help="Provision a user")
    create.add_argument("email", help="User email")
    create.add_argument("--name", default="", help="Display name (optional)")
    create.add_argument("--org-id", dest="org_id", default="", help="Org to place the user in (optional)")
    create.add_argument("--password", default="", help="Initial password (optional)")
    create.add_argument("--admin", dest="admin", action="store_true", help="Grant platform-admin")
    create.set_defaults(func=handle_user_create)

    approve = usub.add_parser("approve", help="Approve a pending membership")
    approve.add_argument("id", help="User id")
    approve.add_argument(
        "--org-id",
        dest="org_id",
        default="",
        help="Org whose membership to approve (default: the user's active org)",
    )
    approve.set_defaults(func=handle_user_approve)

    promote = usub.add_parser("promote", help="Grant platform-admin")
    promote.add_argument("id", help="User id")
    promote.set_defaults(func=handle_user_promote)

    demote = usub.add_parser("demote", help="Revoke platform-admin")
    demote.add_argument("id", help="User id")
    demote.set_defaults(func=handle_user_demote)

    reject = usub.add_parser("reject", help="Decline a pending signup")
    reject.add_argument("id", help="User id")
    reject.add_argument("--org-id", dest="org_id", required=True, help="Org the pending signup belongs to")
    reject.set_defaults(func=handle_user_reject)

    disable = usub.add_parser("disable", help="Disable a user")
    disable.add_argument("id", help="User id")
    disable.set_defaults(func=handle_user_disable)

    enable = usub.add_parser("enable", help="Re-enable a user")
    enable.add_argument("id", help="User id")
    enable.set_defaults(func=handle_user_enable)

    delete = usub.add_parser("delete", help="Hard-delete a disabled user (disable it first)")
    delete.add_argument("id", help="User id")
    delete.set_defaults(func=handle_user_delete)

    reset_password = usub.add_parser("reset-password", help="Set a user's password")
    reset_password.add_argument("id", help="User id")
    reset_password.add_argument("--password", required=True, help="New password")
    reset_password.set_defaults(func=handle_user_reset_password)

    keys = usub.add_parser("keys", help="List a user's API keys")
    keys.add_argument("id", help="User id")
    keys.set_defaults(func=handle_user_keys)

    set_scopes = usub.add_parser("set-scopes", help="Replace an API key's scopes")
    set_scopes.add_argument("id", help="User id")
    set_scopes.add_argument("key_id", help="API key id")
    set_scopes.add_argument(
        "--scope",
        dest="scopes",
        action="append",
        required=True,
        help="A scope to grant (repeat for multiple)",
    )
    set_scopes.set_defaults(func=handle_user_set_scopes)


def _positive_version(raw: str) -> int:
    """A plan version is a whole number of 1 or more."""
    try:
        version = int(raw)
    except ValueError:
        version = 0
    if version < 1:
        raise ArgumentTypeError(f"{raw!r} is not a version: give a whole number of 1 or more")
    return version


def _register_plans(sub: _SubParsersAction[ArgumentParser]) -> None:
    plans = sub.add_parser("plans", help="Each plan's versions, draft and feature flags")
    psub = plans.add_subparsers(dest="plans_action")

    ls = psub.add_parser(
        "list", help="List every plan's versions with their values and org counts, its draft and its feature flags"
    )
    ls.set_defaults(func=handle_plans_list)

    # A published version never changes, so every value write goes to the plan's
    # draft, which serve opens from the current version on the first write.
    draft = psub.add_parser("draft", help="A plan's draft, the next version before it is published")
    dsub = draft.add_subparsers(dest="plans_draft_action")
    draft_update = dsub.add_parser(
        "update", help="Set a value in the plan's draft, opening one if needed; 'none' means no limit"
    )
    draft_update.add_argument("plan", help=PLAN_HELP)
    draft_update.add_argument("name", help="Limit name, such as optimizations.concurrent")
    draft_update.add_argument("value", type=_limit_value, help="A whole number, or 'none' for no limit")
    draft_update.set_defaults(func=handle_plans_draft_update)
    draft_delete = dsub.add_parser("delete", help="Delete a value from the plan's draft, so it sets no limit")
    draft_delete.add_argument("plan", help=PLAN_HELP)
    draft_delete.add_argument("name", help="Limit name")
    draft_delete.set_defaults(func=handle_plans_draft_delete)
    draft_publish = dsub.add_parser("publish", help="Publish the plan's draft as its current version; it moves no org")
    draft_publish.add_argument("plan", help=PLAN_HELP)
    draft_publish.add_argument("--note", default="", help="Why this version exists")
    draft_publish.set_defaults(func=handle_plans_draft_publish)

    move = psub.add_parser("move", help="Move orgs to a published version of their plan; their overrides stay")
    move.add_argument("plan", help=PLAN_HELP)
    move.add_argument("version", type=_positive_version, help="The published version to move to")
    who = move.add_mutually_exclusive_group(required=True)
    who.add_argument(
        "--from-version", dest="from_version", type=_positive_version, help="Move every org on this version"
    )
    who.add_argument("--org", dest="org_id", help="Move this one org")
    move.set_defaults(func=handle_plans_move)

    flags = psub.add_parser("flags", help="A plan's feature flags")
    fsub = flags.add_subparsers(dest="plans_flags_action")
    flag_update = fsub.add_parser(
        "update", help="Pin a feature flag on (or, with --disabled, off) for every org on a plan"
    )
    flag_update.add_argument("plan", help=PLAN_HELP)
    flag_update.add_argument("name", help="Flag name; the flag must already exist")
    flag_update.add_argument("--disabled", action="store_true", help="Pin the flag off (default is on)")
    flag_update.set_defaults(func=handle_plans_flags_update)
    flag_delete = fsub.add_parser("delete", help="Delete a plan's row for a flag so its orgs follow the global default")
    flag_delete.add_argument("plan", help=PLAN_HELP)
    flag_delete.add_argument("name", help="Flag name")
    flag_delete.set_defaults(func=handle_plans_flags_delete)


def _register_signup(sub: _SubParsersAction[ArgumentParser]) -> None:
    signup = sub.add_parser("signup", help="Who may sign up, and the plan a new account's org lands on")
    ssub = signup.add_subparsers(dest="signup_action")

    show = ssub.add_parser("show", help="Show the signup mode in force and the plan for new orgs")
    show.set_defaults(func=handle_signup_show)

    set_signup = ssub.add_parser("update", help="Change the signup mode, the plan for new orgs, or both")
    set_signup.add_argument(
        "--mode",
        choices=(*SIGNUP_MODES, "installation"),
        help="closed, invite or open; 'installation' follows CMPND_SERVE_SIGNUP_MODE again",
    )
    set_signup.add_argument("--default-plan", dest="default_plan", help="The plan for new orgs")
    set_signup.set_defaults(func=handle_signup_update)


def _register_feature_flags(sub: _SubParsersAction[ArgumentParser]) -> None:
    ff = sub.add_parser("feature-flags", help="Runtime feature flags")
    ffsub = ff.add_subparsers(dest="ff_action")

    ls = ffsub.add_parser("list", help="List feature flags")
    ls.set_defaults(func=handle_feature_flags_list)

    set_flag = ffsub.add_parser("set", help="Enable (or, with --disabled, disable) a flag")
    set_flag.add_argument("name", help="Flag name")
    set_flag.add_argument("--disabled", action="store_true", help="Disable the flag (default is enable)")
    set_flag.set_defaults(func=handle_feature_flags_set)


def _register_feedback(sub: _SubParsersAction[ArgumentParser]) -> None:
    group = sub.add_parser("feedback", help="Feedback sent to the Cmpnd team")
    actions = group.add_subparsers(dest="feedback_action")

    ls = actions.add_parser("list", help="List feedback across orgs, unread first")
    ls.add_argument("--unread", action="store_true", help="Only feedback nobody has acknowledged")
    pagination.add_args(ls, with_page_aliases=False, default_limit=50)
    ls.set_defaults(func=handle_feedback_list)

    ack = actions.add_parser("acknowledge", help="Mark one submission as read")
    ack.add_argument("id", help="Submission id (pf_...)")
    ack.set_defaults(func=handle_feedback_acknowledge)


def _register_trace_storage(sub: _SubParsersAction[ArgumentParser]) -> None:
    group = sub.add_parser("trace-storage", help="Whether trace storage is ready for the swap release")
    actions = group.add_subparsers(dest="trace_storage_action")

    show = actions.add_parser(
        "show", help="Show whether the install is ready for the trace storage swap release, and what is missing"
    )
    show.set_defaults(func=handle_trace_storage_show)


# --- org handlers ---------------------------------------------------------


def handle_org_create(client: api_client.ApiClient, args: Any) -> Any:
    # With --owner-email the server marks the org operator-seeded and mails the
    # customer a pre-approved owner invite; redeeming it hands the org over.
    body = {"name": args.name, "github_login": args.github_login}
    if args.owner_email:
        body["owner_email"] = args.owner_email
    return client.post("/api/v1/admin/organizations", json=body)


def handle_org_invite_owner(client: api_client.ApiClient, args: Any) -> Any:
    return client.post(
        f"/api/v1/admin/organizations/{args.org_id}/owner-invite",
        json={"email": args.email},
    )


def handle_org_revoke_invite(client: api_client.ApiClient, args: Any) -> Any:
    return client.post(
        f"/api/v1/admin/organizations/{args.org_id}/owner-invite/revoke",
        json={"email": args.email},
    )


def handle_org_set_owner(client: api_client.ApiClient, args: Any) -> Any:
    # 204 No Content → post() returns None; synthesize a confirmation.
    client.post(f"/api/v1/admin/organizations/{args.org_id}/owner", json={"email": args.email})
    return {"org_id": args.org_id, "owner": args.email}


def handle_org_list(client: api_client.ApiClient, args: Any) -> Any:
    plan = getattr(args, "plan", None)
    path = "/api/v1/admin/organizations"
    params = {"plan": plan} if plan else {}
    page = client.get(path, params=params) if params else client.get(path)
    organizations = list(page["organizations"])
    while cursor := page.get("next_cursor"):
        page = client.get(path, params={**params, "cursor": cursor})
        organizations.extend(page["organizations"])
    return {"organizations": organizations}


def handle_org_show(client: api_client.ApiClient, args: Any) -> Any:
    path = f"/api/v1/admin/organizations/{args.org_id}"
    detail = client.get(path)
    cursor = detail.pop("next_members_cursor", None)
    while cursor:
        page = client.get(path, params={"members_cursor": cursor})
        detail["members"].extend(page["members"])
        cursor = page.get("next_members_cursor")
    return detail


_ORG_SUPPORT_PATH = "/api/v1/admin/org-support"


def handle_org_enter(_client: api_client.ApiClient | None, args: Any) -> dict[str, Any]:
    endpoint = api_client.resolve_endpoint(args)
    api_client.require_home_org(endpoint)
    key, endpoint = api_client.resolve_config(args, use_support=False)
    client = api_client.ApiClient(key, endpoint)
    entry = client.post(_ORG_SUPPORT_PATH, json={"org_id": args.org_id, "reason": args.reason})
    if not isinstance(entry, dict) or not isinstance(entry.get("id"), str) or not entry["id"]:
        raise api_client.CliError("Serve did not return an organization support entry ID.")
    credentials.save_support(endpoint, entry["id"])
    return {"org_id": entry.get("org_id"), "slug": entry.get("slug"), "duration": "1 hour"}


def handle_org_leave(_client: api_client.ApiClient | None, args: Any) -> dict[str, bool]:
    endpoint = api_client.resolve_endpoint(args)
    entry = credentials.support_entry(endpoint)
    if entry is None:
        return {"left": False}
    if not args.local:
        key, endpoint = api_client.resolve_config(args, use_support=False)
        api_client.ApiClient(key, endpoint).delete(f"{_ORG_SUPPORT_PATH}/{quote(entry, safe='')}")
    credentials.clear_support(endpoint, entry)
    return {"left": True}


def handle_org_set_limit(client: api_client.ApiClient, args: Any) -> Any:
    return client.patch(f"/api/v1/admin/organizations/{args.org_id}", json={"max_members": args.max})


def handle_org_set_github_login(client: api_client.ApiClient, args: Any) -> Any:
    # An empty login unlinks the org from GitHub auto-join; pass it through
    # verbatim so the server can distinguish "clear" from "unchanged".
    return client.patch(f"/api/v1/admin/organizations/{args.org_id}", json={"github_login": args.login})


def handle_org_elect_owner(client: api_client.ApiClient, args: Any) -> Any:
    # 204 No Content → post() returns None; synthesize a confirmation.
    client.post(
        "/api/v1/admin/organizations/elect-owner",
        json={"github_login": args.github_login, "user_id": args.user_id},
    )
    return {"elected": args.user_id, "github_login": args.github_login}


def handle_org_usage(client: api_client.ApiClient, args: Any) -> Any:
    return client.get(f"/api/v1/admin/organizations/{args.org_id}/usage")


def handle_org_plan_show(client: api_client.ApiClient, args: Any) -> Any:
    return client.get(f"/api/v1/admin/organizations/{args.org_id}/plan")


def handle_org_plan_update(client: api_client.ApiClient, args: Any) -> Any:
    return client.put(f"/api/v1/admin/organizations/{args.org_id}/plan", json={"plan": args.plan})


def handle_org_comp(client: api_client.ApiClient, args: Any) -> Any:
    path = f"/api/v1/admin/organizations/{args.org_id}"
    if args.end:
        if args.plan or args.until or args.days is not None or args.reason:
            raise SystemExit("cmpnd admin org comp --end: give no --plan, --until, --days or --reason")
        return client.delete(f"{path}/plan-comp")
    if not args.plan or (args.until is None and args.days is None) or not args.reason:
        raise SystemExit("cmpnd admin org comp: give --plan, --until or --days, and --reason (or --end)")
    if args.days is not None and args.days < 1:
        raise SystemExit(f"cmpnd admin org comp: --days is one or more, not {args.days}")
    body: dict[str, Any] = {"plan": args.plan}
    if args.until is not None:
        body["until"] = args.until
    else:
        body["days"] = args.days
    body["reason"] = args.reason
    return client.put(f"{path}/plan", json=body)


def handle_org_plan_payer_update(client: api_client.ApiClient, args: Any) -> Any:
    return client.put(f"/api/v1/admin/organizations/{args.org_id}/plan-payer", json={"user_id": args.user_id})


def handle_org_overrides_update(client: api_client.ApiClient, args: Any) -> Any:
    return client.put(
        f"/api/v1/admin/organizations/{args.org_id}/limits/{args.name}",
        json={"value": args.value},
    )


def handle_org_overrides_delete(client: api_client.ApiClient, args: Any) -> Any:
    return client.delete(f"/api/v1/admin/organizations/{args.org_id}/limits/{args.name}")


def handle_org_flags_list(client: api_client.ApiClient, args: Any) -> Any:
    return client.get(f"/api/v1/admin/organizations/{args.org_id}/feature-flags")


def handle_org_flags_update(client: api_client.ApiClient, args: Any) -> Any:
    return client.put(
        f"/api/v1/admin/organizations/{args.org_id}/feature-flags/{args.name}",
        json={"enabled": not args.disabled},
    )


def handle_org_flags_delete(client: api_client.ApiClient, args: Any) -> Any:
    return client.delete(f"/api/v1/admin/organizations/{args.org_id}/feature-flags/{args.name}")


# --- plan handlers --------------------------------------------------------


def handle_plans_list(client: api_client.ApiClient, _args: Any) -> Any:
    return client.get("/api/v1/admin/plans")


def handle_plans_draft_update(client: api_client.ApiClient, args: Any) -> Any:
    return client.put(f"/api/v1/admin/plans/{args.plan}/draft/limits/{args.name}", json={"value": args.value})


def handle_plans_draft_delete(client: api_client.ApiClient, args: Any) -> Any:
    return client.delete(f"/api/v1/admin/plans/{args.plan}/draft/limits/{args.name}")


def handle_plans_draft_publish(client: api_client.ApiClient, args: Any) -> Any:
    return client.post(f"/api/v1/admin/plans/{args.plan}/draft/publish", json={"note": args.note})


def handle_plans_move(client: api_client.ApiClient, args: Any) -> Any:
    body: dict[str, Any] = {"org_id": args.org_id} if args.org_id is not None else {"from_version": args.from_version}
    return client.post(f"/api/v1/admin/plans/{args.plan}/versions/{args.version}/move", json=body)


def handle_plans_flags_update(client: api_client.ApiClient, args: Any) -> Any:
    return client.put(
        f"/api/v1/admin/plans/{args.plan}/feature-flags/{args.name}",
        json={"enabled": not args.disabled},
    )


def handle_plans_flags_delete(client: api_client.ApiClient, args: Any) -> Any:
    return client.delete(f"/api/v1/admin/plans/{args.plan}/feature-flags/{args.name}")


# --- signup handlers ------------------------------------------------------


def handle_signup_show(client: api_client.ApiClient, _args: Any) -> Any:
    return client.get("/api/v1/admin/signup")


def handle_signup_update(client: api_client.ApiClient, args: Any) -> Any:
    # Send only what was given, so changing one setting leaves the other alone.
    body: dict[str, Any] = {}
    if args.mode is not None:
        body["mode"] = None if args.mode == "installation" else args.mode
    if args.default_plan is not None:
        body["default_plan"] = args.default_plan
    if not body:
        raise SystemExit("cmpnd admin signup update: give --mode, --default-plan, or both")
    return client.patch("/api/v1/admin/signup", json=body)


# --- user handlers --------------------------------------------------------


def handle_user_list(client: api_client.ApiClient, _args: Any) -> Any:
    return client.get("/api/v1/admin/users")


def handle_user_show(client: api_client.ApiClient, args: Any) -> Any:
    return client.get(f"/api/v1/admin/users/{args.id}")


def handle_user_billing_show(client: api_client.ApiClient, args: Any) -> Any:
    return client.get(f"/api/v1/admin/users/{args.id}/billing")


def handle_user_billing_refund(client: api_client.ApiClient, args: Any) -> Any:
    root = f"/api/v1/admin/users/{quote(args.id, safe='')}/billing"
    preview = client.get(f"{root}/invoices/{quote(args.invoice_id, safe='')}/refund-preview")
    amount, currency = preview["amount"], preview["currency"]
    if not args.yes:
        display_amount = (
            f"{amount // 100}.{amount % 100:02d} USD"
            if currency == "usd"
            else f"{amount} {currency.upper()} minor units"
        )
        action = f"Refund {display_amount} from invoice {args.invoice_id} for user {args.id} in org {preview['org_id']}"
        if not sys.stdin.isatty():
            raise api_client.CliError(f"{action}. Re-run with --yes to confirm.")
        if input(f"{action}. Continue? [y/N] ").strip().lower() not in {"y", "yes"}:
            raise api_client.CliError("Refund cancelled.")
    return client.post(
        f"{root}/refunds",
        json={
            "invoice_id": args.invoice_id,
            "reason": args.reason,
            "expected_amount": amount,
            "expected_currency": currency,
        },
    )


def handle_user_billing_simulate(client: api_client.ApiClient, args: Any) -> Any:
    body: dict[str, Any] = {"status": args.status, "cancel_at_period_end": args.cancelling}
    if args.period_end:
        body["current_period_end"] = args.period_end
    if args.org_id:
        body["org_id"] = args.org_id
    return client.put(f"/api/v1/admin/users/{args.id}/billing/simulation", json=body)


def handle_user_personal_org_create(client: api_client.ApiClient, args: Any) -> Any:
    return client.post(f"/api/v1/admin/users/{args.id}/personal-org")


def handle_user_activity(client: api_client.ApiClient, args: Any) -> Any:
    return client.get(f"/api/v1/admin/users/{args.id}/activity")


def handle_user_create(client: api_client.ApiClient, args: Any) -> Any:
    # email/name/org_id/is_admin are always sent; password is only included
    # when supplied so the server keeps its own default (e.g. no local login).
    body = {
        "email": args.email,
        "name": args.name,
        "org_id": args.org_id,
        "is_admin": args.admin,
    }
    if args.password:
        body["password"] = args.password
    return client.post("/api/v1/admin/users", json=body)


def handle_user_approve(client: api_client.ApiClient, args: Any) -> Any:
    user_path = f"/api/v1/admin/users/{args.id}"
    org_id = args.org_id or client.get(user_path)["org_id"]
    return client.post(f"{user_path}/approve", json={"org_id": org_id})


def handle_user_promote(client: api_client.ApiClient, args: Any) -> Any:
    return client.patch(f"/api/v1/admin/users/{args.id}", json={"is_admin": True})


def handle_user_demote(client: api_client.ApiClient, args: Any) -> Any:
    return client.patch(f"/api/v1/admin/users/{args.id}", json={"is_admin": False})


def handle_user_reject(client: api_client.ApiClient, args: Any) -> Any:
    # 204 No Content → post() returns None; synthesize a confirmation.
    client.post(f"/api/v1/admin/users/{args.id}/reject", json={"org_id": args.org_id})
    return {"rejected": args.id}


def handle_user_disable(client: api_client.ApiClient, args: Any) -> Any:
    client.post(f"/api/v1/admin/users/{args.id}/disable")
    return {"disabled": args.id}


def handle_user_enable(client: api_client.ApiClient, args: Any) -> Any:
    client.post(f"/api/v1/admin/users/{args.id}/enable")
    return {"enabled": args.id}


def handle_user_delete(client: api_client.ApiClient, args: Any) -> Any:
    # Hard-delete via the JSON API (the teardown primitive for the e2e suite).
    # Disabled-first is enforced server-side: disable the account before delete.
    # 204 No Content → delete() returns None; synthesize a confirmation.
    client.delete(f"/api/v1/admin/users/{args.id}")
    return {"deleted": args.id}


def handle_user_reset_password(client: api_client.ApiClient, args: Any) -> Any:
    client.post(f"/api/v1/admin/users/{args.id}/reset-password", json={"password": args.password})
    return {"password_reset": args.id}


def handle_user_keys(client: api_client.ApiClient, args: Any) -> Any:
    return client.get(f"/api/v1/admin/users/{args.id}/keys")


def handle_user_set_scopes(client: api_client.ApiClient, args: Any) -> Any:
    return client.put(
        f"/api/v1/admin/users/{args.id}/keys/{args.key_id}/scopes",
        json={"scopes": args.scopes},
    )


# --- feature-flag handlers ------------------------------------------------


def handle_feedback_list(client: api_client.ApiClient, args: Any) -> Any:
    params = pagination.wire(args, "limit_offset", as_str=True)
    if args.unread:
        params["unread"] = "true"
    return client.get("/api/v1/admin/product-feedback", params=params)


def handle_feedback_acknowledge(client: api_client.ApiClient, args: Any) -> Any:
    return client.post(f"/api/v1/admin/product-feedback/{args.id}/acknowledge")


def handle_trace_storage_show(client: api_client.ApiClient, _args: Any) -> Any:
    return client.get("/api/v1/admin/trace-storage/swap-readiness")


def handle_feature_flags_list(client: api_client.ApiClient, _args: Any) -> Any:
    return client.get("/api/v1/admin/feature-flags")


def handle_feature_flags_set(client: api_client.ApiClient, args: Any) -> Any:
    return client.put(f"/api/v1/admin/feature-flags/{args.name}", json={"enabled": not args.disabled})
