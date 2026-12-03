"""Deploy DSPy modules through the Cmpnd platform.

The deploy flow:
1. Package the module into a source ZIP
2. POST to the server to create a deployment (returns an upload slot on serve)
3. PUT the ZIP to that slot as the raw body
4. Poll until the parser finishes (status becomes "ready" or "failed")
5. Return the deployment_id
"""

import dataclasses
import io
import json
import logging
import sys
import time
import zipfile
from collections.abc import Callable
from typing import Any

import httpx

from . import (
    _http,
    authored,
    configuration,
    credentials,
    deployment_metadata,
    execution,
    field_types,
    helpers,
    identity,
    kernel_lines,
    lm_configuration,
    lm_settings,
    mcp_servers,
    models,
    packaging,
    programs,
    retry,
)

logger = logging.getLogger(__name__)

# httpx applies a timeout per request *phase*, not cumulatively, so each of these
# bounds one phase of one attempt.
#
# Connect is held short on every call: a connection that was never established is
# the one failure the create POST may safely re-send (below), so reaching that
# verdict quickly is worth more than waiting out a slow connect.
_CONNECT_TIMEOUT_SECONDS = 5.0

# The read budget for the steps a re-send is safe on. Short on purpose — for a
# call we can simply repeat, a blip is better noticed and ridden through than
# waited out.
_TIMEOUT_SECONDS = 30.0

# The create POST gets its own, longer, read budget because it is the one step
# that cannot be retried out of a slow answer: a read timeout there may mean the
# deployment was created and only the answer was lost, so waiting is the only
# tolerance available to it. A server under load can legitimately take longer to
# answer than the budget the repeatable steps run on, and a deploy aborted at
# that line was progressing fine.
_CREATE_TIMEOUT_SECONDS = 120.0

# The source upload's read budget. Serve answers the upload only once a worker has
# loaded the deployment's kernel, and waits up to 3 minutes for that
# (deploymentsapi.kernelLoadWaitMax), as a worker can take over a minute to fetch and
# compile a kernel it has not run before. A shorter budget abandons the upload while
# serve is still waiting, so the re-send starts the wait over instead of riding it out.
_UPLOAD_TIMEOUT_SECONDS = 210.0

# How long the readiness poll waits between status reads.
_POLL_INTERVAL_SECONDS = 2.0

# The deploy metadata blob is a free-form JSON object committed with
# the deployment record (the checkpoint/cursor that produced the program). Cap
# its size — a checkpoint/cursor is a pointer, not a payload. Mirrors serve's
# maxMetadataBytes so the call-site error matches the server's 413.
_MAX_DEPLOY_METADATA_BYTES = 64 * 1024


def _prepare_deploy_metadata(metadata: Any) -> dict[str, Any]:
    """Validate the deploy metadata blob and return it in storable form.

    Raises at the call site on a bad value so the user sees a clear message
    instead of a server 422/413. Validation and scrubbing are one step on
    purpose: the returned blob lands in a jsonb column, so a caller that
    validated without scrubbing would still be able to ship a payload the
    column must reject.

    The size cap is measured on the value as given — scrubbing only ever
    shortens it, so the check stays the conservative one the server's own
    limit is stated against.
    """
    if not isinstance(metadata, dict):
        raise TypeError(f"deploy(metadata=...) must be a dict, got {type(metadata).__name__}")
    if not all(isinstance(k, str) for k in metadata):
        raise TypeError("deploy(metadata=...) keys must be strings")
    try:
        encoded = json.dumps(metadata)
    except (TypeError, ValueError) as exc:
        raise TypeError(f"deploy(metadata=...) must be JSON-serializable: {exc}") from exc
    if len(encoded.encode("utf-8")) > _MAX_DEPLOY_METADATA_BYTES:
        raise ValueError(f"deploy(metadata=...) exceeds the {_MAX_DEPLOY_METADATA_BYTES}-byte limit")
    return models._safe_serialize(metadata)


def _raise_http_error(response: httpx.Response, action: str) -> None:
    """Convert an HTTP error response into an actionable RuntimeError.

    Replaces ``response.raise_for_status()`` so callers see a useful
    message instead of a raw httpx traceback. 5xx says the platform
    failed and points a self-hosting operator at its logs; 4xx surfaces the response
    body so e.g. ``{"error": "Invalid 'since' timestamp"}`` round-trips
    to the terminal.
    """
    if response.is_success:
        return
    body = (response.text or "").strip()[:400]
    if response.status_code >= 500:
        msg = f"Failed to {action}: server error {response.status_code}"
        if body:
            msg += f"\n  Body: {body}"
        msg += (
            "\n  The cmpnd platform failed to handle this request. "
            "If you run this cmpnd instance yourself, its logs hold the cause."
        )
    else:
        msg = f"Failed to {action}: HTTP {response.status_code}"
        refusal = _refusal_message(response)
        if refusal:
            msg += f"\n  {refusal}"
        elif body:
            msg += f"\n  Body: {body}"
    raise RuntimeError(msg)


def _refusal_message(response: httpx.Response) -> str | None:
    """The message of serve's error envelope, whole, or None for a body that is not one."""
    try:
        answer = response.json()
    except ValueError:
        return None
    message = answer.get("error") if isinstance(answer, dict) else None
    return message if isinstance(message, str) and message else None


def from_candidate_body(value: str) -> dict[str, str]:
    """The create body's ``from_candidate`` for ``op_RUN/ca_CANDIDATE``.

    The value names one candidate. A bare run id is refused, because the deploy runs the
    candidate the user copied, which may not be the run's best.

    Raises:
        ValueError: ``value`` is not ``op_RUN/ca_CANDIDATE``.
    """
    run_id, slash, candidate_id = value.strip().partition("/")
    if not slash or not run_id.startswith("op_") or not candidate_id.startswith("ca_") or "/" in candidate_id:
        raise ValueError(
            f"from_candidate {value!r} names no candidate: write op_RUN/ca_CANDIDATE, as "
            "`cmpnd optimizations candidates op_RUN` lists them"
        )
    return {"run_id": run_id, "candidate_id": candidate_id}


