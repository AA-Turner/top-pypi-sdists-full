# @scry.entry
# id: code.dashboard-core-paths~02068fac
# kind: code
# status: active
# weight: 0.7
# tags: ["topic:dashboard", "dashboard", "topic:react-migration",
#        "react-migration", "topic:project-root", "project-root",
#        "scope:reflect-mcp", "reflect-mcp", "dashboard-core"]
# summary: >
#   The one shared holder for the dashboard's project paths (React
#   migration unit M1, design section 3). PATHS.root is the project
#   root; runtime, tracks, secrets, drops, the drops manifest, channels
#   and the read-receipts file are derived from it on every access, so
#   setting or monkeypatching root alone moves all of them. app.py's
#   module globals (ROOT, RUNTIME, SECRETS, DROPS_DIR, MANIFEST_PATH, ...)
#   are copied from it at import and again in main(); core read models
#   and the /api/v1 modules read PATHS directly and never import app.py.
#   Also: dashboard paths holder, ProjectPaths, PATHS, project root
#   holder, app.py ROOT globals, reflect-dash --root, core paths,
#   dashboard core package, set_root.
# rationale: >
#   app.py kept the root in module globals that main() reassigned and
#   tests patched in place. Core helpers moved out of app.py need the
#   same paths without importing app.py, so there must be exactly one
#   place both read.
# applies: >
#   moving a helper from app.py into agent/dashboard/core, reading the
#   project root from an /api/v1 module, patching the dashboard root in a
#   test, changing reflect-dash --root handling
# seeded_questions:
#   - "Where does the dashboard keep the project root?"
#   - "How do core and api modules get ROOT without importing app.py?"
#   - "dashboard PATHS holder set_root"
#   - "How do I point the dashboard at a fixture root in a test?"
# @scry.entry.end
# @scry.bind m1 design.reflect-dashboard-react-migration~5ce94ef1 unit M1, section 3
"""One holder for the dashboard's project paths.

Usage::

    from agent.dashboard.core.paths import PATHS
    PATHS.root            # project root
    PATHS.runtime         # <root>/agent/runtime

Every derived path is a property of ``root``. Tests point the dashboard
at a fixture with ``monkeypatch.setattr(PATHS, "root", tmp_path)`` or
``PATHS.set_root(tmp_path)``.
"""
from __future__ import annotations

from pathlib import Path

from agent.lib.root import resolve_project_root


class ProjectPaths:
    """The project root and the paths the dashboard derives from it."""

    def __init__(self, root: Path | None = None) -> None:
        self.root: Path = Path(root) if root is not None else resolve_project_root()

    def set_root(self, root: Path | str) -> None:
        self.root = Path(root)

    def reset(self) -> None:
        """Re-resolve the root (env vars, then the cwd walk-up)."""
        self.root = resolve_project_root()

    @property
    def runtime(self) -> Path:
        return self.root / "agent" / "runtime"

    @property
    def tracks(self) -> Path:
        return self.runtime / "tracks"

    @property
    def state(self) -> Path:
        return self.runtime / "state"

    @property
    def secrets(self) -> Path:
        return self.root / "agent" / "secrets"

    @property
    def drops(self) -> Path:
        return self.root / "agent" / "drops"

    @property
    def drops_manifest(self) -> Path:
        return self.drops / "manifest.jsonl"

    @property
    def channels(self) -> Path:
        return self.root / "agent" / "channels"

    @property
    def read_receipts(self) -> Path:
        return self.state / "inbox-reads.json"

    @property
    def archived_receipts(self) -> Path:
        """Per-user archived inbox message names (display state only)."""
        return self.state / "inbox-archived.json"


PATHS = ProjectPaths()
