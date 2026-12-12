"""Structured-data import API — generic CSV/Excel/SQLite/Access importer.

Backs the guided import wizard:

  GET  /api/imports/sources       — supported source types + extensions
  POST /api/imports/upload        — stash an uploaded file, return a server path
  POST /api/imports/introspect    — read a source → table/column schema preview
  POST /api/imports/plan          — dry-run preview of an import (NO writes)
  POST /api/imports/apply         — commit the import (idempotent on row ids)
  GET  /api/imports/profiles      — saved mapping profiles (vault)
  POST /api/imports/profiles      — save a mapping profile

A request supplies the source either as ``{source: {type, path, table?}}``
(the server reads the file — CLI / local file / uploaded path) OR as a
pre-extracted ``{dataset: {...}}`` (tests / clients that already extracted).

Rule 13: mutating routes classified in api/activity_middleware.py.
Rule 19: locked by tests/e2e/workflows/test_data_import.py.
"""

from __future__ import annotations

import logging
import re
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from fastapi import APIRouter, File, HTTPException, Request, UploadFile
from pydantic import BaseModel, Field

from agntspace.imports.adapters import SUPPORTED_SOURCES, RawDataset, load_source
from agntspace.imports.engine import ImportEngine
from agntspace.imports.failures import explain_failures
from agntspace.imports.introspect import introspect
from agntspace.imports.profile import Profile

log = logging.getLogger(__name__)

router = APIRouter(prefix="/imports", tags=["imports"])

_SAFE_NAME = re.compile(r"[^a-zA-Z0-9._-]+")


class SourceSpec(BaseModel):
    type: str = Field("", description="csv | xlsx | sqlite | access")
    path: str = Field("", description="Server-side path to the source file.")
    table: str | None = Field(None, description="Restrict to one table (optional).")


class IntrospectRequest(BaseModel):
    source: SourceSpec | None = None
    dataset: dict[str, Any] | None = None


class ImportRequest(BaseModel):
    source: SourceSpec | None = None
    dataset: dict[str, Any] | None = None
    profile: dict[str, Any] | None = Field(
        None, description="The mapping profile. Omit with auto=true for a flat import.")
    auto: bool = Field(False, description="Generate a zero-config flat profile from the columns.")
    scopes: dict[str, bool] | None = None


class ProfileSaveRequest(BaseModel):
    name: str = Field(..., min_length=1)
    profile: dict[str, Any]


def _engine(request: Request) -> ImportEngine:
    s = request.app.state
    return ImportEngine(
        collections=getattr(s, "collections", None),
        knowledge_graph=getattr(s, "knowledge_graph", None),
        finance_ledger=getattr(s, "finance_ledger", None),
        merchant_resolver=getattr(s, "merchant_resolver", None),
        task_service=getattr(s, "task_service", None),
        project_service=getattr(s, "project_service", None),
        vault_paths=getattr(s, "vault_paths", None),
        writer=getattr(s, "writer", None) or getattr(s, "vault_writer", None),
        contract=getattr(s, "contract", None),
        decisions=getattr(s, "decisions", None),
        activity=getattr(s, "activity_logger", None),
    )


def _resolve_dataset(source: SourceSpec | None, dataset: dict[str, Any] | None) -> RawDataset:
    if dataset is not None:
        return RawDataset.from_dict(dataset)
    if source is None or not source.type or not source.path:
        raise HTTPException(
            status_code=400,
            detail={"error": "missing_source",
                    "message": "Provide either 'source' {type, path} or a 'dataset'."},
        )
    extracted_at = datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
    try:
        return load_source(source.type, source.path, extracted_at=extracted_at, table=source.table)
    except ValueError as exc:
        raise HTTPException(status_code=400,
                            detail={"error": "bad_source", "message": str(exc)}) from exc
    except Exception as exc:  # noqa: BLE001
        log.exception("source read failed")
        # AccessUnavailableError / XlsxUnavailableError surface here as 422.
        status = 422 if "not installed" in str(exc) or "driver" in str(exc).lower() else 500
        raise HTTPException(status_code=status,
                            detail={"error": "source_read_failed", "message": str(exc)}) from exc


def _profiles_dir(request: Request) -> Path | None:
    paths = getattr(request.app.state, "vault_paths", None)
    if paths is None or not hasattr(paths, "resolve"):
        return None
    try:
        return Path(paths.resolve("system")) / "imports" / "profiles"
    except Exception:  # noqa: BLE001
        return None


@router.get("/sources")
async def list_sources() -> dict[str, Any]:
    # bounded by domain — never paginated
    return {"sources": [{"type": t, "extensions": list(exts)}
                        for t, exts in SUPPORTED_SOURCES.items()]}


@router.post("/upload")
async def upload(request: Request, file: UploadFile = File(...)) -> dict[str, Any]:
    """Stash an uploaded source file under a scratch dir; return its server path."""
    import tempfile

    safe = _SAFE_NAME.sub("_", file.filename or "upload.dat")
    scratch = Path(tempfile.gettempdir()) / "agntspace-imports"
    scratch.mkdir(parents=True, exist_ok=True)
    dest = scratch / safe
    data = await file.read()
    dest.write_bytes(data)
    return {"path": str(dest), "filename": safe, "bytes": len(data)}


@router.post("/introspect")
async def do_introspect(request: Request, body: IntrospectRequest) -> dict[str, Any]:
    ds = _resolve_dataset(body.source, body.dataset)
    return introspect(ds)