def _repeatable_answer(response: httpx.Response) -> bool:
    """Whether a call that is safe to repeat should simply ask again.

    Wider than the platform's ``retryable`` contract (``cmpnd.retry``) on
    purpose. That contract exists so a client can decide about re-sending a
    *write* it has no other way to reason about; a call that can be repeated
    with no consequence needs no such permission from the server, so the whole
    5xx class counts here — including a bare 500, which the contract leaves
    alone precisely because it cannot tell whether the work landed.
    """
    return response.status_code >= 500


def _wait_before_retry(tally: retry.TransientTally, response: httpx.Response | None) -> bool:
    """Wait out the backoff, or report that the budget is spent."""
    now = time.time()
    if tally.exhausted(now):
        return False
    time.sleep(retry.delay_for(tally.count - 1, response))
    return True


def _send_retrying(
    send: Callable[[], httpx.Response],
    action: str,
    *,
    may_resend_with_no_answer: Callable[[BaseException], bool],
    may_resend_after_answer: Callable[[httpx.Response], bool],
) -> httpx.Response:
    """Run one deploy call, riding through the failures the caller says it may.

    Returns the first answer that is not worth re-sending — successful or not,
    so the caller still reads the status itself through ``_raise_http_error``.
    Backoff, budget and ``Retry-After`` handling are the shared policy in
    ``cmpnd.retry``.

    The two predicates are separate because the two failure modes carry
    different information: an answer says the server acted, while no answer at
    all leaves that unknowable, and a call whose re-send would mint a duplicate
    can only tolerate the subset that rules the first attempt out.

    Tolerating is never silent: a survived blip warns, and so does a budget that
    ran out. An exhausted budget still hands back the last answer rather than
    raising over it, so a deploy that ultimately fails on a server error reads
    exactly as it would have without any retrying — what it endured on the way
    is on the record, not in place of the error the caller has to act on. Only a
    failure with no answer at all has nothing to hand back, and raises here.
    """
    tally = retry.TransientTally()
    while True:
        try:
            response = send()
        except httpx.RequestError as exc:
            if not may_resend_with_no_answer(exc):
                raise RuntimeError(
                    f"Failed to {action}: no answer from the server ({type(exc).__name__}: {exc})."
                    "\n  Not re-sent: with no answer it is unknowable whether the request was acted on."
                ) from exc
            tally.record(type(exc).__name__, at=time.time(), sample=str(exc))
            if not _wait_before_retry(tally, None):
                raise RuntimeError(
                    f"Failed to {action}: gave up after {tally.describe(time.time())}. Last: {exc}"
                ) from exc
            continue

        if response.is_success or not may_resend_after_answer(response):
            if tally.count:
                logger.warning("deploy: rode through %s to %s", tally.describe(time.time()), action)
            return response

        tally.record(str(response.status_code), at=time.time(), sample=response.text)
        if not _wait_before_retry(tally, response):
            logger.warning("deploy: gave up after %s trying to %s", tally.describe(time.time()), action)
            return response


class DeployFailed(RuntimeError):
    """Raised when a deployment transitions to ``status=failed``.

    Carries the structured failure detail the server persists when the parser
    writes a failure marker. ``failure_phase`` is one of a closed set of
    pipeline-stage names (e.g. ``unpack_zip``, ``signature_extraction``,
    ``lm_load``); ``failure_reason`` is a constant template synthesized
    from the phase (e.g. ``"Parser failed during 'unpack_zip'"``).

    The wire payload is intentionally phase-only by design — exception
    messages and tracebacks stay in the deploy stack's CloudWatch logs
    and do not cross the (currently unauthenticated) executor status
    endpoint, so user code and PII cannot leak to anyone who guesses a
    deployment id. For full diagnostic detail, the operator reads the
    parser Lambda's CloudWatch group.

    Both fields are ``None`` when the server didn't return structured
    detail (older deployments or older server versions).

    Subclasses ``RuntimeError`` so existing ``except RuntimeError`` callers
    keep working.
    """

    def __init__(
        self,
        deployment_id: str,
        failure_reason: str | None = None,
        failure_phase: str | None = None,
    ) -> None:
        self.deployment_id = deployment_id
        self.failure_reason = failure_reason
        self.failure_phase = failure_phase

        if failure_reason and failure_phase:
            msg = f"Deployment {deployment_id} failed in phase '{failure_phase}': {failure_reason}"
        elif failure_reason:
            msg = f"Deployment {deployment_id} failed: {failure_reason}"
        else:
            msg = (
                f"Deployment {deployment_id} failed (no structured reason returned by the server). "
                f"Check `cmpnd inspect {deployment_id}` for raw status."
            )
        super().__init__(msg)


# --------------------------------------------------------------------------
# Resolving a program's MCP tool references against the org's registry
# --------------------------------------------------------------------------
#
# A deploy makes one extra round trip when — and only when — the program declares an
# MCP-backed tool, and the round trip is the point rather than a cost to be optimized
# away. The SDK holds the tool's RAW schema, out of the live session `cmpnd.mcp_tools`
# listed the server on. The PINNED, reduced schema lives in the org's tool-server
# registry, and that is the document every call downstream is validated against. Reading
# it here is what lets the bundle pin the same document the platform will enforce, and it
# turns a runtime failure — a deployed program naming a tool nobody agreed to — into a
# refusal at the terminal somebody is sitting at.
#
# serve refuses an unresolvable reference authoritatively too, on the create call below.
# The two refusals here are the earlier and friendlier ones and say nothing serve would
# contradict: they are about what the registry does not hold, never about what it permits.

_TOOL_SERVERS_ROOT = "/api/v1/org/tool-servers"


