"""Machines — the hub's routes and the machines' channel (2026-11-13).

Hub (the owner's UI and CLI; the access gate already admitted the caller):

- ``GET  /api/machines`` — joined machines with status and runners.
- ``POST /api/machines/join-codes`` — a one-time code another computer joins with.
- ``PATCH /api/machines/{id}`` / ``DELETE /api/machines/{id}`` — rename, remove (revokes its token).
- ``GET  /api/machines/{id}/jobs``, ``GET /api/machines/jobs/{id}``, ``POST /api/machines/jobs/{id}/cancel``.
- ``POST /api/machines/commands`` — run one command on a machine (contract ``run_command``, confirm tier: the
  owner's request is the confirmation, as for ``POST /api/run-command``).
- ``POST /api/machines/runners`` / ``POST /api/machines/runners/remove`` — a GitHub runner on a machine.
- ``GET  /api/machines/repos`` / ``PUT /api/machines/routing`` — which repositories run on the owner's machines.

This computer as a machine of another AgntSpace (``/api/this-machine``, 2026-11-18): the state, offer to a
hub nearby / stop, allow or refuse a request after comparing the code, join with a pasted link, leave.

Machine channel (``/api/machine-agent/*``, the only prefix a machine token reaches):
``hello``, ``poll``, ``jobs/{id}/output``, ``jobs/{id}/finish``. Each call names its machine by its
bearer token, verified here — so it works over loopback too, where the gate asks for nothing.
"""

from __future__ import annotations

import logging
import re
import shlex
from typing import Any

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, Field

from agntspace.machines import agent_api as _agent_api
from agntspace.machines.agent_api import FinishRequest, HelloRequest, OutputRequest, PollRequest
from agntspace.machines.github import GitHubClient, GitHubError, check_repo, runner_labels
from agntspace.machines.service import JobNotFound, MachineNotFound, MachineService

log = logging.getLogger(__name__)

router = APIRouter(prefix="/machines", tags=["machines"])
agent_router = APIRouter(prefix="/machine-agent", tags=["machines"])


# ── helpers ─────────────────────────────────────────────────────────
def _service(request: Request) -> MachineService:
    svc = getattr(request.app.state, "machine_service", None)
    if svc is None:
        raise HTTPException(status_code=503, detail="Machines are not available in this process.")
    return svc


def _github(request: Request) -> GitHubClient:
    client = getattr(request.app.state, "machine_github", None)
    if client is None:
        client = GitHubClient(getattr(request.app.state, "credential_store", None))
        request.app.state.machine_github = client
    return client


def _activity(request: Request, action: str, summary: str, details: dict[str, Any], importance: str = "medium") -> None:
    activity = getattr(request.app.state, "activity_logger", None)
    if activity is None:
        return
    try:
        activity.log(category="user", action=action, summary=summary, details=details, importance=importance)
        request.state.activity_recorded = True
    except Exception:  # noqa: BLE001
        log.debug("machines activity event failed", exc_info=True)


def _gh_error(exc: GitHubError) -> HTTPException:
    status = {"bad_repo": 422, "bad_variable": 422, "unsupported_platform": 422, "github_not_connected": 409,
              "github_forbidden": 403, "github_not_found": 404, "github_rate_limited": 429}.get(exc.code, 502)
    return HTTPException(status_code=status, detail={"error": exc.code, "message": str(exc)})


async def _machine(svc: MachineService, machine_id: str) -> dict[str, Any]:
    try:
        return await svc.get(machine_id)
    except MachineNotFound:
        raise HTTPException(status_code=404, detail="No machine with that id — it was removed or never joined.") from None


def _is_loopback_host(host: str) -> bool:
    import ipaddress  # noqa: PLC0415

    name = host.strip().strip("[]").lower()
    if name == "localhost":
        return True
    try:
        return ipaddress.ip_address(name).is_loopback
    except ValueError:
        return False


def _public(machine: dict[str, Any]) -> dict[str, Any]:
    return {k: v for k, v in machine.items() if k != "token_id"}


# ── hub: machines ───────────────────────────────────────────────────
@router.get("")
async def list_machines(request: Request) -> dict[str, Any]:
    listing = await _service(request).list_machines()
    listing["machines"] = [_public(m) for m in listing["machines"]]
    # A machine says its runner is on, not what it runs; GitHub's job list does.
    ci = getattr(request.app.state, "ci_source", None)
    if ci is not None:
        for m in listing["machines"]:
            m["runners"] = ci.machine_runners(m["runners"])
    # A machine this hub cannot reach explains why and what to do (Rule 26).
    from agntspace.automation.remediation import annotate_remediation

    annotate_remediation(
        [m["connection"] for m in listing["machines"] if (m.get("connection") or {}).get("reason")],
        getattr(request.app.state, "remediation_catalog", None),
        signal_keys=("reason",),
        error_keys=("last_error",),
    )
    return listing


