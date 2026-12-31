"""
Who does what on a gate or a form: who fills it in, who waits, who approves, and which forms it holds back. Plan
(guardianhub): docs/plans/active/gate-personas-2026-12-24.md. The one reader for the services that need it: Sutram (what
each person sees, answers), tool-registry (gate forms, saving a gate) and consent-management (approvals). Pure.

    rules  = rules_of(gate)                                 a gateway's configuration, or a gate staged in a mission
    seen   = behaviour(rules, viewer, client=..., sent=...)      what to draw for the signed-in user
    answer = allows(rules, viewer, "fill" | "approve", ...)      whether the server takes what they sent, and why not

`viewer` is who_is(<the tenant service's /v1/auth/me>), never something the request says about itself. `client` is the
e-mail of the mission's client. `sent` says whether the gate's form has been sent in.

A gate says it in metadata_info:

    {"form": "/admin/nodes/...", "blocks": ["/admin/nodes/..."], "approve_own": true,
     "personas": [{"name": "client", "when": "user.email == mission.principal", "before": "fill", "after": "read"}, ...]}

    fill            fills the form in                     approve   approves or rejects
    fill_if_asked   the same, when the client asked       read      sees the answers
    wait            sees who is awaited                   hidden    sees nothing

`before` holds until the form is sent in, `after` from then on. A person can match several personas (an administrator who is
also the client): the first one that gives them something to do counts, else the first; `hidden` ends the search. So they
fill in their own form and may approve it; `approve_own: false` asks for a second person.

A gate without personas works as it did: its named people and its runtime expression approve, and the defaults here say the
rest. A condition nobody can read matches nobody.
"""
from __future__ import annotations

import copy
import re
from typing import Any, Dict, Iterable, List, Optional

BEHAVIOURS = ("fill", "fill_if_asked", "approve", "read", "wait", "hidden")
ACTS = ("fill", "fill_if_asked", "approve")
ADMIN_ROLES = ("admin", "tenantadmin", "tenant_admin")
ADMIN, CLIENT, ALWAYS = "user.role == 'admin'", "user.email == mission.principal", "always"
CLEARED = ("APPROVED", "COMPLETED")

# A gateway profile may make a persona's part smaller, never larger
_SMALLER = {"fill": ("fill_if_asked", "read", "wait", "hidden"), "fill_if_asked": ("read", "wait", "hidden"),
            "approve": ("read", "wait", "hidden"), "read": ("wait", "hidden"), "wait": ("hidden",), "hidden": ()}

ONBOARDING, CONSENT, DOCUMENTS, QUESTIONS = (f"/admin/nodes/{n}" for n in (
    "employee_onboarding", "consent-validation", "document-collection", "client-questions"))
# Gates that take the client's own data; every other gate is the firm's. Consent: only the client gives it (31 Dec).
CLIENT_GATES: Dict[str, Dict[str, Any]] = {
    "EMPLOYEE_ONBOARDING": {"admin": "fill_if_asked", "form": ONBOARDING, "blocks": [CONSENT, DOCUMENTS, QUESTIONS]},
    "CONSENT_VALIDATION": {"admin": "wait", "form": CONSENT, "blocks": [DOCUMENTS, QUESTIONS]},
}

_ROLE = re.compile(r"""\s*user\.role\s*==\s*(['"])([^'"]+)\1\s*""")
_EMAIL = re.compile(r"""\s*user\.email\s*==\s*(['"])([^'"]+)\1\s*""")
_CLIENT = re.compile(r"\s*user\.email\s*==\s*mission\.principal\s*")


def _low(value: Any) -> str:
    return str(value or "").strip().lower()


def _dict(value: Any) -> Dict[str, Any]:
    return value if isinstance(value, dict) else {}


# ---------------------------------------------------------------- people

def who_is(me: Optional[Dict[str, Any]]) -> Dict[str, Any]:
    """The signed-in user, from the tenant service's /v1/auth/me."""
    me = _dict(me)
    raw = me.get("role_names") or me.get("roles") or me.get("global_roles") or []
    roles = {_low(r) for r in (raw if isinstance(raw, list) else [raw])} | {_low(me.get("role_name")), _low(me.get("role"))}
    platform = me.get("is_system_admin") is True
    return {"email": _low(me.get("email")), "roles": sorted(roles - {""}), "platform_admin": platform,
            "admin": platform or me.get("is_tenant_admin") is True, "tenant": _low(me.get("tenant_id"))}