def _mcp_tool_references(module) -> list[Any]:
    """Every MCP reference the program's tools carry, deduplicated, in a stable order."""
    references: list[Any] = []
    seen: set[tuple[str, str]] = set()
    for tool in packaging.declared_module_tools(module).values():
        reference = mcp_servers.mcp_tool_reference(tool)
        if reference is None:
            continue
        key = (reference.server_url, reference.tool_name)
        if key in seen:
            continue
        seen.add(key)
        references.append(reference)
    return references


def _server_identity(url: str) -> str:
    """A tool server's URL in the one form two spellings of it compare equal in.

    ONE trailing slash is removed and nothing else is, which is exactly what serve does
    to the same URL before it resolves the same reference authoritatively. Matching it
    rather than improving on it is the whole requirement: a normalization of our own
    would produce a local refusal serve then contradicts, or a local pass serve then
    refuses. Beyond that, a tool server's identity IS its credential-free URL, and
    everything the platform keys off it — the org's named credentials, the allow-list,
    telling "same server, different key" from "different server" — depends on two URLs
    being the same URL only when they really are.
    """
    return url.removesuffix("/")


def _resolve_mcp_tool_references(client: httpx.Client, config, references: list[Any]) -> dict[tuple[str, str], Any]:
    """Read the registry's pinned entry for each reference, or refuse naming the fix."""
    headers = {"X-API-Key": config.api_key}

    listing = _send_retrying(
        lambda: client.get(f"{config.endpoint}{_TOOL_SERVERS_ROOT}", headers=headers),
        "list tool servers",
        may_resend_with_no_answer=lambda _: True,
        may_resend_after_answer=_repeatable_answer,
    )
    _raise_http_error(listing, "list tool servers")
    servers = {
        _server_identity(str(server.get("url", ""))): server
        for server in (listing.json() or {}).get("tool_servers") or []
    }

    pinned: dict[tuple[str, str], Any] = {}
    read: dict[str, dict[str, Any]] = {}
    for reference in references:
        server = servers.get(_server_identity(reference.server_url))
        if server is None:
            raise ValueError(
                f"the MCP server {reference.server_url} is not registered to your organization, so the "
                f"tool {reference.tool_name!r} cannot be resolved. A deployed program reaches a tool "
                "server through the platform, which holds the credential and the schema each call is "
                "checked against, so the server has to be registered before a program naming it can "
                f"deploy:\n    cmpnd tool-servers create --url {reference.server_url} --credential <name>"
            )
        registered_credential = str(server.get("credential_name") or "")
        if reference.credential_name is not None and reference.credential_name != registered_credential:
            raise ValueError(
                f"this program names the MCP credential {reference.credential_name!r} for "
                f"{reference.server_url}, but the organization registered that server with "
                f"{registered_credential!r}. Re-register the server with the intended credential or "
                "pass the registered credential_name to cmpnd.mcp_tools."
            )
        server_id = str(server.get("id", ""))
        if server_id not in read:
            # Read once per server rather than once per tool: a program naming six tools
            # on one server is the ordinary case, and the answer carries all of them.
            answer = _send_retrying(
                lambda: client.get(f"{config.endpoint}{_TOOL_SERVERS_ROOT}/{server_id}", headers=headers),
                "read a tool server",
                may_resend_with_no_answer=lambda _: True,
                may_resend_after_answer=_repeatable_answer,
            )
            _raise_http_error(answer, "read a tool server")
            read[server_id] = {str(tool.get("name", "")): tool for tool in (answer.json() or {}).get("tools") or []}

        tool = read[server_id].get(reference.tool_name)
        if tool is None:
            raise ValueError(
                f"your organization's registry holds no tool named {reference.tool_name!r} on "
                f"{reference.server_url}, so this deploy cannot pin the schema its calls would be "
                "validated against. Read what the registry does hold with "
                f"`cmpnd tool-servers show {server_id} --text`, and if the server has grown the tool since it "
                f"was registered, `cmpnd tool-servers refresh {server_id}` re-reads its listing."
            )
        pinned[(reference.server_url, reference.tool_name)] = mcp_servers.PinnedTool(
            server_url=reference.server_url,
            tool_name=reference.tool_name,
            schema_hash=str(tool.get("schema_hash") or ""),
            input_schema=mcp_servers.registry_schema(tool),
            description=str(tool.get("description") or ""),
        )
    return pinned


MISSING_PROGRAM_ID = (
    "this server requires a program name: give one after the source, as in `cmpnd deploy SOURCE PROGRAM_NAME`, or "
    "deploy a cmpnd.Program(PROGRAM_NAME, module=..., lm=...) with cmpnd.Client().deploy_program()."
)

# The error serve answers, with a 400, to a create that names no program. A serve
# from before program ids accepts the create instead. serve pins this prefix in
# deploymentsapi.missingProgramIDError.
_SERVE_MISSING_PROGRAM_ID = "program_id is required"


def declared_program_id(explicit: str | None, config: configuration.Config) -> str | None:
    """The program a deployment with no program name is created under.

    That is the explicit id, else the config's, which only ``CMPND_PROGRAM_ID`` sets,
    as a worker does for the kernel. The id is checked for shape before anything is
    packaged or sent. serve decides whether a deployment needs an id, so a missing one
    is not refused here.
    """
    chosen = explicit if explicit is not None else config.program_id
    return identity.validate_program_id(chosen) if chosen is not None else None


def program_for(program_id: str | None, program_name: str | None, config: configuration.Config) -> str | None:
    """The program a deployment is created under, when the caller may name it by name or id.

    A name wins over an explicit id or the config's, and the SDK warns that the id is
    not used. The name resolves to its program id with ``PUT``, which makes the program
    the first time the organization uses the name. On a server with no program names,
    the deployment goes without an id, and the SDK warns.
    """
    if program_name is None:
        return declared_program_id(program_id, config)
    programs.validate_program_name(program_name)
    unused = program_id if program_id is not None else config.program_id
    if unused is not None:
        logger.warning("cmpnd: the deploy uses program name %r, and program id %s is not used.", program_name, unused)
    return _program_by_name(program_name, config)


