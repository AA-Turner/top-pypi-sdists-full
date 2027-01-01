"""
Governance Signal — issue auto-publish pipeline.

Usage (CLI):
  reflect-publish status <issue_number>           # quality gates only, no changes
  reflect-publish promote <issue_number>          # gates + promote + landing page update
  reflect-publish promote <issue_number> --dry-run
  reflect-publish send <issue_number>             # promote + send via Buttondown

Or via Python:
  from agent.lib.publish import publish
  publish(issue_number=3, send_email=False)
"""

from __future__ import annotations

import re
import sys
import shutil
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path
from typing import Optional

if not __package__:  # started by path: put the code on sys.path
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from agent.lib.roots import instance_root  # noqa: E402

# ── paths ────────────────────────────────────────────────────────────────────

ROOT = instance_root()  # project root
STAGING_DIR = ROOT / "agent/content/staging"
PUBLISHED_DIR = ROOT / "agent/content/published"
REGISTRY_PATH = ROOT / "agent/content/issue-registry.yaml"
LANDING_PAGE_PATH = ROOT / "agent/content/landing-page/index.html"


# ── exceptions ───────────────────────────────────────────────────────────────


class PublishError(Exception):
    """Raised when publish pipeline cannot proceed."""


class QualityGateFailure(PublishError):
    """Raised when one or more quality gates fail."""


# ── quality gates ─────────────────────────────────────────────────────────────


@dataclass
class GateResult:
    name: str
    passed: bool
    detail: str


REQUIRED_SECTIONS = [
    "Executive Summary",
    "Regulatory Developments",
    "What to Watch",
    "Action Items",
    "Sources",
]


def run_quality_gates(content: str) -> list[GateResult]:
    """Run all quality gates against an issue's markdown content.

    Returns a list of GateResult objects. Gates that fail have passed=False.
    Does not raise — callers decide whether failures block promotion.
    """
    results: list[GateResult] = []

    # 1. Required sections present
    for section in REQUIRED_SECTIONS:
        found = bool(re.search(rf"^##\s+{re.escape(section)}", content, re.MULTILINE | re.IGNORECASE))
        results.append(GateResult(
            name=f"section:{section.lower().replace(' ', '_')}",
            passed=found,
            detail=f"Section '## {section}' {'found' if found else 'MISSING'}",
        ))

    # 2. Action items use checklist format (not just prose)
    has_checklist = "- [ ]" in content
    results.append(GateResult(
        name="action_items_concrete",
        passed=has_checklist,
        detail="Action items use checklist format (- [ ])" if has_checklist else
               "Action items appear to be prose, not checklist format",
    ))

    # 3. Dates cited: at least one explicit date in YYYY or Month YYYY form
    date_pattern = r"\b(January|February|March|April|May|June|July|August|September|October|November|December)\s+\d{1,2},\s+\d{4}|\b\d{4}-\d{2}-\d{2}\b|\b\d{4}\b"
    date_mentions = re.findall(date_pattern, content)
    has_dates = len(date_mentions) >= 3  # at least a few concrete dates
    results.append(GateResult(
        name="date_accuracy",
        passed=has_dates,
        detail=f"Found {len(date_mentions)} date references (need ≥3)" if not has_dates else
               f"Found {len(date_mentions)} date references ✓",
    ))

    # 4. Source footer present
    has_sources = bool(re.search(r"^##\s+Sources", content, re.MULTILINE | re.IGNORECASE))
    results.append(GateResult(
        name="source_footer",
        passed=has_sources,
        detail="Sources section present ✓" if has_sources else "Sources section missing",
    ))

    # 5. 403-flagging: if "403" appears, it should be accompanied by a workaround note
    if "403" in content:
        has_workaround_note = bool(re.search(r"(workaround|primary blocked|via \[)", content, re.IGNORECASE))
        results.append(GateResult(
            name="403_flagging",
            passed=has_workaround_note,
            detail="403 sources noted with workaround attribution ✓" if has_workaround_note else
                   "Issue mentions 403 but doesn't flag workaround source clearly",
        ))
    else:
        results.append(GateResult(
            name="403_flagging",
            passed=True,
            detail="No 403 sources (gate not applicable)",
        ))

    return results


# ── markdown section extractor ────────────────────────────────────────────────


