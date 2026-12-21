"""Reviewed destination profiles. Repository text never selects a write path."""

import base64
import difflib
import hashlib
import re
from datetime import UTC, datetime

from .lesson_sync import MIRROR
from .prevention_runtime import digest

INFRA = "archerfutura/infraagent"
GRAPH = "archerfutura/modelgraphx"
SITE = "archerfutura/modelgraphxwebsite"

# Repository ID, digest of the reviewed path -> Git blob ID map, additional validators.
PROFILES = {
    INFRA: (1164705420, "be31d26c08b5f8bd609b5eb671c3e1c1ad7f6d750c253ff24893fabb1e8d24f6", ()),
    GRAPH: (
        1106552320,
        "16e6953e77a32ce1fdac079f2768795612d0f4247a7f507790b337fc34396652",
        (
            "docs/sessions/_TEMPLATE.md",
            "scripts/docs/check-session-doc.mjs",
            "scripts/docs/session-doc-rules.mjs",
        ),
    ),
    SITE: (
        1445309318,
        "8bce0d15ebd36d41de0c2a68647c52ebe42baa93498be532d0cbcf196e3fecd6",
        ("scripts/check-governance.mjs",),
    ),
}


class Destination:
    """Resolve fixed paths through the immutable base tree. Never follow links."""

    def __init__(self, repo, listing, fetch):
        self.root = "repos/" + repo
        self.trees = {"": listing}
        self.fetch = fetch

    async def entry(self, path, *, new=False):
        prefix = ""
        parts = path.split("/")
        for i, name in enumerate(parts):
            tree = self.trees[prefix]
            if tree.get("truncated"):
                raise ValueError("Incomplete destination tree.")
            matches = [x for x in tree["tree"] if x["path"].casefold() == name.casefold()]
            last = i == len(parts) - 1
            if last and new:
                if matches:
                    raise ValueError("A session record already exists. Review it separately.")
                return None
            if len(matches) != 1 or matches[0]["path"] != name:
                raise ValueError("Missing or ambiguous destination path: " + path)
            item = matches[0]
            oid = item["sha"]
            if not re.fullmatch("[a-f0-9]{40}", oid):
                raise ValueError("Invalid governance object ID.")
            if last:
                if item["type"] != "blob" or item["mode"] != "100644":
                    raise ValueError("Expected a regular destination file.")
                return item
            if item["type"] != "tree" or item["mode"] != "040000":
                raise ValueError("Unsafe document directory.")
            prefix += name + "/"
            if prefix not in self.trees:
                child = await self.fetch(self.root + "/git/trees/" + oid)
                if child.get("sha") != oid:
                    raise ValueError("Destination directory changed.")
                self.trees[prefix] = child

    async def read(self, path):
        item = await self.entry(path)
        if not 0 < item["size"] <= 2 * 1024 * 1024:
            raise ValueError("Invalid destination document size.")
        blob = await self.fetch(self.root + "/git/blobs/" + item["sha"])
        if (
            blob.get("sha") != item["sha"]
            or blob.get("encoding") != "base64"
            or blob.get("truncated")
        ):
            raise ValueError("Cannot verify destination document.")
        raw = base64.b64decode("".join(blob["content"].split()), validate=True)
        if len(raw) != item["size"] or b"\0" in raw:
            raise ValueError("Incomplete or binary destination document.")
        return raw.decode("utf-8")


def sections(entries):
    return "\n\n".join(f"## {title}\n\n{text}" for title, text in entries)


def graph_records(date, branch, head, summary, proof, path):
    help_note = "No Help impact because this JSON mirror adds no application behavior."
    check = "Compare the mirror checksum and lesson count with the reviewed export. Check for private details before merging."
    doc = (
        f"# Session: {date} — Lesson mirror\n\n"
        + sections(
            [
                (
                    "Metadata",
                    f"Branch `{branch}`. Base `{head}`. Draft awaiting review.",
                ),
                ("TL;DR", summary),
                (
                    "Problem statement and success criteria",
                    "Keep the reviewed registry export available without changing source lessons.",
                ),
                ("Architecture impact", "No runtime changes or executable rules."),
                ("Feature inventory (user-visible)", "No application features changed."),
                (
                    "Implementation map (developer-visible)",
                    f"Only `{MIRROR}` and this session record change.",
                ),
                ("Help documentation", help_note),
                ("Data model and persistence", "No migrations or database changes."),
                ("Testing", "Computed the export digest. Destination CI remains pending."),
                ("Delivery evidence", proof),
                (
                    "Decisions and rationale",
                    "Use a separate mirror to preserve the original source records.",
                ),
                (
                    "Known issues and follow-ups",
                    "Release and default-branch synchronization are unverified.",
                ),
                ("How to verify", check),
            ]
        )
        + "\n"
    )
    body = sections(
        [
            ("Summary", summary),
            (
                "Session Documentation",
                f"Included `{path}` for traceability. No substantive code changes.",
            ),
            ("Help Documentation", help_note),
            ("Features Developed", "None."),
            ("Fixes Delivered", "None."),
            ("Database and Migration Impact", "No migrations or database changes."),
            ("Compatibility (always live)", "No changes to running applications."),
            ("Breaking Changes", "None."),
            ("Validation and Test Plan", proof + "\n\n" + check),
            ("Risk and Impact", "Repository readers can see exported lessons."),
            ("Release Notes Draft", "Refresh the lesson mirror."),
            ("Labels", "Documentation."),
        ]
    )
    return doc, body