def _program_by_name(name: str, config: configuration.Config) -> str | None:
    """The program id serve gives ``name``, or None when the server has no program names."""
    answer = programs.send_resolve(_http.ApiClient(config.api_key, config.endpoint), name)
    if answer is None:
        logger.warning(
            "cmpnd: program name %r is not used: the server has no program names, so the deploy has no program id.",
            name,
        )
        return None
    return answer["program_id"]


def program_module(program: Any) -> Any:
    """The module a program deploys: the module inside it, and inside each program it holds.

    A program that overrides ``forward`` runs its own code around its module, and
    packaging cannot rebuild that code yet, so it is refused.
    """
    from . import named_programs

    module = program
    while isinstance(module, named_programs.Program):
        if named_programs.runs_itself(module):
            raise ValueError(
                f"{type(module).__name__} overrides forward, and deploying a cmpnd.Program that runs its own "
                "code is not supported yet. Move that code into a dspy.Module, and deploy a cmpnd.Program "
                "that holds it."
            )
        module = module.module
    return module


def _refused_for_missing_program_id(response: httpx.Response, deploy_body: dict[str, Any]) -> bool:
    """Whether serve refused a create that named no program because it needs one."""
    if response.status_code != 400 or "program_id" in deploy_body:
        return False
    try:
        error = response.json().get("error")
    except (ValueError, AttributeError):
        return False
    return isinstance(error, str) and error.startswith(_SERVE_MISSING_PROGRAM_ID)


def deploy_program(
    program: Any,
    config: configuration.Config,
    *,
    metric: Any = None,
    timeout: float = 300,
    metadata: Any = None,
    credential_name: str | None = None,
    kernel_line: kernel_lines.KernelLine | None = None,
    lm_overrides: lm_settings.LMOverrides | None = None,
    from_candidate: str | None = None,
) -> execution.DeployedProgram:
    """Deploy a ``cmpnd.Program`` on the account and endpoint in ``config``.

    ``cmpnd.Client.deploy_program`` calls this with its own config, and documents the
    arguments. A program that runs its own code is refused before its name resolves.
    ``credential_name`` is the credential the program's model spends, and without one
    the organization's default is spent.
    """
    program_module(program)
    check_kernel_line(kernel_line)
    check_lm_overrides(lm_overrides)
    candidate = from_candidate_body(from_candidate) if from_candidate is not None else None
    return deploy_program_under(
        program,
        program_for(None, program.name, config),
        config,
        metric,
        timeout,
        metadata,
        credential_name=credential_name,
        kernel_line=kernel_line,
        lm_overrides=lm_overrides,
        from_candidate=candidate,
    )


def program_lm_context(program: Any) -> Any:
    """A context that applies ``program``'s LM the same way the program applies it when it runs.

    Inside it, a nested program's LM is not used, and a predictor's own LM is.
    """
    import dspy

    from . import named_programs

    return dspy.context(lm=program.lm, **{named_programs.PROGRAM_LM_SETTING: program.lm})


def deploy_program_under(
    program: Any,
    program_id: str | None,
    config: configuration.Config,
    metric: Any = None,
    timeout: float = 300,
    metadata: Any = None,
    *,
    credential_name: str | None = None,
    kernel_line: kernel_lines.KernelLine | None = None,
    lm_overrides: lm_settings.LMOverrides | None = None,
    from_candidate: dict[str, str] | None = None,
) -> execution.DeployedProgram:
    """Deploy a ``cmpnd.Program``'s module on its LM, under a program id the caller already chose."""
    inner = program_module(program)
    with program_lm_context(program):
        return deploy_module_under(
            inner,
            metric,
            timeout,
            metadata,
            program_id,
            config,
            credential_name=credential_name,
            kernel_line=kernel_line,
            lm_overrides=lm_overrides,
            from_candidate=from_candidate,
        )