class JoinCodeRequest(BaseModel):
    label: str = Field("", max_length=60, description="What to call the machine (optional; it reports its own name)")


@router.post("/join-codes")
async def create_join_code(request: Request, body: JoinCodeRequest) -> dict[str, Any]:
    """A one-time code (shown once, valid for minutes) that lets one computer
    join as a machine. It is a device pairing at the ``machine`` scope, so the
    token the machine gets reaches only /api/machine-agent/."""
    access = getattr(request.app.state, "access", None)
    if access is None or access.pairings is None:
        raise HTTPException(status_code=503, detail="Device pairing is not available on this AgntSpace.")
    from agntspace.api.routes.access import _fingerprint_prefix, _node_address  # noqa: PLC0415
    from agntspace.security.pairing_devices import format_code  # noqa: PLC0415

    row, code = await access.create_pairing(scope="machine", label=body.label or "machine", created_by="machines")
    address, guessed = _node_address(request, access)
    _fp_full, fp16 = _fingerprint_prefix(request)
    link = f"{address}/pair#{code}" + (f"&fp={fp16}" if fp16 else "")
    command = f'agntspace machine join "{link}"' + (f" --name {shlex.quote(body.label)}" if body.label else "")
    _activity(request, "machine_join_code_created", f"A machine join code was created ({body.label or 'unnamed'})",
              {"pairing_id": row["id"], "label": body.label, "expires_at": row["expires_at"]}, importance="high")
    secure = address.startswith("https://")
    # A hub bound to loopback answers on no network address, whatever the
    # link names (the link named raider18:9443 on a 127.0.0.1-only hub and
    # the join could only fail). A reverse proxy on this computer can still
    # publish it, which is what trust_proxy declares.
    settings = getattr(request.app.state, "settings", None)
    listen_host = str(getattr(settings, "host", "127.0.0.1") or "127.0.0.1")
    local_only = _is_loopback_host(listen_host) and not bool(getattr(settings, "trust_proxy", False))
    return {
        "id": row["id"], "code": format_code(code), "expires_at": row["expires_at"], "link": link,
        "address": address, "address_guessed": guessed, "command": command, "secure": secure,
        "local_only": local_only,
        "note": "Run the command on the other computer (AgntSpace must be installed there). The code works once."
        + ("" if secure else " This AgntSpace serves no HTTPS yet, so only a machine on THIS computer can join; "
           "set up HTTPS for other devices first (Settings → Security → Remote access → HTTPS names)."),
    }


# ── Nearby: one-click join (tasks/plan-machine-nearby-join.md) ─────────────────
# A machine that runs `agntspace machine offer` answers discovery on the local
# network. Join agrees on a 6-digit code with it; nothing is trusted or sent
# until the person here confirms the code and the person there allows it.
_NEARBY_TTL_S = 180.0


def _pairings(request: Request) -> dict[str, Any]:
    store = getattr(request.app.state, "nearby_pairings", None)
    if store is None:
        store = {}
        request.app.state.nearby_pairings = store
    return store


async def _drop_stale(request: Request) -> None:
    import time

    store = _pairings(request)
    for sid, pairing in list(store.items()):
        if time.monotonic() - pairing.started > _NEARBY_TTL_S:
            store.pop(sid, None)
            await pairing.close()


@router.get("/nearby")
async def list_nearby() -> dict[str, Any]:
    """Computers on this network that offer themselves (`agntspace machine offer`)."""
    from agntspace.machines.nearby import discover

    try:
        found = await discover()
    except OSError as exc:
        raise HTTPException(status_code=503, detail={"code": "discovery_failed", "message": f"Could not look for nearby computers: {exc}"}) from None
    return {"machines": [m.__dict__ for m in found]}


class NearbyJoinRequest(BaseModel):
    address: str = Field(..., max_length=64)
    port: int = Field(..., ge=1, le=65535)
    name: str = Field("", max_length=60)
    allow_network: bool = Field(False, description="Consent to serve HTTPS to this network so the machine can connect")
    channel: bool = Field(False, description="The machine's offer announced a channel join (this hub opens every connection)")


