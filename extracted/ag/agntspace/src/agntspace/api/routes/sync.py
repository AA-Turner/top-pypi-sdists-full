"""Vault adoption API — point AgntSpace at a folder (direct mode)."""

from __future__ import annotations

import asyncio
import logging
from pathlib import Path

from fastapi import APIRouter, Request
from pydantic import BaseModel

from agntspace.infra.sync_offload import run_sync_service

log = logging.getLogger(__name__)


def _restart_server() -> None:
    """Restart so the new vault location takes effect — supervision-aware.

    All core services (VaultReader, VaultPaths, JournalService, etc.) cache
    the vault path at init time — there is no safe hot-swap path, so the
    process must be replaced. Delegates to
    ``infra.self_restart.restart_server`` (2026-07-13): under a supervisor it
    exits with the RESTART sentinel (budget-free respawn, replacement stays
    supervised); unsupervised runs spawn a detached replacement.
    """
    from agntspace.infra.self_restart import restart_server

    restart_server(reason="vault_location_change")


router = APIRouter(prefix="/sync", tags=["sync"])


class SyncConfigRequest(BaseModel):
    mode: str = "off"  # "off" | "direct"
    external_path: str = ""


class AdoptVaultRequest(BaseModel):
    vault_path: str = ""
    obsidian_path: str = ""  # legacy alias kept for the UI's folder picker

    @property
    def path(self) -> str:
        return self.vault_path or self.obsidian_path


@router.get("")
async def sync_status(request: Request) -> dict:
    """Get vault adoption status."""
    status = request.app.state.vault_sync.status()
    vault = request.app.state.vault
    vault_dir = vault.vault_dir if hasattr(vault, "vault_dir") else getattr(vault, "_vault_dir", "")
    status["vault_path"] = str(vault_dir)
    return status


@router.post("/configure")
async def configure_sync(request: Request, body: SyncConfigRequest) -> dict:
    """Configure vault adoption mode and external path."""
    vault_sync = request.app.state.vault_sync
    prev_mode = vault_sync._mode
    prev_external = str(vault_sync._external) if vault_sync._external else ""

    vault_sync.configure(body.mode, body.external_path)

    request.app.state.settings_service.update_section("sync", {
        "mode": body.mode,
        "external_path": body.external_path,
    })

    status = vault_sync.status()

    # If root_dir changes (direct mode toggles or external_path changes),
    # restart so cached services reload.
    root_dir_changed = (
        (prev_mode == "direct") != (body.mode == "direct")
        or (body.mode == "direct" and body.external_path != prev_external)
    )
    if root_dir_changed:
        asyncio.get_event_loop().call_later(0.5, _restart_server)
        status["restarting"] = True

    return status


@router.post("/adopt")
@router.post("/obsidian/adopt")  # alias kept for the UI folder picker
async def adopt_vault(request: Request, body: AdoptVaultRequest) -> dict:
    """Point AgntSpace at a folder as its vault (direct mode).

    This makes the chosen folder THE AgntSpace vault. AgntSpace creates
    `agntspace/` inside it and all data appears there in real-time.
    Existing content in the folder is never modified.
    """
    folder_path = body.path
    vault_sync = request.app.state.vault_sync
    result = vault_sync.adopt_obsidian_vault(folder_path)

    if "error" not in result:
        request.app.state.settings_service.update_section("sync", {
            "mode": "direct",
            "external_path": folder_path,
        })

        # Schedule restart so services pick up the new root_dir.
        # Config resolves root_dir from sync.external_path when mode=="direct".
        asyncio.get_event_loop().call_later(0.5, _restart_server)
        result["restarting"] = True
        result["message"] = (
            f"AgntSpace is now using {folder_path} as its vault. "
            "Server is restarting to activate the new location..."
        )

    return result