def deploy_module_under(
    module: Any,
    metric: Any,
    timeout: float,
    metadata: Any,
    program: str | None,
    config: configuration.Config,
    *,
    credential_name: str | None = None,
    kernel_line: kernel_lines.KernelLine | None = None,
    lm_overrides: lm_settings.LMOverrides | None = None,
    from_candidate: dict[str, str] | None = None,
) -> execution.DeployedProgram:
    """Package and deploy a live module under ``program``, which the caller already chose.

    ``credential_name`` is the run's credential, which the program's model spends
    unless the organization's default should. ``kernel_line`` is the DSPy line the new
    version runs on. Without one the platform chooses, as ``deploy_bundle`` says.
    ``lm_overrides`` travel as ``lm_overrides``, beside the ``lm`` read from the module.
    ``from_candidate`` is the optimization candidate the module runs, as
    :func:`from_candidate_body` reads it.
    """
    check_lm_overrides(lm_overrides)
    # Resolve the program's MCP tool references against the org's registry, before
    # anything is packaged and before a deployment row exists. A program with no MCP
    # tools asks the registry nothing.
    # Validate declarations before contacting the registry or creating a deployment.
    references = _mcp_tool_references(module)
    pinned_mcp_tools: dict[tuple[str, str], Any] = {}
    if references:
        with _http.new_client(timeout=httpx.Timeout(_TIMEOUT_SECONDS, connect=_CONNECT_TIMEOUT_SECONDS)) as client:
            pinned_mcp_tools = _resolve_mcp_tool_references(client, config, references)

    # Package the module
    zip_bytes = packaging.generate_source_zip(module, metric, mcp_tools=pinned_mcp_tools)

    # The deployment names its program by id alone; the signature only describes it.
    sig = packaging._get_module_signature(module)

    deploy_body: dict[str, Any] = {
        # Declare the ZIP's exact length so the server can reject an oversized
        # deploy before the upload.
        "declared_content_length": len(zip_bytes),
    }
    # Left off when undeclared, so a serve from before program ids reads the body it
    # always read and a newer serve answers with its own refusal.
    if program is not None:
        deploy_body["program_id"] = program
    # Carry the caller's metadata blob (validated and made jsonb-storable at the
    # call site) as a reserved top-level body key, committed with the deployment
    # record server-side.
    if metadata is not None:
        deploy_body["metadata"] = _prepare_deploy_metadata(metadata)
    # Declare each MCP-backed tool the bundle carries. serve resolves this
    # authoritatively — it refuses a deploy naming a tool that is not registered or not
    # allow-listed — and forwards each `parameters` list to the worker, which binds a
    # positionally-called stub against it. The list is the same one the generated
    # program declares, because both come from `mcp_servers.synthesized_signature`.
    # Omitted entirely when the program has no MCP tools, so a serve that does not know
    # the field yet reads exactly the body it read before.
    if pinned_mcp_tools:
        deploy_body["tool_references"] = [
            {
                "server_url": pinned.server_url,
                "tool": pinned.tool_name,
                "schema_hash": pinned.schema_hash,
                "parameters": mcp_servers.synthesized_signature(pinned).parameter_names,
            }
            for pinned in pinned_mcp_tools.values()
        ]
    if sig is not None:
        deploy_body["signature_name"] = packaging._signature_to_string(sig)
        deploy_body["module_class"] = type(module).__name__
        deploy_body["input_fields"] = list(sig.input_fields.keys())
        deploy_body["output_fields"] = list(sig.output_fields.keys())
        described = field_types.describe_signature(sig)
        deploy_body["input_field_types"] = [field.annotation for field in described.inputs]
        deploy_body["output_field_types"] = [field.annotation for field in described.outputs]

    # The LM the packaged source names, a predictor's own LM else the context's, as the
    # binding the deployment spends: its model, protocol and sampling. No credential
    # travels with it. The platform spends only sealed credentials, and the generated
    # source carries no credential argument (helpers.SAFE_LM_KWARGS), so a key on the live
    # LM stays on this machine.
    lm = packaging._extract_lm_object(module)
    if lm is not None:
        if getattr(lm, "model", None):
            deploy_body["lm"] = lm_configuration.lm_binding(
                lm, "the program's LM", sampling_keys=lm_configuration.DEPLOYMENT_SAMPLING_KEYS
            )
        _say_key_not_sent(lm)
    if credential_name is not None:
        deploy_body["credential"] = credential_name
    if from_candidate is not None:
        deploy_body["from_candidate"] = from_candidate
    _name_kernel_line(deploy_body, kernel_line)
    _name_lm_overrides(deploy_body, lm_overrides)
    # The DSPy the package was written against, as its manifest states it. The platform
    # runs a program with no current version on the matching line, unless the deploy
    # names a line.
    deploy_body["dependency_versions"] = packaging.manifest_dependency_versions()

    return _deploy_prepared(zip_bytes, deploy_body, config, timeout)


def check_kernel_line(kernel_line: kernel_lines.KernelLine | None) -> None:
    """Refuse a ``kernel_line=`` that is not a ``KernelLine``, before a deploy sends anything."""
    if kernel_line is not None and not isinstance(kernel_line, kernel_lines.KernelLine):  # pyright: ignore[reportUnnecessaryIsInstance] -- untyped callers
        raise TypeError(  # pyright: ignore[reportUnreachable]
            "kernel_line= takes a cmpnd.kernel_lines.KernelLine from client.get_kernel_line(dspy=MINOR) "
            f"(got {type(kernel_line).__name__})"
        )


def check_lm_overrides(lm_overrides: lm_settings.LMOverrides | None) -> None:
    """Refuse an ``lm_overrides=`` that is not a ``cmpnd.LMOverrides``, before a deploy sends anything."""
    if lm_overrides is not None and not isinstance(lm_overrides, lm_settings.LMOverrides):  # pyright: ignore[reportUnnecessaryIsInstance] -- untyped callers
        raise TypeError(  # pyright: ignore[reportUnreachable]
            "lm_overrides= takes a cmpnd.LMOverrides, such as cmpnd.LMOverrides(reasoning_effort='high') "
            f"(got {type(lm_overrides).__name__})"
        )


def _name_lm_overrides(deploy_body: dict[str, Any], lm_overrides: lm_settings.LMOverrides | None) -> None:
    """Put the settings ``lm_overrides`` sets in ``deploy_body`` as ``lm_overrides``, when it sets any.

    The program's own LM stays in ``lm``: the deployment records what the code states and
    what the caller asked for over it as separate layers.
    """
    if lm_overrides:
        deploy_body["lm_overrides"] = lm_overrides.to_wire()


def _name_kernel_line(deploy_body: dict[str, Any], kernel_line: kernel_lines.KernelLine | None) -> None:
    """Name the DSPy line the new version runs on in ``deploy_body``, when the caller chose one."""
    check_kernel_line(kernel_line)
    if kernel_line is not None:
        deploy_body["kernel_line"] = kernel_line.id


