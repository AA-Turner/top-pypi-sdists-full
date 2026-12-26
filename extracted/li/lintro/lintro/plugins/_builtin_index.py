"""Auto-generated index of builtin tool modules.

Do not edit by hand. Run
``python3 scripts/ci/generate-builtin-tool-index.py`` to regenerate.

Names are ``<package>.<module>`` paths relative to ``lintro.tools``: the
``definition`` module of every per-tool package, and every public module of a
shared package that has none (#2311). Discovery imports them to populate the
tool registry. Shipping the list as code (rather than globbing
``lintro/tools/*/*.py``) keeps builtin discovery working inside frozen Nuitka
onefile binaries, which never materialize the Python source directory (#2006).
"""

from __future__ import annotations

BUILTIN_TOOL_MODULES: tuple[str, ...] = (
    "actionlint.definition",
    "astro_check.definition",
    "bandit.definition",
    "black.definition",
    "buf.definition",
    "cargo_audit.definition",
    "cargo_deny.definition",
    "checkov.definition",
    "clippy.definition",
    "commitlint.definition",
    "cppcheck.definition",
    "dotenv_linter.definition",
    "gitleaks.definition",
    "golangci_lint.definition",
    "hadolint.definition",
    "html_validate.definition",
    "idiom_review.definition",
    "import_linter.definition",
    "markdownlint.definition",
    "mypy.definition",
    "osv_scanner.definition",
    "oxfmt.definition",
    "oxlint.definition",
    "pip_audit.definition",
    "prettier.definition",
    "pydoclint.definition",
    "pylint.definition",
    "pytest.definition",
    "ruff.definition",
    "rustfmt.definition",
    "semgrep.definition",
    "shellcheck.definition",
    "shfmt.definition",
    "spectral.definition",
    "sqlfluff.definition",
    "stylelint.definition",
    "svelte_check.definition",
    "taplo.definition",
    "trivy.definition",
    "trufflehog.definition",
    "ts_checker.base",
    "ts_checker.command",
    "ts_checker.execution",
    "tsc.definition",
    "typos.definition",
    "vale.definition",
    "vue_tsc.definition",
    "yamllint.definition",
)

# The per-tool packages that register a tool with the registry (one of their
# modules applies the ``@register_tool`` decorator). Shared helper packages such
# as ``ts_checker`` are imported but contribute no registry entry. The binary
# smoke test uses this to assert a built binary exposes every builtin tool, not
# merely a non-empty set.
REGISTERING_TOOL_PACKAGES: tuple[str, ...] = (
    "actionlint",
    "astro_check",
    "bandit",
    "black",
    "buf",
    "cargo_audit",
    "cargo_deny",
    "checkov",
    "clippy",
    "commitlint",
    "cppcheck",
    "dotenv_linter",
    "gitleaks",
    "golangci_lint",
    "hadolint",
    "html_validate",
    "idiom_review",
    "import_linter",
    "markdownlint",
    "mypy",
    "osv_scanner",
    "oxfmt",
    "oxlint",
    "pip_audit",
    "prettier",
    "pydoclint",
    "pylint",
    "pytest",
    "ruff",
    "rustfmt",
    "semgrep",
    "shellcheck",
    "shfmt",
    "spectral",
    "sqlfluff",
    "stylelint",
    "svelte_check",
    "taplo",
    "trivy",
    "trufflehog",
    "tsc",
    "typos",
    "vale",
    "vue_tsc",
    "yamllint",
)