@router.get("/vault-preview")
async def vault_preview(request: Request, path: str = "") -> dict:
    """Inventory a candidate vault folder so the user can decide before switching.

    Returns a structured JSON shape the UI's confirmation modal renders:
      - basic checks (path exists, is a directory, is the current vault)
      - whether it has been initialised as an AgntSpace vault before
      - inventory: KB count, wiki article count, user journal days,
        agent journal days, agntspace.db size
      - vault_initialized_at from SOUL.md frontmatter when present
      - implications: plain-language messages the modal renders verbatim

    The endpoint is read-only — it never writes, never adopts, never
    restarts. Closes the "user has no idea what changing vault means"
    UX gap. Companion to ``POST /api/sync/adopt`` and
    ``POST /api/sync/configure``.
    """
    if not path:
        return {"error": "path is required"}

    p = Path(path)
    home = Path.home()

    out: dict = {
        "path": str(p),
        "exists": p.exists(),
        "is_directory": p.is_dir() if p.exists() else False,
        "is_home": False,
        "is_existing_vault": False,
        "is_current_vault": False,
        "kb_count": 0,
        "wiki_article_count": 0,
        "journal_user_days": 0,
        "journal_agnt_days": 0,
        "agntspace_db_size_bytes": 0,
        "vault_initialized_at": "",
        "implications": [],
        "warnings": [],
    }

    if not p.exists():
        out["warnings"].append("This folder does not exist yet — it will be created.")
        return out

    if not p.is_dir():
        out["warnings"].append("This path is a file, not a directory. AgntSpace needs a folder.")
        return out

    try:
        if p.resolve() == home.resolve():
            out["is_home"] = True
            out["warnings"].append(
                "Refusing to use your home directory as a vault — too much risk of "
                "AgntSpace creating folders next to your personal files. Pick a "
                "dedicated folder instead."
            )
            return out
    except (OSError, RuntimeError):
        pass

    # Compare against the currently-running vault.
    try:
        current = request.app.state.vault.vault_dir if hasattr(request.app.state, "vault") else ""
        if current:
            current_root = Path(str(current)).parent if Path(str(current)).name == "agntspace" else Path(str(current))
            if current_root.resolve() == p.resolve():
                out["is_current_vault"] = True
    except (OSError, RuntimeError, AttributeError):
        pass

    # Has it been initialised as an AgntSpace vault before?
    soul = p / "agntspace" / "system" / "identity" / "SOUL.md"
    if soul.is_file():
        out["is_existing_vault"] = True
        # Pull the explicit init timestamp when present.
        try:
            from agntspace.infra.vault_freshness import read_vault_initialized_at
            stamp = read_vault_initialized_at(soul)
            if stamp:
                out["vault_initialized_at"] = stamp
        except Exception:
            pass

    # Inventory: KBs.
    knowledge_dir = p / "agntspace-knowledge"
    if knowledge_dir.is_dir():
        try:
            kbs = [
                d for d in knowledge_dir.iterdir()
                if d.is_dir() and not d.name.startswith(".")
            ]
            out["kb_count"] = len(kbs)
            # Wiki article counter — bounded so we don't walk forever
            # on huge vaults; cap at 5000 and note "5000+" beyond.
            count = 0
            for kb in kbs:
                wiki = kb / "wiki"
                if wiki.is_dir():
                    for md in wiki.rglob("*.md"):
                        # Skip dot-segments (.history, .archives, .quarantine, etc.)
                        if any(part.startswith(".") for part in md.parts if part):
                            continue
                        if md.name == ".gitkeep":
                            continue
                        count += 1
                        if count >= 5000:
                            break
                if count >= 5000:
                    break
            out["wiki_article_count"] = count
        except (OSError, PermissionError):
            pass

    # User journal days.
    journal_user = p / "agntspace-journal" / "user"
    if journal_user.is_dir():
        try:
            out["journal_user_days"] = sum(
                1 for f in journal_user.iterdir()
                if f.is_file() and f.suffix == ".md" and not f.name.startswith(".")
            )
        except (OSError, PermissionError):
            pass

    # Agent journal days.
    journal_agnt = p / "agntspace-journal" / "agnt"
    if journal_agnt.is_dir():
        try:
            out["journal_agnt_days"] = sum(
                1 for f in journal_agnt.iterdir()
                if f.is_file() and f.suffix == ".md" and not f.name.startswith(".")
            )
        except (OSError, PermissionError):
            pass

    # Per-vault DB.
    db_path = p / "agntspace" / "agntspace.db"
    if db_path.is_file():
        try:
            out["agntspace_db_size_bytes"] = db_path.stat().st_size
        except (OSError, PermissionError):
            pass

    # Plain-language implications the UI renders verbatim. Each item is
    # one short sentence — the user reads them as a list before clicking
    # "Switch Vault".
    impl = out["implications"]
    if out["is_current_vault"]:
        impl.append("This is already your active vault. Switching has no effect.")
    elif not out["is_existing_vault"]:
        # Brand-new vault — empty.
        impl.append("This folder has no AgntSpace data yet. Switching will initialise it on first use.")
        impl.append("Your current vault stays where it is — its data is not moved or modified.")
        impl.append("Conversations, decisions, costs, knowledge bases — all live with each vault. The new vault starts empty.")
        impl.append("You can switch back any time; the old vault still has all its data.")
    else:
        # Existing vault — has data.
        kbs = out["kb_count"]
        articles = out["wiki_article_count"]
        user_days = out["journal_user_days"]
        impl.append(f"This vault has {kbs} knowledge base{'s' if kbs != 1 else ''}, {articles} wiki article{'s' if articles != 1 else ''}, {user_days} day{'s' if user_days != 1 else ''} of user journal.")
        impl.append("Your current vault stays where it is — its data is not moved or modified.")
        impl.append("After switching, the UI shows THIS vault's data: its conversations, decisions, KBs, journal.")
        impl.append("You can switch back any time; both vaults persist independently.")
        if not out["vault_initialized_at"]:
            impl.append("This vault was initialised before vault_initialized_at tracking — no phantom backfill will happen on first use because the daily cycle now uses user-content presence as the freshness signal.")

    return out