# Deprecated program id input: the refusal of program_id= goes when the deprecated inputs are stripped out.
@identity.refuses_deprecated_program_id("deploy_bundle(program_id=)", "pass program_name=PROGRAM_NAME.")
def deploy_bundle(
    zip_bytes: bytes,
    facts: authored.ProgramFacts,
    timeout: float = 300,
    metadata: Any = None,
    *,
    program_name: str | None = None,
    config: configuration.Config,
    credential_name: str | None = None,
    provider: credentials.Provider | None = None,
    kernel_line: kernel_lines.KernelLine | None = None,
    dependency_versions: dict[str, str] | None = None,
    lm_overrides: lm_settings.LMOverrides | None = None,
    from_candidate: str | None = None,
) -> execution.DeployedProgram:
    """Upload a checked authored-source bundle on ``config``'s account, without packaging a live module.

    The CLI and the shell call this with their own key and endpoint. ``program_name``
    names the deployment's program, which the platform makes the first time your
    organization uses the name. The platform refuses a deployment without one, except
    a server without program names, such as self-host release 2026-001, which accepts it.

    ``provider`` is the provider the program's model spends, as
    ``cmpnd deploy --provider`` names it. Without one, the organization's default is
    spent. Serve refuses a name the organization does not hold, naming the nearest one.

    ``kernel_line`` is the DSPy line the new version runs on, as ``cmpnd deploy --dspy``
    looks it up (:func:`cmpnd.kernel_lines.for_dspy`). Without one the platform chooses:
    the line of the program's current version, else the line matching
    ``dependency_versions["dspy"]``, the versions the bundle's manifest states, else its
    default line.

    ``lm_overrides`` are the LM settings the deployment runs with over the program's own,
    as ``cmpnd deploy --lm-override`` names them.

    ``from_candidate`` is the optimization candidate the bundle runs, ``op_RUN/ca_CANDIDATE``,
    as ``cmpnd deploy --from-candidate`` names it. The platform records the run and the
    candidate on the deployment, and refuses the upload when an instruction the candidate
    names differs.
    """
    candidate = from_candidate_body(from_candidate) if from_candidate is not None else None
    if provider is not None:
        if credential_name is not None:
            raise TypeError("deploy_bundle takes provider= or credential_name=, not both. Pass only provider=.")
        credential_name = credentials.name_of(provider, "deploy_bundle(provider=)")
    check_kernel_line(kernel_line)
    check_lm_overrides(lm_overrides)
    return deploy_bundle_under(
        zip_bytes,
        facts,
        program_for(None, program_name, config),
        config=config,
        timeout=timeout,
        metadata=metadata,
        credential_name=credential_name,
        kernel_line=kernel_line,
        dependency_versions=dependency_versions,
        lm_overrides=lm_overrides,
        from_candidate=candidate,
    )


def deploy_bundle_under(
    zip_bytes: bytes,
    facts: authored.ProgramFacts,
    program: str | None,
    *,
    config: configuration.Config,
    timeout: float = 300,
    metadata: Any = None,
    credential_name: str | None = None,
    kernel_line: kernel_lines.KernelLine | None = None,
    dependency_versions: dict[str, str] | None = None,
    lm_overrides: lm_settings.LMOverrides | None = None,
    starts_run: bool = False,
    from_candidate: dict[str, str] | None = None,
) -> execution.DeployedProgram:
    """Upload a checked bundle under ``program``, which the caller already chose.

    None deploys without a program id, with no fallback to the config's.

    ``starts_run`` marks a deployment made only so an optimization run can start from
    it. The platform keeps it off the program's list of versions and gives it no tag.

    ``dependency_versions`` defaults to the versions the bundle's own manifest states,
    so the platform runs the program on the line matching the DSPy it was written
    against even when the caller hands over only the bundle.
    """
    check_lm_overrides(lm_overrides)
    deploy_body = facts.deploy_body()
    _name_kernel_line(deploy_body, kernel_line)
    _name_lm_overrides(deploy_body, lm_overrides)
    versions = dependency_versions or _stated_dependency_versions(zip_bytes)
    if versions:
        deploy_body["dependency_versions"] = dict(versions)
    if program is not None:
        deploy_body["program_id"] = program
    if credential_name is not None:
        deploy_body["credential"] = credential_name
    if from_candidate is not None:
        deploy_body["from_candidate"] = from_candidate
    deploy_body["source_format"] = "authored"
    deploy_body["declared_content_length"] = len(zip_bytes)
    if starts_run:
        deploy_body["cause"] = "run_start"
    if metadata is not None:
        deploy_body["metadata"] = _prepare_deploy_metadata(metadata)
    return _deploy_prepared(zip_bytes, deploy_body, config, timeout)


def _stated_dependency_versions(zip_bytes: bytes) -> dict[str, str]:
    """The versions a bundle's ``manifest.json`` states it was written against, or none."""
    try:
        with zipfile.ZipFile(io.BytesIO(zip_bytes)) as archive:
            manifest = json.loads(archive.read("manifest.json"))
    except (zipfile.BadZipFile, KeyError, ValueError):
        return {}
    stated = manifest.get("dependency_versions") if isinstance(manifest, dict) else None
    if not isinstance(stated, dict):
        return {}
    return {str(name): version for name, version in stated.items() if isinstance(version, str)}


def _deploy_prepared(
    zip_bytes: bytes,
    deploy_body: dict[str, Any],
    config: configuration.Config,
    timeout: float,
) -> execution.DeployedProgram:
    """Create, upload, and poll one fully prepared source bundle."""
    headers = {"X-API-Key": config.api_key, "Content-Type": "application/json"}

    with _http.new_client(timeout=httpx.Timeout(_TIMEOUT_SECONDS, connect=_CONNECT_TIMEOUT_SECONDS)) as client:
        created = _send_retrying(
            lambda: client.post(
                f"{config.endpoint}/api/v1/deployments",
                json=deploy_body,
                headers=headers,
                timeout=httpx.Timeout(_CREATE_TIMEOUT_SECONDS, connect=_CONNECT_TIMEOUT_SECONDS),
            ),
            "create deployment",
            may_resend_with_no_answer=retry.never_left_the_client,
            may_resend_after_answer=lambda _: False,
        )
        if _refused_for_missing_program_id(created, deploy_body):
            raise ValueError(MISSING_PROGRAM_ID)
        _raise_http_error(created, "create deployment")
        answer = created.json()
        deployment_id = answer["deployment_id"]
        source_format = deploy_body.get("source_format")
        if source_format and answer.get("source_format") != source_format:
            # The create POST is not reversible. Keep the row and refuse before the
            # source upload, which leaves an inspectable pending deployment instead of
            # sending authored bytes to a server that did not negotiate their format.
            raise RuntimeError(
                f"Deployment {deployment_id} was created, but the configured platform did not confirm "
                "authored source, so its source was not uploaded. The deployment remains pending. "
                "Retry after serve and its worker have released authored-source support."
            )
        from_candidate = deploy_body.get("from_candidate")
        if from_candidate and answer.get("from_candidate") != from_candidate:
            # Without the echo the platform ignored the statement, and the deployment would
            # record no run or candidate. Refuse before the upload, as for source_format.
            raise RuntimeError(
                f"Deployment {deployment_id} was created, but the configured platform did not record "
                f"candidate {from_candidate['candidate_id']} of {from_candidate['run_id']}, so its source "
                "was not uploaded. The deployment remains pending. Retry after the platform supports "
                "deploys from a candidate."
            )
        if from_candidate:
            print(
                f"deploy: runs candidate {from_candidate['candidate_id']} of optimization {from_candidate['run_id']}",
                file=sys.stderr,
            )
        for warning in answer.get("warnings") or []:
            logger.warning("deploy: %s", warning)
        kernel_lines.report_chosen_line(
            answer, "deploy", local_dspy=(deploy_body.get("dependency_versions") or {}).get("dspy")
        )
        upload_url = answer["upload_url"]
        upload_headers = {
            "Content-Type": "application/zip",
            **_http.upload_auth_headers(upload_url, config.endpoint, config.api_key),
        }
        uploaded = _send_retrying(
            lambda: client.put(
                upload_url,
                content=zip_bytes,
                headers=upload_headers,
                timeout=httpx.Timeout(_UPLOAD_TIMEOUT_SECONDS, connect=_CONNECT_TIMEOUT_SECONDS),
            ),
            "upload deployment ZIP",
            may_resend_with_no_answer=lambda _: True,
            may_resend_after_answer=_repeatable_answer,
        )
        _raise_http_error(uploaded, "upload deployment ZIP")
        return _await_ready(
            client,
            deployment_id,
            config,
            headers,
            timeout,
            report=_BindingReport("deploy", answer, named_credential="credential" in deploy_body),
        )


