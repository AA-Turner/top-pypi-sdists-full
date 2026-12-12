"""Build a separate public plugin candidate and report missing review materials.

This performs local structural checks; it neither submits nor publishes a plugin.
Use a new output directory. Credentials and submission worksheets stay outside ZIPs.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import shutil
import struct
import zipfile
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "plugins/deepagentlabs"
OPENAI_METADATA = ROOT / "plugin-metadata/openai"
CLAUDE_IMAGE_BUDGET = 500_000  # Conservative decimal budget below the 500 KiB portal limit.
# The portable Agent Plugins manifest and connection file used by OpenAI only.
PORTABLE_FILES = ("plugin.json", "mcp.json")
# Stricter than the portal: an unverified organization's plugin carries only these paths.
CLAUDE_FILES = (
    ".claude-plugin/plugin.json",
    ".claude-plugin/icon.png",
    ".mcp.json",
    "LICENSE.md",
    "README.md",
    "references/*.md",
    "skills/*/SKILL.md",
)
# Approximates the portal's word check. It can flag harmless text, so reword instead of
# adding exceptions. Commands are refused in every file; addresses may stay in the README.
CLAUDE_COMMAND_TEXT = re.compile(
    r"""(?x)
    (?i:\b(?:(?:un|re)?install\w*|npm|npx|pip|pipx|pypi|uvx|yarn|pnpm|brew|curl|wget)\b)
    | (?i:\b(?:shell|bash|sudo|commands?|tokens?|credentials?|secrets?|api\ keys?)\b)
    | (?i:\benvironment\ variables?\b) | \$\{?\w | `! | &\#?\w+; | (?<!\S)--[a-z]
    | \.mcp\b | \b(?:CLAUDE|AGENTS|README)\b
    | \b(?:PreToolUse|PostToolUse|SessionStart|SessionEnd|UserPromptSubmit)\b
    """
)
CLAUDE_ADDRESS_TEXT = re.compile(
    r"""(?ix)
    [a-z][a-z0-9+.-]*:// | [\w.+-]+@[\w-]
    | \b[\w-]+\.(?:ai|app|co|com|dev|health|io|md|net|org|run|sh|tools|top)\b
    | \b[\w-]+\.(?:json|ya?ml|toml|env)\b
    """
)
MARKDOWN_LINK_TARGET = re.compile(r"\]\((?:\.\./)+[\w./-]+\.md\)")
IMAGE_SUFFIXES = {".png", ".jpg", ".jpeg", ".gif", ".webp", ".ico"}


def packaged_file(relative: str) -> Path:
    """Locate an OpenAI package file, preferring metadata kept outside Claude's source."""
    overlay = OPENAI_METADATA / relative
    return overlay if overlay.is_file() else SOURCE / relative


def check_claude_image_budget(source: Path) -> int:
    """Check the unverified-organization aggregate image limit before packaging."""
    total = sum(
        path.stat().st_size
        for path in source.rglob("*")
        if path.is_file() and path.suffix.lower() in IMAGE_SUFFIXES
    )
    if total > CLAUDE_IMAGE_BUDGET:
        raise ValueError(f"Claude image budget exceeded: {total} > {CLAUDE_IMAGE_BUDGET} bytes")
    return total


def check_claude_files(source: Path) -> int:
    """Reject files that Claude's directory may refuse from an unverified organization."""
    present = {path for path in source.rglob("*") if path.is_symlink() or not path.is_dir()}
    allowed = {path for pattern in CLAUDE_FILES for path in source.glob(pattern)}
    unexpected = sorted(str(path.relative_to(source)) for path in present - allowed)
    if unexpected:
        raise ValueError("Files outside the Claude allowlist: " + ", ".join(unexpected))
    for path in sorted(present):
        if path.is_symlink():
            raise ValueError(f"Claude source must not contain symlinks: {path.name}")
        if path.suffix.lower() not in IMAGE_SUFFIXES:
            text = path.read_bytes().decode("utf-8")
            if "\0" in text or text.startswith("#!"):
                raise ValueError(f"Claude source file is not plain text: {path.name}")
    return len(present)


def check_claude_text(source: Path) -> None:
    """Reject commands and web addresses in text that Claude's word check reads."""
    findings = []
    texts = [*source.glob("references/*.md"), *source.glob("skills/*/SKILL.md")]
    for path in sorted([*texts, *source.glob("README.md")]):
        patterns = [CLAUDE_COMMAND_TEXT]
        if path in texts:
            patterns.append(CLAUDE_ADDRESS_TEXT)
        text = MARKDOWN_LINK_TARGET.sub("]", path.read_text(encoding="utf-8"))
        for number, line in enumerate(text.splitlines(), start=1):
            for pattern in patterns:
                for match in pattern.finditer(line):
                    findings.append(f"{path.relative_to(source)}:{number} ({match.group(0)})")
    if findings:
        raise ValueError("Commands or web addresses in Claude text: " + ", ".join(findings))


def copy_candidate(candidate: Path) -> None:
    """Assemble OpenAI metadata outside the folder scanned by Claude's directory."""
    expected = {
        Path("skills") / skill.name / "agents/openai.yaml"
        for skill in (SOURCE / "skills").iterdir()
        if (skill / "SKILL.md").is_file()
    }
    actual = {
        path.relative_to(OPENAI_METADATA)
        for path in (OPENAI_METADATA / "skills").rglob("*")
        if path.is_file()
    }
    if actual != expected:
        raise ValueError("OpenAI display metadata must match the source skills")
    if any(path.is_symlink() for path in OPENAI_METADATA.rglob("*")):
        raise ValueError("OpenAI metadata must not contain symlinks")
    check_claude_files(SOURCE)
    check_claude_text(SOURCE)
    check_claude_image_budget(SOURCE)
    shutil.copytree(SOURCE, candidate)
    for relative in sorted(expected):
        target = candidate / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(OPENAI_METADATA / relative, target)
    for name in PORTABLE_FILES:
        shutil.copyfile(packaged_file(name), candidate / name)
    # OpenAI requires a square logo of at least 256 px; Claude uses a smaller
    # existing brand asset to stay below its aggregate unverified image limit.
    shutil.copyfile(
        OPENAI_METADATA / ".claude-plugin/icon.png", candidate / ".claude-plugin/icon.png"
    )


def https(value: object) -> bool:
    if not isinstance(value, str):
        return False
    parts = urlsplit(value)
    return parts.scheme == "https" and bool(parts.hostname) and not parts.username


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--require-ready", action="store_true")
    args = parser.parse_args()
    output = args.output.resolve()
    if output.is_relative_to(SOURCE.resolve()):
        parser.error("Output must be outside the plugin source directory")
    for item in SOURCE.rglob("*"):
        if item.is_symlink():
            raise ValueError("Submission source must not contain symlinks")
    manifest = json.loads(packaged_file("plugin.json").read_text())
    compatibility = json.loads((SOURCE / ".claude-plugin/plugin.json").read_text())
    assert manifest["name"] == compatibility["name"] == "deepagentlabs"
    assert manifest["version"] == compatibility["version"]
    assert re.fullmatch(r"\d+\.\d+\.\d+", manifest["version"])
    assert not (SOURCE / ".app.json").exists()
    for filename in ("plugin.json", ".claude-plugin/plugin.json", ".codex-plugin/plugin.json"):
        path = packaged_file(filename)
        if path.exists():
            data = json.loads(path.read_text())
            assert data.get("apps") is None
            assert data.get("extensions", {}).get("com.openai", {}).get("apps") is None
    settings = manifest["extensions"]["com.openai"]
    interface = settings["interface"]
    for key, maximum in (("displayName", 30), ("shortDescription", 30), ("developerName", 80)):
        assert 0 < len(interface[key]) <= maximum
    assert interface["category"] == "Developer Tools"
    for key in ("logo", "composerIcon"):
        path = (SOURCE / interface[key]).resolve()
        assert path.is_relative_to(SOURCE.resolve())
        overlay = OPENAI_METADATA / path.relative_to(SOURCE.resolve())
        data = (overlay if overlay.is_file() else path).read_bytes()
        assert data.startswith(b"\x89PNG\r\n\x1a\n") and len(data) <= 5 * 1024 * 1024
        width, height = struct.unpack(">II", data[16:24])
        assert (256 if key == "logo" else 48) <= width == height <= 4096
    cases = settings["review"]["test_cases"]
    assert len(cases["positive"]) == 5 and len(cases["negative"]) == 3
    for group, entries in cases.items():
        fields = ["description", "prompt"]
        if group == "positive":
            fields += ["tools_triggered", "expected_behavior"]
        for entry in entries:
            assert all(isinstance(entry[k], str) and entry[k].strip() for k in fields)
    assert len(list((SOURCE / "skills").glob("*/SKILL.md"))) == 4
    mcp = json.loads(packaged_file("mcp.json").read_text())
    endpoint = mcp["mcpServers"]["deepagentlabs"]["url"]
    assert endpoint == "https://mcp.deepagentlabs.io/mcp"
    assert "clientSecret" not in json.dumps(mcp) and "Authorization" not in json.dumps(mcp)
    missing = [
        "interface." + field
        for field in ("websiteURL", "supportURL", "privacyPolicyURL", "termsOfServiceURL")
        if not https(interface.get(field))
    ]
    if not https(settings["review"].get("demo_recording_url")):
        missing.append("review.demo_recording_url")
    output.mkdir(parents=True, exist_ok=False)
    candidate = output / "deepagentlabs"
    copy_candidate(candidate)
    archive = output / ("deepagentlabs-" + manifest["version"] + "-candidate.zip")
    with zipfile.ZipFile(archive, "w", compression=zipfile.ZIP_DEFLATED) as bundle:
        for item in sorted(candidate.rglob("*")):
            if item.is_file():
                bundle.write(item, item.relative_to(output))
    with zipfile.ZipFile(archive) as bundle:
        names = set(bundle.namelist())
        assert "deepagentlabs/plugin.json" in names
        assert "deepagentlabs/.claude-plugin/icon.png" in names
        assert len([name for name in names if name.endswith("/SKILL.md")]) == 4
        assert len([name for name in names if name.endswith("/agents/openai.yaml")]) == 4
        assert not any(".app.json" in name or "/submissions/" in name for name in names)
    digest = hashlib.sha256(archive.read_bytes()).hexdigest()
    (output / "SHA256SUMS").write_text(digest + "  " + archive.name + "\n")
    report = {
        "status": "Candidate prepared; not uploaded, submitted or published",
        "version": manifest["version"],
        "archive": archive.name,
        "sha256": digest,
        "local_structure_checks": "passed",
        "claude_source_files": check_claude_files(SOURCE),
        "claude_source_image_bytes": check_claude_image_budget(SOURCE),
        "missing_package_materials": missing,
        "manual_verifications_required": [
            "Fetch and inspect all four actual listing URLs and play back the demo URL",
            "Run review prompts in the intended host and inspect calls/results",
            "Verify dedicated reviewer access through secure portal fields",
            "Select the verified publisher and complete domain checks and scans",
            "Publisher must read and complete current legal/policy attestations",
            "Inspect the exact saved submission and authentication configuration",
        ],
        "ready_for_submission": False,
    }
    (output / "readiness.json").write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps(report, indent=2))
    if args.require_ready and missing:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
