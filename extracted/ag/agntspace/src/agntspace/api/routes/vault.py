"""Vault file read/write endpoints for the control panel."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel

from agntspace.infra.path_security import contract_action_for_vault_path

router = APIRouter(prefix="/vault", tags=["vault"])


class VaultFileResponse(BaseModel):
    path: str
    content: str
    metadata: dict


class VaultWriteRequest(BaseModel):
    content: str
    metadata: dict | None = None


class AgentSummary(BaseModel):
    name: str
    role: str
    status: str


# --- Identity files ---


@router.get("/identity")
async def get_identity_files(request: Request) -> dict[str, VaultFileResponse]:
    """Get all identity files (SOUL, USER, PROFILE, CONTRACT, MEMORY)."""
    vault = request.app.state.vault
    from agntspace.api.private_access import require_owner
    from agntspace.security.vault_privacy import strict_enabled
    gate = getattr(request.app.state, "contract", None)
    if gate and strict_enabled(gate.rules):
        require_owner(request)
    docs = vault.read_identity_files()
    return {
        name: VaultFileResponse(
            path=str(doc.path.relative_to(vault.vault_dir)),
            content=doc.content,
            metadata=doc.metadata,
        )
        for name, doc in docs.items()
    }


@router.get("/file/{file_path:path}")
async def get_vault_file(request: Request, file_path: str) -> VaultFileResponse:
    """Read a single vault file by relative path."""
    vault = request.app.state.vault
    if _contract_action_for_vault_path(file_path) == "modify_contract":
        from agntspace.api.private_access import require_owner
        require_owner(request)
    try:
        doc = vault.read(file_path)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=f"File not found: {file_path}") from exc
    return VaultFileResponse(
        path=file_path,
        content=doc.content,
        metadata=doc.metadata,
    )


def _contract_action_for_vault_path(file_path: str) -> str:
    """Mirror of ``api/contract_middleware.py:ROUTE_CONTRACT_MAP`` for
    ``PUT /api/vault/file/{file_path}``. The middleware authorizes ONE
    of these three actions for the request scope based on longest-prefix
    match; this route handler MUST echo the same one when calling
    ``writer.write(contract_action=...)`` or the runtime guard raises
    ContractBypassError.

    The duplication is intentional — middleware classifies the request,
    handler declares the action when actually writing. Keeping the two
    in sync is a Rule 3 invariant; if the middleware's map changes for
    these paths, this function must change in the same commit.
    """
    # Canonicalize BEFORE prefix-matching. `startswith` on the raw path let
    # `system/identity/../identity/SOUL.md` (and the `./` + `//` variants)
    # miss the SOUL/CONTRACT prefixes and silently classify as the weaker
    # `modify_vault_file` — while still writing SOUL.md. See
    # normalize_for_match's docstring; the middleware uses the SAME helper,
    # which is what keeps the two classifiers in agreement (Rule 3).
    return contract_action_for_vault_path(file_path)


@router.put("/file/{file_path:path}")
async def update_vault_file(
    request: Request, file_path: str, body: VaultWriteRequest
) -> VaultFileResponse:
    """Update a vault file. Creates it if it doesn't exist."""
    # Use the wired singleton (carries activity logger, scope-writes
    # recorder, lint hook, paths resolver) — NOT a fresh VaultWriter
    # instance, which bypasses every observability seam Rule 13 requires.
    writer = request.app.state.writer

    # contract_action MUST be declared to satisfy the VaultWriter
    # runtime guard. The contract middleware already authorized the
    # action for this scope (per Rule 3); we just echo it back.
    action = _contract_action_for_vault_path(file_path)
    from agntspace.api.private_access import require_owner
    gate = getattr(request.app.state, "contract", None)
    if action == "modify_contract" or file_path.casefold().endswith("contract.md"):
        require_owner(request)
    if gate and gate.is_strictly_private(file_path) is True:
        raise HTTPException(403, "Strictly private Vault path.")
    await writer.awrite(file_path, body.content, body.metadata, contract_action=action)

    # Read back to confirm
    vault = request.app.state.vault
    doc = vault.read(file_path)
    return VaultFileResponse(
        path=file_path,
        content=doc.content,
        metadata=doc.metadata,
    )


# --- Trust ---


@router.get("/trust")
async def get_trust(request: Request) -> VaultFileResponse:
    """Get trust.md scores."""
    vault = request.app.state.vault
    trust_path = vault.resolve_identity_path("trust.md")
    try:
        doc = vault.read(trust_path)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail="trust.md not found") from exc
    return VaultFileResponse(
        path=trust_path,
        content=doc.content,
        metadata=doc.metadata,
    )


# --- Agents ---


@router.get("/agents")
async def list_agents(request: Request) -> list[AgentSummary]:
    """List all subagent definitions."""
    vault = request.app.state.vault
    files = vault.list_files("system/agents", "*.md")
    agents = []
    for f in files:
        try:
            doc = vault.read(f"system/agents/{f.name}")
            agents.append(
                AgentSummary(
                    name=doc.metadata.get("title", f.stem),
                    role=doc.metadata.get("role", ""),
                    status=doc.metadata.get("status", "active"),
                )
            )
        except Exception:
            continue
    return agents


@router.get("/agents/{agent_name}")
async def get_agent(request: Request, agent_name: str) -> VaultFileResponse:
    """Get a single subagent definition."""
    vault = request.app.state.vault
    path = f"system/agents/{agent_name}.md"
    try:
        doc = vault.read(path)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=f"Agent not found: {agent_name}") from exc
    return VaultFileResponse(
        path=path,
        content=doc.content,
        metadata=doc.metadata,
    )


# --- Status ---


@router.get("/status")
async def vault_status(request: Request) -> dict:
    """Get vault overview: which files exist, counts."""
    vault = request.app.state.vault
    identity = vault.read_identity_files()
    agents = vault.list_files("system/agents", "*.md")
    journals = (
        vault.list_files("journal/user", "*.md")
        + vault.list_files("journal/agnt", "*.md")
        + vault.list_files("journal", "*.md")
    )
    tasks = vault.list_files("tasks", "*.md")
    goals = vault.list_files("goals", "*.md")

    return {
        "identity_files": list(identity.keys()),
        "agent_count": len(agents),
        "journal_count": len(journals),
        "task_count": len(tasks),
        "goal_count": len(goals),
        "onboarded": _is_onboarded(identity),
    }


def _is_onboarded(identity: dict) -> bool:
    """Check if the user has completed onboarding (PROFILE.md has real content)."""
    profile = identity.get("PROFILE")
    if not profile:
        return False
    # Default template has "[Your name]" placeholder
    return "[Your name]" not in profile.content and len(profile.content.strip()) > 200