@router.post("/nearby/join")
async def nearby_join(request: Request, body: NearbyJoinRequest) -> dict[str, Any]:
    """Agree on the code with a nearby machine. Returns the code to compare; nothing is sent yet."""
    import ipaddress
    import secrets

    from agntspace.machines.nearby import (
        NearbyMachine,
        PairingError,
        format_code,
        local_ipv4_for,
        start_pairing,
    )

    try:
        peer = ipaddress.ip_address(body.address)
    except ValueError:
        raise HTTPException(status_code=422, detail={"code": "bad_address", "message": "Not an IP address."}) from None
    if not (peer.is_private or peer.is_loopback or peer.is_link_local):
        raise HTTPException(status_code=422, detail={"code": "not_local", "message": "Only computers on the local network can join this way."})
    lan_ip = local_ipv4_for(str(peer))
    settings = getattr(request.app.state, "settings", None)
    names = list(getattr(settings, "tls_names", []) or [])

    def _needs_consent() -> bool:
        return lan_ip not in names and not body.allow_network

    consent = HTTPException(status_code=409, detail={
        "code": "needs_network_consent", "address": lan_ip,
        "message": f"The machine connects to this AgntSpace over HTTPS at {lan_ip}. Joining turns that on for your network; every device still needs its own token.",
    })
    # An offer that announced a channel join is asked nothing: it never
    # connects here, this hub opens every connection to it
    # (tasks/plan-machine-hub-dials.md). Whether it really takes one is known
    # after the code exchange below, and an older machine is asked then.
    if not body.channel and _needs_consent():
        raise consent
    await _drop_stale(request)
    hub_name = str(getattr(settings, "node_name", "") or "") or __import__("socket").gethostname()
    machine = NearbyMachine(f"{body.address}:{body.port}", body.name or body.address, "", str(peer), body.port, 0)
    try:
        pairing = await start_pairing(machine, hub_name=hub_name)
    except PairingError as exc:
        raise HTTPException(status_code=502, detail={"code": exc.code, "message": str(exc)}) from None
    # A machine that takes a channel join never connects to this AgntSpace, so
    # HTTPS for the network is neither needed nor asked for. An older machine
    # still joins with a link and connects here over HTTPS.
    if not pairing.channel and lan_ip not in names:
        if _needs_consent():
            await pairing.close()
            raise consent
        from agntspace.api.routes.access import TlsNamesRequest, access_tls_set

        await access_tls_set(request, TlsNamesRequest(names=[*names, lan_ip]))
    session = secrets.token_hex(12)
    pairing.lan_ip = lan_ip  # type: ignore[attr-defined]
    _pairings(request)[session] = pairing
    _activity(request, "machine_nearby_code_shown", f"Pairing with nearby computer {machine.name} ({machine.address})",
              {"address": machine.address, "name": machine.name}, importance="high")
    return {"session": session, "code": format_code(pairing.code), "machine": machine.name}


@router.post("/nearby/{session}/confirm")
async def nearby_confirm(request: Request, session: str) -> dict[str, Any]:
    """The person here saw the same code: send the sealed join link and wait for the machine to join."""
    from agntspace.api.routes.access import _fingerprint_prefix, _https_port
    from agntspace.machines.nearby import PairingError

    pairing = _pairings(request).pop(session, None)
    if pairing is None:
        raise HTTPException(status_code=404, detail={"code": "no_pairing", "message": "That pairing expired. Click Join again."})
    access = getattr(request.app.state, "access", None)
    if access is None or access.pairings is None:
        await pairing.close()
        raise HTTPException(status_code=503, detail="Device pairing is not available on this AgntSpace.")
    row, code = await access.create_pairing(scope="machine", label=pairing.machine.name or "machine", created_by="machines-nearby")
    try:
        if pairing.channel:
            joined = await _finish_channel_join(request, pairing, access, code)
        else:
            _fp, fp16 = _fingerprint_prefix(request)
            link = f"https://{pairing.lan_ip}:{_https_port(request)}/pair#{code}" + (f"&fp={fp16}" if fp16 else "")
            joined = await pairing.finish(link)
    except PairingError as exc:
        _activity(request, "machine_nearby_refused", f"Nearby computer {pairing.machine.name} did not join ({exc.code})",
                  {"code": exc.code, "address": pairing.machine.address}, importance="high")
        status = 403 if exc.code == "denied" else 502
        raise HTTPException(status_code=status, detail={"code": exc.code, "message": str(exc)}) from None
    _activity(request, "machine_nearby_joined", f"Nearby computer {joined.get('name') or pairing.machine.name} joined",
              {"address": pairing.machine.address, "machine_id": joined.get("machine_id"), "pairing_id": row["id"]}, importance="high")
    return {"joined": True, "name": joined.get("name") or pairing.machine.name, "machine_id": joined.get("machine_id") or "",
            "transport": "channel" if pairing.channel else "https", "connecting": bool(joined.get("connecting"))}


