"""Auto-generated tool versions. Do not edit by hand.

Run ``python3 scripts/ci/generate-tool-versions.py`` to regenerate.

Sources:
    - package.json (npm devDependencies)
    - pyproject.toml (pypi dependency tables)
    - requirements-semgrep.txt (isolated semgrep pin)
    - lintro/_tool_packages.py (seed mapping)
"""

NPM_VERSIONS: dict[str, str] = {
    "@astrojs/check": "0.9.12",
    "@commitlint/cli": "21.2.4",
    "@commitlint/config-conventional": "21.2.4",
    "@stoplight/spectral-cli": "6.17.1",
    "astro": "7.4.14",
    "html-validate": "11.26.0",
    "markdownlint-cli2": "0.24.2",
    "oxfmt": "0.81.0",
    "oxlint": "1.96.0",
    "prettier": "3.9.4",
    "stylelint": "18.0.0",
    "svelte-check": "4.7.8",
    "typescript": "6.0.3",
    "vue-tsc": "3.3.14",
}

PYPI_VERSIONS: dict[str, str] = {
    "bandit": "1.9.4",
    "black": "26.10.1",
    "import-linter": "2.17",
    "mypy": "1.19.1",
    "pip-audit": "2.10.1",
    "pydoclint": "0.8.3",
    "pylint": "4.0.8",
    "pytest": "9.0.3",
    "ruff": "0.15.9",
    "semgrep": "1.188.0",
    "sqlfluff": "4.3.0",
    "yamllint": "1.37.1",
}