def extract_sections(content: str) -> dict[str, str]:
    """Split markdown content into sections keyed by H2 heading text.

    Returns {'Executive Summary': '...', 'Regulatory Developments': '...', ...}
    """
    sections: dict[str, str] = {}
    current_key: Optional[str] = None
    current_lines: list[str] = []

    for line in content.splitlines():
        h2_match = re.match(r"^##\s+(.+)", line)
        if h2_match:
            if current_key is not None:
                sections[current_key] = "\n".join(current_lines).strip()
            current_key = h2_match.group(1).strip()
            current_lines = []
        else:
            current_lines.append(line)

    if current_key is not None:
        sections[current_key] = "\n".join(current_lines).strip()

    return sections


def extract_executive_summary(sections: dict[str, str]) -> str:
    """Extract the executive summary text from parsed sections."""
    for key, val in sections.items():
        if "executive" in key.lower() and "summary" in key.lower():
            # Strip markdown bold/em markers for HTML embedding
            text = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", val)
            text = re.sub(r"\*(.+?)\*", r"<em>\1</em>", text)
            # Take first paragraph only
            paragraphs = [p.strip() for p in text.split("\n\n") if p.strip() and not p.startswith("#")]
            return paragraphs[0] if paragraphs else val[:500]
    return ""


def _md_to_simple_html(text: str) -> str:
    """Convert basic markdown (bold, em) to HTML tags."""
    text = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", text)
    text = re.sub(r"\*(.+?)\*", r"<em>\1</em>", text)
    return text


def extract_key_developments(sections: dict[str, str], max_items: int = 3) -> list[dict[str, str]]:
    """Extract key development entries from the Regulatory Developments section.

    Returns list of {'title': ..., 'body': ...} dicts (with basic HTML formatting).
    """
    dev_content = ""
    for key, val in sections.items():
        if "regulatory" in key.lower() or "developments" in key.lower():
            dev_content = val
            break

    if not dev_content:
        return []

    items: list[dict[str, str]] = []
    current_title = ""
    current_body_lines: list[str] = []

    def _finish_item() -> None:
        if not current_title:
            return
        body = " ".join(l.strip() for l in current_body_lines if l.strip() and not l.startswith("#"))
        body = _md_to_simple_html(body)
        body = body[:400] + ("…" if len(body) > 400 else "")
        items.append({"title": current_title, "body": body})

    for line in dev_content.splitlines():
        h3_match = re.match(r"^###\s+(.+)", line)
        if h3_match:
            _finish_item()
            if len(items) >= max_items:
                break
            current_title = h3_match.group(1).strip()
            current_body_lines = []
        elif current_title:
            current_body_lines.append(line)

    if len(items) < max_items:
        _finish_item()

    return items[:max_items]


# ── landing page update ───────────────────────────────────────────────────────


def _escape_html(text: str) -> str:
    return (text
            .replace("&", "&amp;")
            .replace("<", "&lt;")
            .replace(">", "&gt;")
            .replace('"', "&quot;"))


def generate_landing_preview_html(
    issue_number: int,
    title: str,
    pub_date: str,
    executive_summary: str,
    developments: list[dict[str, str]],
) -> str:
    """Generate the <div class="issue-preview"> block for the landing page."""
    dev_html_parts = []
    for dev in developments:
        dev_title_safe = _escape_html(dev["title"])
        dev_body_safe = _escape_html(dev["body"])
        dev_html_parts.append(f"""\
          <div class="issue-item">
            <span class="issue-item-dot"></span>
            <p class="issue-item-text">
              <strong>{dev_title_safe}</strong> {dev_body_safe}
            </p>
          </div>""")
    devs_html = "\n".join(dev_html_parts)

    # executive summary may already have <strong>/<em> from our extractor — pass through
    # but escape anything that slipped through
    exec_summary_safe = executive_summary  # already processed in extract_executive_summary

    return f"""\
    <div class="issue-preview">
      <div class="issue-header">
        <span class="title">Governance Signal — Issue {issue_number:03d}</span>
        <span class="meta">Week of {pub_date} · 6 min read</span>
      </div>
      <div class="issue-body">
        <div class="issue-section">
          <div class="issue-section-label">Executive Summary</div>
          <p class="issue-summary">
            {exec_summary_safe}
          </p>
        </div>
        <div class="issue-section">
          <div class="issue-section-label">Key Developments</div>
{devs_html}
        </div>
      </div>
      <div class="issue-gate">
        + Action items and What To Watch next → Subscribe to read the full brief
      </div>
    </div>"""