async def _finish_channel_join(request: Request, pairing: Any, access: Any, code: str) -> dict[str, Any]:
    """Hand the machine its token over the pairing connection and record where
    this hub will connect to it. The code was created a moment ago and is
    redeemed here, so the token is minted by the same path as every device's."""
    import asyncio

    from agntspace.machines import channel as _channel
    from agntspace.machines.nearby import PairingError

    label = pairing.machine.name or "machine"
    minted = await access.pair(code, device_label=label, device_kind="machine")
    if not minted or not minted.get("raw_token"):
        await pairing.close()
        raise PairingError("pair_failed", "This AgntSpace could not create the machine's token. Click Join again.")
    settings = getattr(request.app.state, "settings", None)
    hub_name = str(getattr(settings, "node_name", "") or "") or __import__("socket").gethostname()
    ident = await asyncio.to_thread(_channel.hub_identity, hub_name)
    try:
        joined = await pairing.finish_channel(token=minted["raw_token"], hub_cert=ident.cert_pem,
                                              hub_url=f"https://{pairing.lan_ip}", hub_name=hub_name)
    except PairingError:
        await access.revoke_token(minted["token_id"])
        raise
    svc = _service(request)
    await svc.add_channel_endpoint(minted["token_id"], address=pairing.machine.address, port=int(joined["channel_port"]),
                                   cert_pem=joined["channel_cert"], install_id=str(joined.get("install") or pairing.install))
    dialler = getattr(request.app.state, "machine_channel_dialler", None)
    if dialler is None:
        # No process here dials machines (a split stack without the owner, or
        # the dialler failed to start): say it is not connected rather than wait.
        return {**joined, "machine_id": "", "connecting": True}
    dialler.kick()
    # The machine says hello once its agent is running and this hub has
    # connected; wait briefly so the page can name it, and say so if not yet.
    machine = None
    for _ in range(40):
        machine = await svc.machine_for_token(minted["token_id"])
        if machine is not None:
            break
        await asyncio.sleep(0.5)
    return {**joined, "machine_id": machine["id"] if machine else "", "connecting": machine is None}


@router.post("/nearby/{session}/cancel")
async def nearby_cancel(request: Request, session: str) -> dict[str, Any]:
    """The codes did not match, or the person changed their mind: close the pairing; nothing was sent."""
    pairing = _pairings(request).pop(session, None)
    if pairing is not None:
        await pairing.close()
    return {"cancelled": pairing is not None}


class RenameRequest(BaseModel):
    name: str = Field(..., min_length=1, max_length=60)


@router.patch("/{machine_id}")
async def rename_machine(request: Request, machine_id: str, body: RenameRequest) -> dict[str, Any]:
    svc = _service(request)
    await _machine(svc, machine_id)
    try:
        machine = await svc.rename(machine_id, body.name)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    _activity(request, "machine_renamed", f"A machine was renamed to {machine['name']}", {"machine_id": machine_id, "name": machine["name"]}, "low")
    return {"machine": _public(machine)}


@router.delete("/{machine_id}")
async def remove_machine(request: Request, machine_id: str) -> dict[str, Any]:
    """Forget a machine and revoke its token: it can no longer reach this hub.
    Its runners keep running on that computer until it is told to remove them
    or they are deleted on GitHub; say so rather than pretend otherwise."""
    svc = _service(request)
    machine = await _machine(svc, machine_id)
    await svc.remove(machine_id)
    access = getattr(request.app.state, "access", None)
    revoked = False
    if access is not None:
        try:
            revoked = bool(await access.tokens.revoke(machine["token_id"]))
        except Exception:  # noqa: BLE001
            log.warning("could not revoke machine token %s", machine["token_id"], exc_info=True)
    _activity(request, "machine_removed", f"A machine was removed: {machine['name']}",
              {"machine_id": machine_id, "name": machine["name"], "token_revoked": revoked, "runners": [r.get("name") for r in machine["runners"]]}, "high")
    return {"removed": True, "token_revoked": revoked, "runners_left": [r.get("name") for r in machine["runners"]]}


@router.get("/{machine_id}/jobs")
async def machine_jobs(request: Request, machine_id: str, limit: int = 20) -> dict[str, Any]:
    svc = _service(request)
    await _machine(svc, machine_id)
    return await svc.list_jobs(machine_id, limit=limit)


@router.get("/jobs/{job_id}")
async def get_job(request: Request, job_id: str) -> dict[str, Any]:
    try:
        return {"job": await _service(request).get_job(job_id)}
    except JobNotFound:
        raise HTTPException(status_code=404, detail="No job with that id.") from None


@router.post("/jobs/{job_id}/cancel")
async def cancel_job(request: Request, job_id: str) -> dict[str, Any]:
    try:
        job = await _service(request).cancel(job_id)
    except JobNotFound:
        raise HTTPException(status_code=404, detail="No job with that id.") from None
    _activity(request, "machine_job_cancel_requested", f"User asked to stop a machine job: {job['summary'][:100]}",
              {"job_id": job_id, "machine_id": job["machine_id"], "status": job["status"]})
    return {"job": job}


class CommandRequest(BaseModel):
    machine_id: str
    argv: list[str] | None = Field(None, description="One element per argument; never a shell string")
    command: str | None = Field(None, description="A command line, split like a POSIX shell would (no shell runs it)")