def _is_known_vault(path: Path) -> bool:
    """Check if a directory is an initialized AgntSpace vault.

    An AgntSpace vault is identified by the presence of its identity files,
    not just an empty `agntspace/` folder or an unrelated Obsidian vault.
    The home directory is excluded — `~/.agntspace/` is the fixed app_dir
    (config, db, credentials), not a user vault.
    """
    try:
        if path.resolve() == Path.home().resolve():
            return False
    except (OSError, RuntimeError):
        pass
    return (path / "agntspace" / "system" / "identity" / "SOUL.md").is_file()


@router.get("/browse")
async def browse_directory(path: str = "") -> dict:
    """Browse directories for the folder picker UI."""
    if not path:
        home = Path.home()
        drives = []
        import platform
        if platform.system() == "Windows":
            import string
            for letter in string.ascii_uppercase:
                drive = Path(f"{letter}:\\")
                if drive.exists():
                    drives.append({"name": f"{letter}:\\", "path": str(drive), "is_vault": False})
        return {
            "current": str(home),
            "parent": str(home.parent),
            "directories": [
                {"name": "Home", "path": str(home), "is_vault": _is_known_vault(home)},
                {"name": "Documents", "path": str(home / "Documents"), "is_vault": False},
                {"name": "Desktop", "path": str(home / "Desktop"), "is_vault": False},
                *drives,
            ],
        }

    browse_path = Path(path)
    if not browse_path.is_dir():
        return {"error": f"Not a directory: {path}"}

    dirs = []
    try:
        for item in sorted(browse_path.iterdir()):
            if item.is_dir() and not item.name.startswith("."):
                dirs.append({
                    "name": item.name,
                    "path": str(item),
                    "is_vault": _is_known_vault(item),
                    "is_skill": (item / "SKILL.md").is_file(),
                })
    except PermissionError:
        return {"error": f"Permission denied: {path}", "current": path, "directories": []}

    return {
        "current": str(browse_path),
        "parent": str(browse_path.parent) if browse_path.parent != browse_path else None,
        "directories": dirs,
        "is_skill_folder": (browse_path / "SKILL.md").is_file(),
    }