def readable(when: Any) -> bool:
    text = str(when or "")
    return text.strip() == ALWAYS or any(p.fullmatch(text) for p in (_ROLE, _EMAIL, _CLIENT))


def matches(when: Any, viewer: Dict[str, Any], client: Optional[str] = None) -> bool:
    text = str(when or "")
    if not viewer.get("email"):
        return False                            # nobody is signed in
    if text.strip() == ALWAYS:
        return True
    if _CLIENT.fullmatch(text):
        return viewer["email"] == _low(client)
    role = _ROLE.fullmatch(text)
    if role:
        return bool(viewer.get("admin")) if _low(role.group(2)) in ADMIN_ROLES else _low(role.group(2)) in viewer.get("roles", [])
    email = _EMAIL.fullmatch(text)
    return bool(email) and viewer["email"] == _low(email.group(2))


# ---------------------------------------------------------------- the rules of a gate

def _persona(name: str, when: str, before: str, after: str) -> Dict[str, str]:
    return {"name": name, "when": when, "before": before, "after": after}


def agent_form(audience: str) -> Dict[str, Any]:
    """The rules of a form an agent asks for (documents, questions). `audience`: client | firm; no approval follows."""
    if audience == "firm":
        personas = [_persona("admin", ADMIN, "fill", "read"), _persona("client", CLIENT, "wait", "wait")]
    else:
        personas = [_persona("client", CLIENT, "fill", "read"), _persona("admin", ADMIN, "fill_if_asked", "read")]
    return {"form": None, "blocks": [], "approve_own": True, "source": "default",
            "personas": [*personas, _persona("other", ALWAYS, "hidden", "hidden")]}


def _approvers(gate: Dict[str, Any]) -> List[str]:
    """Who may approve as the gate says it today: its named people and its expression, as conditions."""
    meta = _dict(gate.get("metadata_info"))
    named = [a.get("approver_email") for a in gate.get("actors") or meta.get("actors") or [] if isinstance(a, dict)]
    if gate.get("actor"):
        named.append(gate["actor"])
    expressions = [gate.get(k) for k in ("runtime_expression", "approver_expression", "actor_expression")]
    found = [f"user.email == '{str(n).strip()}'" for n in named if str(n or "").strip()]
    return list(dict.fromkeys(found + [str(e).strip() for e in expressions if str(e or "").strip()]))