@router.post("/commands")
async def run_on_machine(request: Request, body: CommandRequest) -> dict[str, Any]:
    """Queue one command on a machine. No shell: ``argv[0]`` is the program,
    the rest are its arguments, run in the machine's work folder."""
    svc = _service(request)
    machine = await _machine(svc, body.machine_id)
    argv = list(body.argv or [])
    if not argv and body.command:
        try:
            argv = shlex.split(body.command)
        except ValueError as exc:
            raise HTTPException(status_code=422, detail=f"The command line could not be split: {exc}") from exc
    if not argv or not all(isinstance(a, str) and a for a in argv) or len(argv) > 200:
        raise HTTPException(status_code=422, detail="Give a command to run (argv, 1–200 non-empty strings).")
    rendered = shlex.join(argv)
    job = await svc.enqueue(body.machine_id, "command", {"argv": argv}, summary=rendered, requested_by="user")
    _activity(request, "machine_command_requested", f"User ran `{rendered[:120]}` on {machine['name']}",
              {"job_id": job["id"], "machine_id": body.machine_id, "machine": machine["name"], "argv": argv}, "high")
    decisions = getattr(request.app.state, "decisions", None)
    if decisions is not None:
        try:
            await decisions.record(actor="user", action_type="run_command", action_target=f"{machine['name']}: {rendered}",
                                   contract_action="run_command", contract_result="allowed", triggered_by="user",
                                   rationale=f"machine={body.machine_id} job={job['id']}")
        except Exception:  # noqa: BLE001
            log.debug("machine command decision row failed", exc_info=True)
    return {"job": job, "machine_online": machine["online"]}


# ── hub: GitHub runners ─────────────────────────────────────────────
class RunnerRequest(BaseModel):
    machine_id: str
    repo: str = Field(..., description="owner/name")
    labels: list[str] = Field(default_factory=list, description="Extra labels beyond self-hosted, OS and arch")
    name: str = ""
    where: str = Field("native", pattern="^(native|wsl)$", description="native: a runner for the machine's own OS; wsl: a Linux runner in a WSL distribution of a Windows machine")
    distro: str = Field("", max_length=64, description="The WSL distribution, when where is wsl (default: the machine's default distribution)")


def _runner_name(machine: dict[str, Any], repo: str, requested: str, *, where: str = "native") -> str:
    base = requested.strip() or f"{machine['name']}-{repo.split('/')[1]}" + ("-wsl" if where == "wsl" else "")
    clean = re.sub(r"[^A-Za-z0-9_.-]+", "-", base).strip("-.")[:60]
    return clean or "runner"


@router.post("/runners")
async def add_runner(request: Request, body: RunnerRequest) -> dict[str, Any]:
    """Install a GitHub Actions runner for ``repo`` on a machine: the hub
    mints the one-hour registration token and picks the official release for
    the machine's OS; the machine downloads, verifies, registers and keeps it
    running."""
    svc = _service(request)
    machine = await _machine(svc, body.machine_id)
    gh = _github(request)
    distro = ""
    runner_os = machine["platform"]
    extra = list(body.labels)
    if body.where == "wsl":
        wsl = machine.get("wsl") or {}
        if machine["platform"] != "windows" or not wsl.get("distros"):
            raise HTTPException(status_code=422, detail={
                "error": "no_wsl",
                "message": f"{machine['name']} reports no WSL distribution, so it cannot run a Linux runner. Install WSL there (wsl --install) and try again in a few minutes.",
            })
        distro = body.distro.strip() or wsl.get("default") or wsl["distros"][0]
        if distro not in wsl["distros"]:
            raise HTTPException(status_code=422, detail={
                "error": "unknown_distro",
                "message": f"{machine['name']} has no WSL distribution named {distro!r}. It has: {', '.join(wsl['distros'])}.",
            })
        runner_os = "linux"
        extra = [*extra, "wsl"]
    try:
        repo = check_repo(body.repo)
        labels = runner_labels(runner_os, machine["arch"], extra)
        asset = await gh.runner_asset(runner_os, machine["arch"])
        token = await gh.registration_token(repo)
    except GitHubError as exc:
        raise _gh_error(exc) from exc
    name = _runner_name(machine, repo, body.name, where=body.where)
    if any(r.get("name") == name for r in machine["runners"]):
        raise HTTPException(status_code=409, detail=f"{machine['name']} already has a runner named {name}; remove it first or pick another name.")
    payload: dict[str, Any] = {"repo": repo, "name": name, "labels": labels, "asset": asset, "where": body.where}
    if distro:
        payload["distro"] = distro
    where_text = f" (Linux, in WSL {distro})" if distro else ""
    job = await svc.enqueue(
        body.machine_id, "runner_install", payload,
        summary=f"Install runner {name} for {repo}{where_text}", requested_by="user", secret={"token": token},
    )
    _activity(request, "machine_runner_install_requested", f"User added a GitHub runner for {repo} on {machine['name']}{where_text}",
              {"job_id": job["id"], "machine_id": body.machine_id, "repo": repo, "name": name, "labels": labels,
               "version": asset["version"], "where": body.where, "distro": distro}, "high")
    return {"job": job, "name": name, "labels": labels, "version": asset["version"], "where": body.where, "distro": distro}