def _profile_for(ds: RawDataset, body: ImportRequest) -> Profile:
    if body.auto and not (body.profile and body.profile.get("collection")):
        from agntspace.imports.profile import auto_profile

        table = body.source.table if body.source else None
        return auto_profile(ds, table=table)
    if not body.profile:
        raise HTTPException(
            status_code=400,
            detail={"error": "missing_profile",
                    "message": "Provide 'profile' or set auto=true."},
        )
    return Profile.from_dict(body.profile)


def _explained(request: Request, summary: dict[str, Any]) -> dict[str, Any]:
    """An import answer with every failed row explained (Rule 26).

    The engine records WHICH rows failed and a reason code. The cause in
    plain words and the options come from the shared failure catalog, so
    the page and the command line read the same explanation.
    """
    return explain_failures(summary, getattr(request.app.state, "remediation_catalog", None))


class AutoRequest(BaseModel):
    source: SourceSpec | None = None
    dataset: dict[str, Any] | None = None
    dry_run: bool = False


@router.post("/auto")
async def do_auto(request: Request, body: AutoRequest) -> dict[str, Any]:
    """One-click whole-database import: every table → a Collection. No mapping.

    The zero-hassle path — point at a CSV/Excel/SQLite/Access file and every
    table becomes a browsable Collection (idempotent on a detected id column).
    """
    ds = _resolve_dataset(body.source, body.dataset)
    engine = _engine(request)
    try:
        if body.dry_run:
            return engine.auto_plan(ds)
        return _explained(request, await engine.auto_apply(ds))
    except Exception as exc:  # noqa: BLE001
        log.exception("auto import failed")
        raise HTTPException(status_code=500,
                            detail={"error": "auto_failed", "message": str(exc)}) from exc


@router.post("/plan")
async def do_plan(request: Request, body: ImportRequest) -> dict[str, Any]:
    ds = _resolve_dataset(body.source, body.dataset)
    profile = _profile_for(ds, body)
    try:
        engine = _engine(request)
        plan = engine.plan(ds, profile, scopes=body.scopes)
        # The collection half is MEASURED the same way as the ledger half
        # below: created / updated / unchanged / failed from the apply's
        # own loop, and the rows it would skip by name. `new` / `update`
        # beside it are id-map counts and stay for older clients.
        coll = plan.get("collection") or {}
        if plan.get("valid") and coll.get("enabled") and coll.get("total"):
            measured = await engine.preview_collection(ds, profile)
            if measured is not None:
                coll["preview"] = measured
        # The ledger half of the preview is MEASURED: the apply's own loop
        # with every write withheld. "N transactions" alone cannot tell a
        # person whether a re-run adds rows, replaces rows they have since
        # categorised, or only completes blank fields — and that is the
        # question a preview exists to answer.
        fin = plan.get("finance") or {}
        if plan.get("valid") and fin.get("enabled") and fin.get("total"):
            fin["preview"] = await engine.preview_finance(ds, profile)
        return _explained(request, plan)
    except Exception as exc:  # noqa: BLE001
        log.exception("import plan failed")
        raise HTTPException(status_code=500,
                            detail={"error": "plan_failed", "message": str(exc)}) from exc


@router.post("/apply")
async def do_apply(request: Request, body: ImportRequest) -> dict[str, Any]:
    ds = _resolve_dataset(body.source, body.dataset)
    profile = _profile_for(ds, body)
    try:
        return _explained(request, await _engine(request).apply(ds, profile, scopes=body.scopes))
    except Exception as exc:  # noqa: BLE001
        log.exception("import apply failed")
        raise HTTPException(status_code=500,
                            detail={"error": "apply_failed", "message": str(exc)}) from exc


@router.get("/profiles")
async def list_profiles(request: Request) -> dict[str, Any]:
    d = _profiles_dir(request)
    items: list[dict[str, Any]] = []
    if d is not None and d.is_dir():
        for f in sorted(d.glob("*.yaml")):
            try:
                prof = Profile.from_yaml(f.read_text(encoding="utf-8"))
                items.append({"name": prof.name, "file": f.name,
                              "collection": prof.collection.get("slug")})
            except Exception:  # noqa: BLE001
                log.warning("skipping unreadable profile %s", f)
    return {"items": items, "total": len(items), "has_more": False}


@router.get("/profiles/{file}")
async def get_profile(request: Request, file: str) -> dict[str, Any]:
    """Return a saved profile's full mapping (to hydrate the wizard form)."""
    d = _profiles_dir(request)
    if d is None or "/" in file or "\\" in file or ".." in file or not file.endswith(".yaml"):
        raise HTTPException(status_code=404,
                            detail={"error": "not_found", "message": "Profile not found."})
    path = d / file
    if not path.is_file():
        raise HTTPException(status_code=404,
                            detail={"error": "not_found", "message": "Profile not found."})
    try:
        return Profile.from_yaml(path.read_text(encoding="utf-8")).to_dict()
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=400,
                            detail={"error": "bad_profile", "message": str(exc)}) from exc


@router.post("/profiles")
async def save_profile(request: Request, body: ProfileSaveRequest) -> dict[str, Any]:
    d = _profiles_dir(request)
    if d is None:
        raise HTTPException(status_code=503,
                            detail={"error": "no_vault", "message": "Vault not configured."})
    d.mkdir(parents=True, exist_ok=True)
    profile = Profile.from_dict({**body.profile, "name": body.name})
    slug = _SAFE_NAME.sub("-", body.name.lower()).strip("-") or "profile"
    dest = d / f"{slug}.yaml"
    dest.write_text(profile.to_yaml(), encoding="utf-8")
    return {"saved": True, "name": body.name, "file": dest.name}