async def website_records(dest, before, date, branch, summary, proof, evidence):
    issue, build, test = evidence
    missing = ""
    if issue or build or test:
        if not (
            isinstance(issue, int)
            and issue > 0
            and build != test
            and all(re.fullmatch("[a-f0-9]{64}", v) for v in (build, test))
        ):
            raise ValueError(
                "Supply an issue number and distinct SHA-256 digests of both passing logs."
            )
        item = await dest.fetch(dest.root + f"/issues/{issue}")
        if item.get("number") != issue or item.get("state") != "open" or "pull_request" in item:
            raise ValueError("Choose an open issue in the destination repository.")
        if re.search(rf"^## +(?:#\d+ +)*#{issue}\b", before, re.M):
            raise ValueError("Existing issue handoff requires manual reconciliation.")
        verification = f"Publisher-attested passing logs (SHA-256) for npm run build `{build}` and npm test `{test}`. No page changes."
    else:
        issue = "[issue number required]"
        verification = "Build and test evidence required before approval."
        missing = "Supply --issue, --build-sha256 and --test-sha256 from passing website checks in a new terminal preview."
    doc = f"""## #{issue} — {date} — Lesson mirror

- **Branch** `{branch}`. Draft PR pending. The publisher uses Git objects without a local worktree.
- **Changes** {summary}
- **Verification** {verification} {proof}
- **Release** Pre-merge snapshot. No deployment.
- **Blockers** Owner review and destination CI remain outstanding.
- **Next** Review the lesson content, confirm the issue checklist and check CI before merging.
"""
    body = sections(
        [
            ("Work", f"Part of #{issue}\n\n{summary}"),
            ("Verification", verification + "\n\n" + proof),
            (
                "Documentation",
                "The mirror and handoff change no page standards or architectural decisions.",
            ),
            ("Lessons", "This export copies existing lessons. No new correction was made."),
            (
                "Handoff",
                f"See tasks/handoff.md for #{issue}. Await owner review and CI before release.",
            ),
        ]
    )
    return doc, body, missing


async def prepare_document(
    repo, repo_id, listing, fetch, sources, head, mirror, count, prefix, evidence
):
    expected, pin, extras = PROFILES[repo]
    if repo_id != expected:
        raise ValueError("Destination identity changed.")
    dest = Destination(repo, listing, fetch)
    for path in extras:
        sources[path] = (await dest.entry(path))["sha"]
    if digest(sources) != pin:
        raise ValueError("Destination policy changed. Review the publication profile again.")
    date = datetime.now(UTC).date().isoformat()
    checksum = hashlib.sha256(mirror.encode()).hexdigest()
    branch = prefix + digest([repo_id, head, date, checksum, evidence, pin])[:24]
    summary = f"Synchronize {count} lessons in `{MIRROR}` without enabling executable rules."
    proof = f"Mirror SHA-256 `{checksum}`."
    missing = ""
    if repo == GRAPH:
        path = f"docs/sessions/{date}_lesson-mirror-{checksum[:12]}.md"
        await dest.entry(path, new=True)
        before = ""
        after, body = graph_records(date, branch, head, summary, proof, path)
    else:
        path = "docs/claude/project-layout.md" if repo == INFRA else "tasks/handoff.md"
        before = await dest.read(path)
        if repo == INFRA:
            if MIRROR in before:
                raise ValueError("Existing mirror documentation requires manual reconciliation.")
            addition = f"The repository root contains `{MIRROR}`, the AgntSpace lesson export. It preserves source lessons and grants no execution permissions.\n"
            body = f"{summary}\n\nDocument the new root file in `{path}`. {proof}\n\nReview sensitive content and destination CI before merging."
        else:
            addition, body, missing = await website_records(
                dest, before, date, branch, summary, proof, evidence
            )
        nl = "\r\n" if "\r\n" in before else "\n"
        after = before + (nl if before.endswith("\n") else nl * 2) + addition.replace("\n", nl)
    patch = "".join(
        difflib.unified_diff(
            before.splitlines(True),
            after.splitlines(True),
            fromfile="a/" + path,
            tofile="b/" + path,
            n=0,
        )
    )
    return dict(path=path, content=after, patch=patch, body=body, branch=branch, missing=missing)