class RunnerRemoveRequest(BaseModel):
    machine_id: str
    name: str


@router.post("/runners/remove")
async def remove_runner(request: Request, body: RunnerRemoveRequest) -> dict[str, Any]:
    svc = _service(request)
    machine = await _machine(svc, body.machine_id)
    runner = next((r for r in machine["runners"] if r.get("name") == body.name), None)
    if runner is None:
        raise HTTPException(status_code=404, detail=f"{machine['name']} reports no runner named {body.name}.")
    try:
        token = await _github(request).remove_token(str(runner.get("repo") or ""))
    except GitHubError as exc:
        raise _gh_error(exc) from exc
    job = await svc.enqueue(body.machine_id, "runner_remove", {"name": body.name}, summary=f"Remove runner {body.name}",
                            requested_by="user", secret={"token": token})
    _activity(request, "machine_runner_remove_requested", f"User removed runner {body.name} from {machine['name']}",
              {"job_id": job["id"], "machine_id": body.machine_id, "name": body.name, "repo": runner.get("repo")}, "high")
    return {"job": job}


# ── hub: which repositories run on the owner's machines ─────────────
def _repos_watched(request: Request) -> list[str]:
    ci = getattr(request.app.state, "ci_source", None)
    try:
        return list(ci.configured_repos()) if ci is not None else []
    except Exception:  # noqa: BLE001
        return []


@router.get("/repos")
async def repos(request: Request) -> dict[str, Any]:
    """Every repository Agent runs watches or a machine has a runner for:
    which variable its workflows read to pick a runner, its current value,
    and the runners the owner's machines have for it."""
    svc = _service(request)
    listing = await svc.list_machines()
    by_repo: dict[str, list[dict[str, Any]]] = {}
    for m in listing["machines"]:
        for r in m["runners"]:
            if r.get("repo"):
                by_repo.setdefault(r["repo"], []).append({"machine": m["name"], "machine_id": m["id"], "online": m["online"], **r})
    names = sorted(set(_repos_watched(request)) | set(by_repo), key=str.lower)
    gh = _github(request)
    from agntspace.machines.github import gather_limited  # noqa: PLC0415

    async def one(repo: str) -> dict[str, Any]:
        row: dict[str, Any] = {"repo": repo, "runners": by_repo.get(repo, []), "variables": [], "error": ""}
        try:
            variables = await gh.runner_variables(repo)
            values = await gather_limited([lambda v=v: gh.get_variable(repo, v) for v in variables])
            row["variables"] = [{"name": v, "value": value} for v, value in zip(variables, values, strict=True)]
        except GitHubError as exc:
            row["error"] = str(exc)
        row["labels"] = _shared_labels(row["runners"])
        return row

    # The repositories are read concurrently (each is several GitHub calls).
    rows = list(await gather_limited([lambda r=r: one(r) for r in names], limit=len(names) or 1))
    # bounded by domain — the repositories one owner watches (Agent runs caps it at 5) plus those with runners
    return {"repos": rows, "total": len(rows), "github_auth": gh.auth}


def _shared_labels(runners: list[dict[str, Any]]) -> list[str]:
    """The labels every one of a repo's runners has — what ``runs-on`` may ask for."""
    sets = [list(r.get("labels") or []) for r in runners]
    if not sets:
        return []
    shared = [lbl for lbl in sets[0] if all(lbl in s for s in sets[1:])]
    return shared


class RoutingRequest(BaseModel):
    repo: str
    variable: str
    use: str = Field(..., pattern="^(machines|github)$")


@router.put("/routing")
async def set_routing(request: Request, body: RoutingRequest) -> dict[str, Any]:
    """*Use my machines*: set the repository variable to the labels the
    owner's runners for it share. *Use GitHub*: delete the variable, so the
    workflows fall back to GitHub's machines."""
    gh = _github(request)
    try:
        repo = check_repo(body.repo)
        if body.use == "github":
            changed = await gh.delete_variable(repo, body.variable)
            value = None
        else:
            listing = await _service(request).list_machines()
            runners = [r for m in listing["machines"] for r in m["runners"] if r.get("repo") == repo]
            labels = _shared_labels(runners)
            if not labels:
                raise HTTPException(status_code=409, detail=f"No machine has a runner for {repo} yet — add one first, then switch.")
            import json  # noqa: PLC0415

            value = json.dumps(labels)
            await gh.set_variable(repo, body.variable, value)
            changed = True
    except GitHubError as exc:
        raise _gh_error(exc) from exc
    where = "the owner's machines" if body.use == "machines" else "GitHub"
    _activity(request, "machine_repo_routing_changed", f"User switched {repo} to run on {where}",
              {"repo": repo, "variable": body.variable, "use": body.use, "value": value, "changed": changed}, "high")
    return {"repo": repo, "variable": body.variable, "use": body.use, "value": value, "changed": changed}