def rules_of(gate: Optional[Dict[str, Any]], audience: Optional[str] = None,
             tighter: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """The complete rules of a gate. `audience`: the form's own x-audience, when it has one. `tighter`: the gateway
    profile's changes to this gate, {"approve_own": false, "personas": {"admin": {"before": "wait"}}}."""
    gate = _dict(gate)
    meta = {**_dict(gate.get("metadata_info")), **_dict(gate.get("rules"))}
    key = str(gate.get("gateway") or gate.get("gateway_key") or gate.get("name") or "").strip().upper()
    # LEXGUARD_EMPLOYEE_ONBOARDING is an onboarding gate too, as Studio reads it
    ours = next((v for k, v in CLIENT_GATES.items() if k in key), None)
    if audience in ("client", "firm"):
        ours = (ours or {"admin": "fill_if_asked"}) if audience == "client" else None
    approvers = _approvers(gate)
    if isinstance(meta.get("personas"), list) and meta["personas"]:
        personas, source = [dict(p) for p in meta["personas"] if isinstance(p, dict)], "gate"
    elif ours:
        personas = [_persona("client", CLIENT, "fill", "read"), *(_persona("approver", a, "wait", "approve") for a in approvers),
                    _persona("admin", ADMIN, ours["admin"], "read"), _persona("other", ALWAYS, "hidden", "hidden")]
        source = "default"
    else:
        personas = [*(_persona("approver", a, "approve", "approve") for a in approvers), _persona("admin", ADMIN, "read", "read"),
                    _persona("client", CLIENT, "wait", "wait"), _persona("other", ALWAYS, "hidden", "hidden")]
        source = "default"
    blocks = meta.get("blocks") if isinstance(meta.get("blocks"), list) else (ours or {}).get("blocks") or []
    rules = {"form": meta.get("form") or (ours or {}).get("form"), "blocks": [str(b) for b in blocks],
             "approve_own": meta.get("approve_own") is not False, "source": source, "personas": personas}
    return tighten(rules, tighter)


def tighten(rules: Dict[str, Any], tighter: Optional[Dict[str, Any]]) -> Dict[str, Any]:
    """The rules with a gateway profile's changes; one that would give a persona more is left out and listed."""
    out, tighter = {**copy.deepcopy(rules), "ignored": list(rules.get("ignored") or [])}, _dict(tighter)
    if tighter.get("approve_own") is False:
        out["approve_own"] = False
    out["blocks"] = list(dict.fromkeys(out["blocks"] + [str(b) for b in tighter.get("blocks") or []]))
    for name, change in _dict(tighter.get("personas")).items():
        for persona in (p for p in out["personas"] if p.get("name") == name):
            for phase in ("before", "after"):
                wanted, now = _dict(change).get(phase), persona.get(phase)
                if wanted in (None, now):
                    continue
                if wanted in _SMALLER.get(now, ()):
                    persona[phase] = wanted
                else:
                    out["ignored"].append(f"{name}, {phase}: {wanted} is not less than {now}")
    return out


# ---------------------------------------------------------------- one person

def _pick(rules: Dict[str, Any], viewer: Dict[str, Any], client: Optional[str], phase: str) -> Dict[str, Any]:
    first = None
    for persona in rules.get("personas") or []:
        if not matches(persona.get("when"), viewer, client):
            continue
        does = persona.get(phase) if persona.get(phase) in BEHAVIOURS else "hidden"
        found = {"persona": persona.get("name"), "behaviour": does}
        if does in ACTS:
            return found
        if does == "hidden":
            return first or found
        first = first or found
    return first or {"persona": None, "behaviour": "hidden"}


def behaviour(rules: Dict[str, Any], viewer: Dict[str, Any], *, client: Optional[str] = None, sent: bool = False,
              filled_by: Optional[str] = None, tenant: Optional[str] = None) -> Dict[str, Any]:
    """{persona, behaviour, awaiting}: what this person sees now. `filled_by`: who sent the form in."""
    if not _same_tenant(viewer, tenant):
        return {"persona": None, "behaviour": "hidden", "awaiting": None}
    found = _pick(rules, viewer, client, "after" if sent else "before")
    if found["behaviour"] == "approve" and _own(rules, viewer, filled_by):
        found["behaviour"] = "read"
    return {**found, "awaiting": awaiting(rules, sent)}


def awaiting(rules: Dict[str, Any], sent: bool = False) -> Optional[str]:
    """Who has to act next: client | firm | None."""
    phase, clients = "after" if sent else "before", set()
    for persona in rules.get("personas") or []:
        if persona.get(phase) in ("fill", "approve"):
            clients.add(bool(_CLIENT.fullmatch(str(persona.get("when") or ""))))
    return "client" if True in clients else ("firm" if clients else None)


def _own(rules: Dict[str, Any], viewer: Dict[str, Any], filled_by: Optional[str]) -> bool:
    return not rules.get("approve_own", True) and bool(filled_by) and viewer.get("email") == _low(filled_by)


def _same_tenant(viewer: Dict[str, Any], tenant: Optional[str]) -> bool:
    return bool(viewer.get("platform_admin")) or not tenant or viewer.get("tenant") in ("", None, _low(tenant))


def allows(rules: Dict[str, Any], viewer: Dict[str, Any], action: str, *, client: Optional[str] = None, sent: bool = False,
           asked: bool = False, filled_by: Optional[str] = None, tenant: Optional[str] = None) -> Dict[str, Any]:
    """Whether the server takes what this person sent: {ok, why, persona, behaviour, for_client}. `asked`: they said that the
    client asked them to; `for_client` then says to keep who entered it. `why` is a sentence they can read."""
    seen = behaviour(rules, viewer, client=client, sent=sent, filled_by=filled_by, tenant=tenant)
    does, out = seen["behaviour"], {"persona": seen["persona"], "behaviour": seen["behaviour"], "for_client": False}

    def no(why: str) -> Dict[str, Any]:
        return {**out, "ok": False, "why": why}
    if not viewer.get("email"):
        return no("Sign in first.")
    if not _same_tenant(viewer, tenant):
        return no("Your session belongs to another organization.")
    if action == "approve":
        if does == "approve":
            return {**out, "ok": True, "why": f"{seen['persona']} may approve this"}
        if sent and _own(rules, viewer, filled_by):
            return no("You filled this in, so somebody else has to approve it.")
        if not sent and _pick(rules, viewer, client, "after")["behaviour"] == "approve":
            return no("The form has not been sent in yet, so there is nothing to approve.")
        return no("You may not approve this. An administrator can change who may, in Gateway Management.")
    if action == "fill":
        # A gate of the firm's can have a form of its own: it goes with the decision
        if does == "fill" or (does == "approve" and not sent):
            return {**out, "ok": True, "why": f"{seen['persona']} fills this in"}
        if does == "fill_if_asked":
            return {**out, "ok": True, "for_client": True, "why": "entered at the client's request"} if asked \
                else no("Only the client fills this in, unless they asked you to do it for them.")
        if sent:
            return no("This has already been sent in.")
        return no("Only the client can fill this in." if seen["awaiting"] == "client" else "The firm fills this in.")
    return no(f"There is no action called {action}.")


# ---------------------------------------------------------------- what a gate holds back

def held_back_by(form: str, gates: Iterable[Dict[str, Any]]) -> Optional[str]:
    """The first gate of the mission that holds this form back, by name; None when the form may be sent in. `gates`: the
    mission's gates, each with its status and, when Sutram stages them, its `rules`. A rejected gate holds back too."""
    wanted = _node(form)
    for gate in gates or []:
        if isinstance(gate, dict) and str(gate.get("status") or "PENDING").upper() not in CLEARED:
            if wanted and wanted in {_node(b) for b in rules_of(gate)["blocks"]}:
                return str(gate.get("gateway") or gate.get("gateway_key") or gate.get("name") or "")
    return None


def _node(address: Any) -> str:
    return _low(address).rstrip("/").rsplit("/", 1)[-1].replace("_", "-")


# ---------------------------------------------------------------- before saving

def check_gate(gate: Dict[str, Any], forms: Optional[Iterable[str]] = None) -> List[str]:
    """What is wrong with a gate an administrator wants to save, in sentences. `forms`: the addresses that exist."""
    meta, out = _dict(gate.get("metadata_info")), []
    known = None if forms is None else {_node(f) for f in forms}
    for address in [meta.get("form"), *(meta.get("blocks") if isinstance(meta.get("blocks"), list) else [])]:
        if address and known is not None and _node(address) not in known:
            out.append(f"There is no form {address}.")
    if meta.get("form") and _node(meta["form"]) in {_node(b) for b in meta.get("blocks") or []}:
        out.append("A gate cannot hold back its own form.")
    out += [f"Nobody can be matched by: {a}" for a in _approvers(gate) if not readable(a)]
    personas = meta.get("personas")
    if personas is None:
        if not _approvers(gate):
            out.append("Nobody can approve this gate: name a person or a role.")
        return out
    if not isinstance(personas, list) or not all(isinstance(p, dict) for p in personas) or not personas:
        return out + ["personas must be a list of roles."]
    names = [p.get("name") for p in personas]
    if not all(names) or len(set(names)) != len(names):
        out.append("Every role needs a name of its own.")
    for p in personas:
        if not readable(p.get("when")):
            out.append(f"{p.get('name')}: '{p.get('when')}' cannot be read. Use a role, an e-mail, the mission's client or always.")
        for phase in ("before", "after"):
            if p.get(phase) not in BEHAVIOURS:
                out.append(f"{p.get('name')}: {phase} must be one of {', '.join(BEHAVIOURS)}.")
    if not any(p.get(phase) in ("fill", "approve") for p in personas for phase in ("before", "after")):
        out.append("Nobody can clear this gate: one role has to fill it in or approve it.")
    if not any(p.get("before") in ("fill", "approve") for p in personas):
        out.append("Nobody can start: before the form is sent in, one role has to fill it in or approve.")
    return out