def redeploy(
    deployment_id: str,
    kernel_line: kernel_lines.KernelLine,
    config: configuration.Config,
    *,
    timeout: float = 300,
) -> execution.DeployedProgram:
    """Create a new version of ``deployment_id``'s program on ``kernel_line``, and wait for it.

    The platform copies the version's source and configuration and moves no tag, so
    callers keep running the version their tags point at until a tag moves to the new
    one. ``kernel_line`` comes from :func:`cmpnd.kernel_lines.for_dspy`.
    """
    if not isinstance(kernel_line, kernel_lines.KernelLine):  # pyright: ignore[reportUnnecessaryIsInstance] -- untyped callers
        raise TypeError(  # pyright: ignore[reportUnreachable]
            f"redeploy takes a cmpnd.kernel_lines.KernelLine (got {type(kernel_line).__name__}); "
            "look one up with client.get_kernel_line(dspy=MINOR)"
        )
    headers = {"X-API-Key": config.api_key, "Content-Type": "application/json"}
    with _http.new_client(timeout=httpx.Timeout(_TIMEOUT_SECONDS, connect=_CONNECT_TIMEOUT_SECONDS)) as client:
        created = _send_retrying(
            lambda: client.post(
                f"{config.endpoint}/api/v1/deployments/{deployment_id}/redeploy",
                json={"kernel_line": kernel_line.id},
                headers=headers,
                timeout=httpx.Timeout(_CREATE_TIMEOUT_SECONDS, connect=_CONNECT_TIMEOUT_SECONDS),
            ),
            "redeploy",
            may_resend_with_no_answer=retry.never_left_the_client,
            may_resend_after_answer=lambda _: False,
        )
        try:
            answer = created.json()
        except ValueError:
            answer = None
        if not isinstance(answer, dict) or not answer.get("deployment_id"):
            _raise_http_error(created, "redeploy")
            raise RuntimeError(f"redeploy: the platform answered no deployment id (HTTP {created.status_code})")
        new_id = answer["deployment_id"]
        for warning in answer.get("warnings") or []:
            logger.warning("redeploy: %s", warning)
        kernel_lines.report_chosen_line(answer, "redeploy", local_dspy=None)
        if not created.is_success:
            # The new version exists and its source did not reach the worker.
            report_bindings(answer, "redeploy", named_credential=False)
            raise DeployFailed(deployment_id=new_id, failure_reason=answer.get("error"), failure_phase="upload")
        return _await_ready(
            client, new_id, config, headers, timeout, report=_BindingReport("redeploy", answer, named_credential=False)
        )


@dataclasses.dataclass(frozen=True)
class _BindingReport:
    """What a deploy prints about its bindings once the deployment is ready.

    The ready deployment's answer names the wire the deployment's own kernel reported for
    each binding, and warns where the binding's credential does not serve it, so the lines
    print from that answer. ``created`` is the create answer, which prints instead when the
    ready answer carries no bindings.
    """

    what: str
    created: Any
    named_credential: bool

    def print(self, ready: dict[str, Any]) -> None:
        for warning in ready.get("warnings") or []:
            logger.warning("%s: %s", self.what, warning)
        answer = ready if ready.get("bindings") is not None else self.created
        report_bindings(answer, self.what, named_credential=self.named_credential)