# ── machine channel ─────────────────────────────────────────────────
# The handlers live in machines/agent_api.py, shared with the connection the
# hub opens to a nearby machine (machines/channel.py), so both transports
# answer every call the same way.
async def _caller(request: Request) -> tuple[MachineService, str]:
    """The machine's token → its token id. Verified here, not by the gate:
    over loopback the gate asks for nothing, and a machine on the hub's own
    computer must still be told apart."""
    access = getattr(request.app.state, "access", None)
    if access is not None and _plain_http_from_afar(request):
        raise HTTPException(status_code=403, detail=_HTTPS_NEEDED)
    raw = access.bearer_from(request.headers) if access is not None else ""
    try:
        token_id = await _agent_api.token_id_for(access, raw)
    except _agent_api.AgentApiError as exc:
        raise HTTPException(status_code=exc.status, detail=exc.detail) from None
    return _service(request), token_id


_HTTPS_NEEDED = (
    "Machines on other computers connect over HTTPS only: their jobs are commands, so neither the token "
    "nor the jobs may cross the network in the clear. Set up HTTPS for other devices on this AgntSpace "
    "(Settings → Security → Remote access → HTTPS names) and join the machine with a new code."
)


def _plain_http_from_afar(request: Request) -> bool:
    """A machine channel call from another computer over plain HTTP. Judged on
    the transport the server saw (``scope["scheme"]``; a trusted proxy's
    X-Forwarded-Proto is already applied by uvicorn), never a client header."""
    from agntspace.infra.bind import is_loopback_host  # noqa: PLC0415

    peer = request.client.host if request.client else ""
    access = getattr(request.app.state, "access", None)
    behind_proxy = bool(getattr(access, "trust_proxy", False))
    if not behind_proxy and is_loopback_host(peer):
        return False
    return request.url.scheme not in ("https", "wss")


async def _call(request: Request, path: str, body: Any) -> dict[str, Any]:
    svc, token_id = await _caller(request)
    try:
        return await _agent_api.handle(svc, token_id, path, body.model_dump())
    except _agent_api.AgentApiError as exc:
        raise HTTPException(status_code=exc.status, detail=exc.detail) from None


@agent_router.post("/hello")  # ui-exempt:agent-only — called by the machine agent on another computer, never a person
async def agent_hello(request: Request, body: HelloRequest) -> dict[str, Any]:
    return await _call(request, "hello", body)


@agent_router.post("/poll")  # ui-exempt:agent-only — the machine agent's long-poll for work
async def agent_poll(request: Request, body: PollRequest) -> dict[str, Any]:
    return await _call(request, "poll", body)


@agent_router.post("/jobs/{job_id}/output")  # ui-exempt:agent-only — the machine agent streaming a job's output
async def agent_output(request: Request, job_id: str, body: OutputRequest) -> dict[str, Any]:
    return await _call(request, f"jobs/{job_id}/output", body)


@agent_router.post("/jobs/{job_id}/finish")  # ui-exempt:agent-only — the machine agent reporting a job's end
async def agent_finish(request: Request, job_id: str, body: FinishRequest) -> dict[str, Any]:
    return await _call(request, f"jobs/{job_id}/finish", body)


# ── this computer as a machine (2026-11-18) ─────────────────────────
# The machine side of joining, from the app instead of a terminal: offer this
# computer to a hub nearby, allow or refuse its request after comparing the
# code, join with a pasted link, and leave. The engine is
# ``machines/this_machine.py``; it logs its own activity rows (the background
# join completes after the request that started it), so each route marks the
# request as recorded.
self_router = APIRouter(prefix="/this-machine", tags=["machines"])


def _this_machine(request: Request):  # noqa: ANN202
    from agntspace.machines.this_machine import ThisMachine

    current = getattr(request.app.state, "this_machine", None)
    if current is None:
        activity = getattr(request.app.state, "activity_logger", None)

        def record(action: str, summary: str, details: dict[str, Any], importance: str) -> None:
            if activity is None:
                return
            try:
                activity.log(category="user", action=action, summary=summary, details=details, importance=importance)
            except Exception:  # noqa: BLE001
                log.debug("this-machine activity event failed", exc_info=True)

        current = ThisMachine(record=record)
        request.app.state.this_machine = current
    return current


def _self_error(exc: Exception) -> HTTPException:
    from agntspace.machines.this_machine import ThisMachineError

    if isinstance(exc, ThisMachineError):
        status = {"already_joined": 409, "not_joined": 409, "offer_unavailable": 409, "no_request": 404,
                  "no_link": 422, "insecure_hub": 422}.get(exc.code, 400)
        return HTTPException(status_code=status, detail={"error": exc.code, "message": str(exc)})
    raise exc


