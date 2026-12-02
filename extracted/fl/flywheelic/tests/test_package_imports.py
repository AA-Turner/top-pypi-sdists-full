"""Fresh-process regression tests for the package initializer's lazy exports."""

from __future__ import annotations

import json
import subprocess
import sys
import textwrap

PUBLIC_SUBMODULES = (
    "bootstrap_jira",
    "build_playbook",
    "register_playbook_with_devin",
    "sync_stories_to_jira",
)
PRELOAD_WARNING = "found in sys.modules after import of package"


def _run_python(*args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, *args],
        capture_output=True,
        text=True,
        timeout=120,
        check=False,
    )


def _probe(code: str) -> dict[str, object]:
    result = _run_python("-c", textwrap.dedent(code))
    assert result.returncode == 0, result.stderr
    loaded = json.loads(result.stdout.strip().splitlines()[-1])
    assert isinstance(loaded, dict)
    return loaded


def _loaded_snippet() -> str:
    names = ", ".join(repr(f"methodology_framework.{name}") for name in PUBLIC_SUBMODULES)
    return f"sorted(m.rsplit('.', 1)[-1] for m in ({names},) if m in sys.modules)"


def test_bare_package_import_leaves_public_submodules_unloaded() -> None:
    data = _probe(
        f"""
        import json, sys
        import methodology_framework
        print(json.dumps({{
            "loaded": {_loaded_snippet()},
            "populate_acus": "methodology_framework.populate_acus" in sys.modules,
        }}))
        """
    )
    assert data == {"loaded": [], "populate_acus": False}


def test_public_export_attribute_loads_on_demand() -> None:
    data = _probe(
        f"""
        import json, sys, types
        import methodology_framework
        before = {_loaded_snippet()}
        module = methodology_framework.build_playbook
        after = {_loaded_snippet()}
        print(json.dumps({{
            "before": before,
            "after": after,
            "is_module": isinstance(module, types.ModuleType),
            "same": module is sys.modules["methodology_framework.build_playbook"],
            "cached": "build_playbook" in vars(methodology_framework),
        }}))
        """
    )
    assert data == {
        "before": [],
        "after": ["build_playbook"],
        "is_module": True,
        "same": True,
        "cached": True,
    }


def test_from_import_returns_submodule() -> None:
    data = _probe(
        """
        import json, sys
        from methodology_framework import sync_stories_to_jira
        loaded = sys.modules["methodology_framework.sync_stories_to_jira"]
        print(json.dumps({
            "name": sync_stories_to_jira.__name__,
            "same": sync_stories_to_jira is loaded,
        }))
        """
    )
    assert data == {"name": "methodology_framework.sync_stories_to_jira", "same": True}


def test_version_all_and_dir_preserved() -> None:
    data = _probe(
        """
        import json
        import methodology_framework
        from methodology_framework import *  # noqa: F403
        print(json.dumps({
            "all": methodology_framework.__all__,
            "version": isinstance(methodology_framework.__version__, str)
                and bool(methodology_framework.__version__),
            "dir": all(n in dir(methodology_framework) for n in methodology_framework.__all__),
            "star": all(n in globals() for n in methodology_framework.__all__),
        }))
        """
    )
    assert data == {
        "all": ["__version__", *PUBLIC_SUBMODULES],
        "version": True,
        "dir": True,
        "star": True,
    }


def test_unknown_attribute_raises_attribute_error() -> None:
    data = _probe(
        """
        import json
        import methodology_framework
        try:
            methodology_framework.no_such_export
        except AttributeError as exc:
            print(json.dumps({"error": str(exc)}))
        """
    )
    assert data == {"error": "module 'methodology_framework' has no attribute 'no_such_export'"}


def test_populate_acus_module_help_has_no_preload_warning() -> None:
    probe = textwrap.dedent(
        f"""
        import atexit, runpy, sys
        def report():
            loaded = {_loaded_snippet()}
            sys.__stderr__.write("LOADED=" + ",".join(loaded) + "\\n")
        atexit.register(report)
        sys.argv = ["populate_acus", "--help"]
        runpy.run_module(
            "methodology_framework.populate_acus", run_name="__main__", alter_sys=True
        )
        """
    )
    result = _run_python("-W", "error::RuntimeWarning", "-c", probe)
    assert result.returncode == 0, result.stderr
    assert PRELOAD_WARNING not in result.stderr
    assert "usage" in result.stdout.lower()
    assert "LOADED=\n" in result.stderr

    direct = _run_python(
        "-W", "error::RuntimeWarning", "-m", "methodology_framework.populate_acus", "--help"
    )
    assert direct.returncode == 0, direct.stderr
    assert PRELOAD_WARNING not in direct.stderr
    assert "RuntimeWarning" not in direct.stderr