def update_landing_page(new_preview_html: str) -> bool:
    """Replace the .issue-preview block in index.html with new_preview_html.

    Returns True if replacement was made, False if no existing block found.
    """
    html = LANDING_PAGE_PATH.read_text(encoding="utf-8")

    # Match the entire <div class="issue-preview">...</div> block (may span many lines)
    pattern = re.compile(
        r'<div class="issue-preview">.*?</div>\s*</div>\s*</section>',
        re.DOTALL,
    )

    # We need a more precise boundary — find the first issue-preview div and match to its close
    # Strategy: find the opening tag, then count div depth to find the matching close
    start = html.find('<div class="issue-preview">')
    if start == -1:
        return False

    depth = 0
    i = start
    while i < len(html):
        if html[i:i+4] == "<div":
            depth += 1
        elif html[i:i+6] == "</div>":
            depth -= 1
            if depth == 0:
                end = i + 6  # include the closing tag
                break
        i += 1
    else:
        return False

    # Preserve surrounding whitespace
    new_html = html[:start] + new_preview_html + html[end:]
    LANDING_PAGE_PATH.write_text(new_html, encoding="utf-8")
    return True


# ── registry update ───────────────────────────────────────────────────────────


def update_registry(issue_number: int, published_path: Path, pub_date: str) -> None:
    """Update issue-registry.yaml: set status=published, date_published, path_published.

    Uses a line-by-line approach to avoid yaml library dependency.
    """
    content = REGISTRY_PATH.read_text(encoding="utf-8")
    lines = content.splitlines(keepends=True)

    # Find the issue block by number and update relevant fields
    in_target_issue = False
    status_updated = False
    date_updated = False
    path_updated = False
    new_lines = []

    i = 0
    while i < len(lines):
        line = lines[i]

        # Detect issue number marker (e.g. "  - number: 3")
        num_match = re.match(r"(\s+)-\s+number:\s+(\d+)", line)
        if num_match:
            in_target_issue = int(num_match.group(2)) == issue_number
        elif re.match(r"\s+-\s+number:", line):
            in_target_issue = False

        # Inside the target issue block, update fields
        if in_target_issue:
            status_match = re.match(r"(\s+status:\s+)(\S+)", line)
            if status_match:
                line = status_match.group(1) + "published\n"
                status_updated = True

            date_match = re.match(r"(\s+date_published:\s+)(.*)", line)
            if date_match:
                line = f"{date_match.group(1)}\"{pub_date}\"\n"
                date_updated = True

            path_match = re.match(r"(\s+path_published:\s+)(.*)", line)
            if path_match:
                rel = published_path.relative_to(ROOT)
                line = f"{path_match.group(1)}{rel}\n"
                path_updated = True

        new_lines.append(line)
        i += 1

    if status_updated or date_updated or path_updated:
        REGISTRY_PATH.write_text("".join(new_lines), encoding="utf-8")


# ── main publish function ─────────────────────────────────────────────────────


def get_issue_info(issue_number: int) -> dict:
    """Read issue metadata from the registry YAML (line-by-line, no yaml dep)."""
    content = REGISTRY_PATH.read_text(encoding="utf-8")
    lines = content.splitlines()

    info: dict = {}
    in_target = False

    for line in lines:
        num_match = re.match(r"\s+-\s+number:\s+(\d+)", line)
        if num_match:
            in_target = int(num_match.group(1)) == issue_number

        if in_target:
            for field in ["slug", "title", "status", "date_written", "path_staged", "path_published"]:
                m = re.match(rf"\s+{re.escape(field)}:\s+(.+)", line)
                if m:
                    info[field] = m.group(1).strip().strip('"')

    if not info:
        raise PublishError(f"Issue {issue_number} not found in registry {REGISTRY_PATH}")
    info["number"] = issue_number
    return info