@self_router.get("")
async def this_machine_state(request: Request) -> dict[str, Any]:
    return await _this_machine(request).state()


class OfferRequest(BaseModel):
    name: str = Field("", max_length=60)
    minutes: int = Field(10, ge=1, le=30)


@self_router.post("/offer")
async def this_machine_offer(request: Request, body: OfferRequest) -> dict[str, Any]:
    try:
        state = await _this_machine(request).start_offer(name=body.name, minutes=body.minutes)
    except Exception as exc:  # noqa: BLE001
        raise _self_error(exc) from None
    request.state.activity_recorded = True
    return state


@self_router.delete("/offer")
async def this_machine_stop_offer(request: Request) -> dict[str, Any]:
    state = await _this_machine(request).stop_offer()
    request.state.activity_recorded = True
    return state


class DecideRequest(BaseModel):
    allow: bool


@self_router.post("/offer/{pairing_id}/decide")
async def this_machine_decide(request: Request, pairing_id: str, body: DecideRequest) -> dict[str, Any]:
    try:
        state = await _this_machine(request).decide(pairing_id, allow=body.allow)
    except Exception as exc:  # noqa: BLE001
        raise _self_error(exc) from None
    request.state.activity_recorded = True
    return state


class SelfJoinRequest(BaseModel):
    link: str = Field(..., min_length=1, max_length=2000)
    name: str = Field("", max_length=60)


@self_router.post("/join")
async def this_machine_join(request: Request, body: SelfJoinRequest) -> dict[str, Any]:
    try:
        state = await _this_machine(request).join_link(body.link, name=body.name)
    except Exception as exc:  # noqa: BLE001
        raise _self_error(exc) from None
    request.state.activity_recorded = True
    return state


class OwnHubJoinRequest(BaseModel):
    name: str = Field("", max_length=60)


@self_router.post("/join-own-hub")
async def this_machine_join_own_hub(request: Request, body: OwnHubJoinRequest) -> dict[str, Any]:
    """One click: this computer becomes a machine of the AgntSpace serving
    this page. The code is minted and redeemed here over loopback plain HTTP
    (allowed only for loopback), so it works on a hub that listens only on
    this computer and nothing has to be copied. Before this, the only way was
    "Add machine" → copy the link → paste it under This computer, and the
    link named the computer's network name, which a loopback-only hub does
    not answer on."""
    access = getattr(request.app.state, "access", None)
    if access is None or access.pairings is None:
        raise HTTPException(status_code=503, detail="Device pairing is not available on this AgntSpace.")
    machine = _this_machine(request)
    if machine.joined():
        raise HTTPException(status_code=409, detail={
            "error": "already_joined",
            "message": "This computer is already a machine of an AgntSpace. Leave that one first.",
        })
    settings = getattr(request.app.state, "settings", None)
    port = int(getattr(settings, "port", 8000) or 8000)
    _row, code = await access.create_pairing(scope="machine", label=body.name or "this computer", created_by="this-computer")
    try:
        state = await machine.join_link(f"http://127.0.0.1:{port}/pair#{code}", name=body.name, own_hub=True)
    except Exception as exc:  # noqa: BLE001
        raise _self_error(exc) from None
    request.state.activity_recorded = True
    return state


async def _forget_own_machine(request: Request, hub_url: str, token: str) -> None:
    """Leaving the AgntSpace serving this page: this hub is the other side,
    so the machine record goes and its token is revoked here too. Otherwise
    the page kept an offline card for a computer that had left, and the
    message said to remove it "on the hub", which is this page."""
    from urllib.parse import urlsplit  # noqa: PLC0415

    settings = getattr(request.app.state, "settings", None)
    parts = urlsplit(hub_url)
    if not (_is_loopback_host(parts.hostname or "") and parts.port == int(getattr(settings, "port", 8000) or 8000)):
        return
    access = getattr(request.app.state, "access", None)
    svc = getattr(request.app.state, "machine_service", None)
    if access is None or svc is None or not token:
        return
    try:
        verified = await access.tokens.verify(token)
        machine = await svc.machine_for_token(verified.token_id) if verified else None
        if machine is not None:
            await svc.remove(machine["id"])
            await access.tokens.revoke(machine["token_id"])
    except Exception:  # noqa: BLE001 — leaving must not fail over the hub's bookkeeping
        log.warning("could not forget this computer's machine record", exc_info=True)


@self_router.post("/leave")
async def this_machine_leave(request: Request) -> dict[str, Any]:
    machine = _this_machine(request)
    joined = machine.joined_hub()
    try:
        state = await machine.leave()
    except Exception as exc:  # noqa: BLE001
        raise _self_error(exc) from None
    if joined is not None:
        await _forget_own_machine(request, *joined)
    request.state.activity_recorded = True
    return state