@router.post("/pick-folder")
async def pick_folder_native(initial: str = "") -> dict:
    """Open the OS-native folder picker (Windows Explorer / Finder / GTK).

    Runs tkinter.filedialog.askdirectory in a thread so the FastAPI event loop
    isn't blocked. Returns {"path": "..."} on selection, {"path": "", "cancelled": True}
    if the user dismissed the dialog, or {"error": "..."} if tkinter can't
    attach a display (e.g. server running as a headless daemon).

    Only works when the server and browser are on the same machine — which is
    AgntSpace's deployment model. For headless setups the UI should fall back
    to the in-app folder browser.
    """

    def _pick() -> dict:
        try:
            import tkinter
            from tkinter import filedialog
        except ImportError as exc:  # pragma: no cover — tk missing is rare
            return {"error": f"tkinter not available: {exc}"}

        try:
            root = tkinter.Tk()
            root.withdraw()
            root.attributes("-topmost", True)
            try:
                initial_dir = initial or str(Path.home())
                path = filedialog.askdirectory(
                    title="Select folder",
                    initialdir=initial_dir,
                    mustexist=True,
                )
            finally:
                root.destroy()
        except Exception as exc:
            return {"error": f"Native picker unavailable: {exc}"}

        if not path:
            return {"path": "", "cancelled": True}

        # tk returns forward slashes even on Windows — normalize to the local form.
        resolved = str(Path(path))
        return {
            "path": resolved,
            "is_skill_folder": (Path(resolved) / "SKILL.md").is_file(),
        }

    return await asyncio.to_thread(_pick)


@router.post("/obsidian/import")
async def import_obsidian_vault(request: Request, body: AdoptVaultRequest) -> dict:
    """Import an Obsidian vault's notes into a knowledge base (read-only).

    Scans the vault for `.md` files, copies them into the KB's `inbox/`,
    and triggers ingest. The Obsidian vault is never modified.
    """
    import shutil

    obs_path = Path(body.path)
    if not obs_path.is_dir():
        return {"error": f"Path does not exist: {body.path}"}

    # 2026-05-09: skip external-source-of-truth subtrees (OneNote, Apple
    # Notes, Notion, Roam, Logseq) when the user points the Obsidian sync
    # at a vault that hosts them as nested folders. These trees are owned
    # by their source app and re-importing them creates duplicate-node
    # pollution in the graph. Mirrors raw_watcher._SKIP_DIRS extension.
    _EXTERNAL_TREES = frozenset({
        "OneNote", "AppleNotes", "Apple Notes", "Notion", "Roam", "Logseq",
    })
    md_files = [
        f for f in obs_path.rglob("*.md")
        if ".obsidian" not in f.parts
        and ".trash" not in f.parts
        and not _EXTERNAL_TREES.intersection(f.parts)
    ]
    if not md_files:
        return {"error": "No markdown files found in vault"}

    kb = request.app.state.kb_service
    vault = request.app.state.vault

    kb_slug = obs_path.name.lower().replace(" ", "-")
    kbs = kb.list_kbs()
    if not any(k["slug"] == kb_slug for k in kbs):
        await run_sync_service(kb.create_kb, obs_path.name)

    # Resolve the KB inbox through VaultPaths so it lands in the canonical
    # physical location regardless of layout.
    kb_inbox = vault.paths.resolve(f"knowledge/{kb_slug}/inbox")
    kb_inbox.mkdir(parents=True, exist_ok=True)

    copied = 0
    for md in md_files[:200]:  # cap at 200 per import
        dest = kb_inbox / md.name
        if not dest.exists():
            shutil.copy2(str(md), str(dest))
            copied += 1

    request.app.state.settings_service.update_section("sync", {
        "mode": "import",
        "external_path": str(obs_path),
    })

    result = await kb.ingest(kb_slug)

    return {
        "kb_slug": kb_slug,
        "files_found": len(md_files),
        "files_copied": copied,
        "ingested": result.get("count", 0),
        "wiki_updates": result.get("wiki_updates", []),
    }