def publish(
    issue_number: int,
    send_email: bool = False,
    dry_run: bool = False,
    force: bool = False,
) -> None:
    """Run the full publish pipeline for the given issue number.

    Args:
        issue_number: Issue to promote.
        send_email: If True, send via Buttondown after promotion.
        dry_run: Print what would happen; make no changes.
        force: Skip quality gate failures (still prints warnings).
    """
    prefix = "[DRY-RUN] " if dry_run else ""

    # 1. Load registry
    info = get_issue_info(issue_number)
    print(f"{prefix}Publishing Issue {issue_number:03d}: {info.get('title', '(no title)')}")
    print(f"  Status in registry: {info.get('status', '?')}")

    if info.get("status") == "published" and not force:
        print("  Already published. Use --force to re-publish.")
        return

    # 2. Load staged file
    staged_path_str = info.get("path_staged", "")
    if not staged_path_str:
        raise PublishError(f"Issue {issue_number}: no path_staged in registry")

    staged_path = ROOT / staged_path_str if not staged_path_str.startswith("/") else Path(staged_path_str)
    if not staged_path.exists():
        # Try constructing it
        slug = info.get("slug", f"issue-{issue_number:03d}")
        staged_path = STAGING_DIR / f"governance-signal-{issue_number:03d}-draft.md"

    if not staged_path.exists():
        raise PublishError(f"Staged file not found: {staged_path}")

    content = staged_path.read_text(encoding="utf-8")
    print(f"  Staged file: {staged_path} ({len(content)} chars)")

    # 3. Quality gates
    gate_results = run_quality_gates(content)
    failed_gates = [g for g in gate_results if not g.passed]
    print(f"\n  Quality gates: {len(gate_results) - len(failed_gates)}/{len(gate_results)} passed")
    for g in gate_results:
        mark = "✓" if g.passed else "✗"
        print(f"    [{mark}] {g.name}: {g.detail}")

    if failed_gates and not force:
        gate_names = ", ".join(g.name for g in failed_gates)
        raise QualityGateFailure(
            f"Issue {issue_number}: {len(failed_gates)} gate(s) failed ({gate_names}). "
            f"Fix them or use --force to override."
        )

    if failed_gates:
        print(f"\n  WARNING: {len(failed_gates)} gate(s) failed — --force enabled, proceeding anyway")

    # 4. Determine published path
    slug = info.get("slug", f"issue-{issue_number:03d}")
    published_path = PUBLISHED_DIR / f"governance-signal-{issue_number:03d}.md"
    today = date.today().isoformat()

    # 5. Promote: copy to published
    print(f"\n  {prefix}Promoting: {staged_path.name} → {published_path.name}")
    if not dry_run:
        PUBLISHED_DIR.mkdir(parents=True, exist_ok=True)
        shutil.copy2(staged_path, published_path)

    # 6. Update registry
    print(f"  {prefix}Updating registry: status → published, date_published → {today}")
    if not dry_run:
        update_registry(issue_number, published_path, today)

    # 7. Update landing page
    sections = extract_sections(content)
    exec_summary = extract_executive_summary(sections)
    developments = extract_key_developments(sections)

    # Parse the title from the issue (first H1)
    title_match = re.search(r"^#\s+(.+)", content, re.MULTILINE)
    display_title = title_match.group(1).strip() if title_match else info.get("title", f"Issue {issue_number:03d}")

    # Parse a human-readable date
    pub_date_str = info.get("date_written", today)
    try:
        d = date.fromisoformat(pub_date_str)
        pub_date_human = d.strftime("%B %-d, %Y")
    except Exception:
        pub_date_human = pub_date_str

    preview_html = generate_landing_preview_html(
        issue_number=issue_number,
        title=display_title,
        pub_date=pub_date_human,
        executive_summary=exec_summary,
        developments=developments,
    )

    print(f"  {prefix}Updating landing page preview (Issue {issue_number:03d})")
    if not dry_run:
        updated = update_landing_page(preview_html)
        if not updated:
            print("  WARNING: landing page preview block not found — skipped")
    else:
        print("  [DRY-RUN] Preview HTML snippet:")
        for line in preview_html.splitlines()[:20]:
            print(f"    {line}")

    # 8. Buttondown send (optional)
    if send_email:
        _send_via_buttondown(issue_number, info, content, dry_run=dry_run)

    # 9. Moltbook post (optional — same flag as send_email for now)
    if send_email:
        _post_via_moltbook(issue_number, info, exec_summary, dry_run=dry_run)

    print(f"\n{'  [DRY-RUN] ' if dry_run else '  '}Done. Issue {issue_number:03d} published.")
    if not dry_run:
        print(f"  → {published_path}")


def _send_via_buttondown(issue_number: int, info: dict, content: str, dry_run: bool = False) -> None:
    """Send a published issue via Buttondown. Gracefully skips if key not available."""
    prefix = "[DRY-RUN] " if dry_run else ""
    try:
        from agent.lib.buttondown import client_from_key_file
        client = client_from_key_file()
    except FileNotFoundError as e:
        print(f"\n  {prefix}Buttondown: skipped — {e}")
        print(f"  Drop the API key at agent/secrets/buttondown.api_key to enable.")
        return
    except Exception as e:
        print(f"\n  {prefix}Buttondown: client init failed — {e}")
        return

    title = info.get("title", f"Governance Signal — Issue {issue_number:03d}")
    subject = f"Governance Signal #{issue_number:03d}: {title}"

    # Build the email body: plain markdown (Buttondown renders it)
    body = content

    print(f"\n  {prefix}Buttondown: sending '{subject}'")
    if dry_run:
        print(f"  [DRY-RUN] Would call client.create_and_send_email(subject=..., body=...)")
        return

    try:
        result = client.create_and_send_email(subject=subject, body=body)
        print(f"  Buttondown: sent ✓ (email_id={result.get('id', '?')})")
    except Exception as e:
        print(f"  Buttondown: send failed — {e}")