def _await_ready(
    client: httpx.Client,
    deployment_id: str,
    config: configuration.Config,
    headers: dict[str, str],
    timeout: float,
    *,
    report: _BindingReport | None = None,
) -> execution.DeployedProgram:
    """Poll a created deployment until it is ready, and answer it; raise when it fails or times out.

    ``report`` prints the ready deployment's bindings and warnings.
    """
    deadline = time.time() + timeout
    tally = retry.TransientTally()
    reported = 0
    while True:
        now = time.time()
        if now >= deadline:
            message = f"Deployment {deployment_id} not ready after {timeout}s. Last status: polling."
            if tally.count:
                message += f" Rode through {tally.describe(now)}."
            raise TimeoutError(message)
        pause = min(_POLL_INTERVAL_SECONDS, deadline - now)
        time.sleep(pause)
        remaining = deadline - now - pause
        if remaining <= 0:
            continue
        try:
            response = client.get(
                f"{config.endpoint}/api/v1/deployments/{deployment_id}",
                headers=headers,
                timeout=httpx.Timeout(
                    min(_TIMEOUT_SECONDS, remaining),
                    connect=min(_CONNECT_TIMEOUT_SECONDS, remaining),
                ),
            )
        except httpx.RequestError as exc:
            tally.record(type(exc).__name__, at=time.time(), sample=str(exc))
            continue
        if not response.is_success and _repeatable_answer(response):
            tally.record(str(response.status_code), at=time.time(), sample=response.text)
            continue
        _raise_http_error(response, "poll deployment status")
        status = response.json()
        if tally.count > reported:
            logger.warning("deploy: rode through %s while polling deployment status", tally.describe(time.time()))
            reported = tally.count
        if status["status"] == "ready":
            if report is not None:
                report.print(status)
            signature = _read_deployment_signature(
                client,
                deployment_id,
                endpoint=config.endpoint,
                headers=headers,
                timeout=max(0.001, min(_TIMEOUT_SECONDS, remaining)),
            )
            interface = status.get("interface")
            return execution.DeployedProgram(
                deployment_id,
                endpoint=config.endpoint,
                deployment_signature=signature,
                interface=interface if isinstance(interface, dict) else None,
                lm_settings=_read_lm_settings(deployment_id, status.get("lm_settings")),
            )
        if status["status"] == "failed":
            raise DeployFailed(
                deployment_id=deployment_id,
                failure_reason=status.get("failure_reason"),
                failure_phase=status.get("failure_phase"),
            )


def _read_lm_settings(deployment_id: str, value: object) -> lm_settings.LMSettings | None:
    """The ready answer's ``lm_settings``, typed, or None when serve sent none or one this SDK cannot read.

    An unreadable answer is logged rather than raised: the deployment is ready either way.
    """
    if value is None:
        return None
    try:
        return lm_settings.LMSettings.from_wire(value)
    except lm_settings.LMSettingsError as exc:
        logger.warning("deploy: deployment %s is ready, and its lm_settings could not be read: %s", deployment_id, exc)
        return None


_BINDING_FIELDS = ("binding", "role", "protocol", "wire", "model", "credential", "api_base")


def report_bindings(answer: Any, what: str, *, named_credential: bool) -> None:
    """Print the credential each binding of a deploy or run spends, as serve resolved it.

    One line per binding, such as
    ``default-lm: responses openai/deepseek-4.1-flash → luna-exec (https://gw.lunaroute.com)``.
    The model is the one the program's import configured, so the line shows which model
    a deployment asks for and which credential pays. The protocol is the wire the
    deployment's kernel reported the binding runs on, where serve names one, and the
    protocol the binding declares otherwise. A serve that resolves credentials
    from the model's prefix answers no ``bindings``. Where the call named a credential,
    this warns that the server ignored it.
    """
    if not isinstance(answer, dict):
        return
    bindings = answer.get("bindings")
    if bindings is None:
        if named_credential:
            logger.warning(
                "%s: the server chose each model's provider by its model prefix and ignored the "
                "provider= on this call. Upgrade the cmpnd server to choose.",
                what,
            )
        return
    for entry in bindings if isinstance(bindings, list) else []:
        if isinstance(entry, dict):
            print(f"{what}: {binding_line(entry)}", file=sys.stderr)


def binding_line(entry: dict[str, Any]) -> str:
    """One ``bindings`` entry of a deploy or run response, as a line a person reads."""
    reflection = entry.get("role") == "reflection" or (entry.get("binding") == "reflection" and "role" not in entry)
    label = "reflection" if reflection else str(entry.get("binding") or "binding")
    credential = entry.get("credential")
    spends = f"→ {credential}" if credential else "→ no credential"
    if credential and entry.get("api_base"):
        spends += f" ({entry['api_base']})"
    protocol = entry.get("wire") or entry.get("protocol") or "chat_completions"
    line = f"{label}: {protocol} {entry.get('model') or '?'} {spends}"
    extra = {key: value for key, value in entry.items() if key not in _BINDING_FIELDS}
    if extra:
        line += " [" + ", ".join(f"{key}={value}" for key, value in sorted(extra.items())) + "]"
    return line


def _say_key_not_sent(lm: Any) -> None:
    """Say that a key on the live LM stayed on this machine, naming the field and never the value."""
    held = helpers.credential_fields(getattr(lm, "kwargs", None))
    if held:
        logger.warning(
            "deploy: the LM's %s was not sent. A hosted run spends a provider the organization sealed: "
            "pass provider=client.get_provider(NAME), or add one with "
            "`cmpnd providers add NAME --type PROVIDER`.",
            " and ".join(held),
        )


def _read_deployment_signature(
    client: httpx.Client,
    deployment_id: str,
    *,
    endpoint: str,
    headers: dict[str, str],
    timeout: float,
) -> deployment_metadata.DeploymentSignatureResponse | None:
    """Read optional result metadata without changing a successful deploy."""
    try:
        response = client.get(
            f"{endpoint}/api/v1/deployments/{deployment_id}/signature",
            headers=headers,
            timeout=httpx.Timeout(timeout, connect=min(_CONNECT_TIMEOUT_SECONDS, timeout)),
        )
    except httpx.RequestError as exc:
        logger.warning("deploy: could not read persisted metadata for %s: %s", deployment_id, exc)
        return None
    if not response.is_success:
        logger.warning(
            "deploy: persisted metadata unavailable for %s: HTTP %s",
            deployment_id,
            response.status_code,
        )
        return None
    try:
        decoded = deployment_metadata.DeploymentSignatureResponse.from_dict(response.json())
        if decoded.deployment_id != deployment_id:
            raise deployment_metadata.DeploymentMetadataError(
                f"response deployment_id {decoded.deployment_id!r} does not match {deployment_id!r}"
            )
        return decoded
    except (ValueError, TypeError) as exc:
        logger.warning("deploy: invalid persisted metadata for %s: %s", deployment_id, exc)
        return None