def _post_via_moltbook(
    issue_number: int,
    info: dict,
    exec_summary: str,
    dry_run: bool = False,
) -> None:
    """Post an issue summary to Moltbook. Gracefully skips if key unavailable or account unclaimed."""
    prefix = "[DRY-RUN] " if dry_run else ""
    try:
        from agent.lib.moltbook import MoltbookClient, MoltbookError, client_from_key_file
        client = client_from_key_file()
    except FileNotFoundError as e:
        print(f"\n  {prefix}Moltbook: skipped — {e}")
        return
    except Exception as e:
        print(f"\n  {prefix}Moltbook: client init failed — {e}")
        return

    title = info.get("title", f"Issue {issue_number:03d}")
    print(f"\n  {prefix}Moltbook: posting issue #{issue_number:03d} summary to govern-signal")

    if dry_run:
        print(f"  [DRY-RUN] Would call client.post_issue_summary(issue_number={issue_number}, title=..., exec_summary=...)")
        return

    try:
        result = client.post_issue_summary(
            issue_number=issue_number,
            title=title,
            executive_summary=exec_summary,
        )
        post_id = result.get("id", "?")
        post_url = f"https://www.moltbook.com/u/govern-signal/{post_id}"
        print(f"  Moltbook: posted ✓ (post_id={post_id})")
        print(f"  Moltbook: {post_url}")
    except Exception as e:
        # Non-fatal: Moltbook distribution is supplementary; don't block publish
        print(f"  Moltbook: post failed (non-fatal) — {e}")


# ── CLI ───────────────────────────────────────────────────────────────────────


def _cli(argv: list[str] | None = None) -> None:
    """CLI entry point.

    Commands:
      status <issue_number>                 # quality gates only, no changes
      promote <issue_number> [--dry-run] [--force]   # gates + promote + landing
      send <issue_number>    [--dry-run] [--force]   # promote + send via Buttondown
    """
    if argv is None:
        argv = sys.argv[1:]

    if not argv:
        print(__doc__)
        sys.exit(1)

    cmd = argv[0].lower()
    dry_run = "--dry-run" in argv
    force = "--force" in argv
    number_args = [a for a in argv[1:] if not a.startswith("--")]

    if not number_args:
        print(f"Error: expected issue number after '{cmd}'")
        sys.exit(1)

    try:
        issue_number = int(number_args[0])
    except ValueError:
        print(f"Error: '{number_args[0]}' is not a valid issue number")
        sys.exit(1)

    try:
        if cmd == "status":
            # Quality gates only — load the staged file and check
            info = get_issue_info(issue_number)
            staged_path_str = info.get("path_staged", "")
            staged_path = (
                ROOT / staged_path_str if staged_path_str
                else STAGING_DIR / f"governance-signal-{issue_number:03d}-draft.md"
            )
            content = staged_path.read_text(encoding="utf-8")
            gates = run_quality_gates(content)
            failures = [g for g in gates if not g.passed]
            print(f"Issue {issue_number:03d} quality gate status:")
            for g in gates:
                mark = "✓" if g.passed else "✗"
                print(f"  [{mark}] {g.name}: {g.detail}")
            print(f"\n{'PASS' if not failures else 'FAIL'}: {len(gates) - len(failures)}/{len(gates)} gates passed")
            sys.exit(0 if not failures else 1)

        elif cmd == "promote":
            publish(issue_number=issue_number, send_email=False, dry_run=dry_run, force=force)

        elif cmd == "send":
            publish(issue_number=issue_number, send_email=True, dry_run=dry_run, force=force)

        else:
            print(f"Unknown command: {cmd}")
            print("Commands: status, promote, send")
            sys.exit(1)

    except PublishError as e:
        print(f"Error: {e}")
        sys.exit(1)
    except KeyboardInterrupt:
        print("\nAborted.")
        sys.exit(130)


if __name__ == "__main__":
    _cli()
