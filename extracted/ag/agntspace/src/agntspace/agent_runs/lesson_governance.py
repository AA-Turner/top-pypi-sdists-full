"""Conservative, read-only checks of policy files at the proposed base tree."""

import asyncio
import base64
import re

DIRECTORIES = {".github", ".github/workflows", ".github/pull_request_template", "docs"}
DOCUMENTS = {
    "agents.md",
    "claude.md",
    "contributing.md",
    "governance.md",
    "session-governance.md",
    "session_wrap_up.md",
    "ai_instructions.md",
    "pull_request_template.md",
    "copilot-instructions.md",
}
MAX_BYTES = 4 * 1024 * 1024
NOTICE = "Check custom hooks and external rules separately. Only the mirror is in scope."


def requirements(text, creating):
    """Report evidence for owner review without interpreting or executing instructions."""
    words = " ".join(text.lower().replace("**", "").replace("`", "").split())
    if re.search(r"check_session_refs\.py|session[-_]governance", words):
        yield "Check the session handoff and dated history requirements."
    if re.search(
        r"last session|session handoff|\bgovernance:check|update (?:the |your )?handoff|check[-_]handoff|tasks/handoff\.md",
        words,
    ):
        yield "Review the session handoff before publishing."
    if re.search(r"check_wrapup\.py|wrapup\.md|wrap-up before every push", words):
        yield "Check the required wrap-up before pushing."
    if "docs/development_log.md" in words and "docs/handover.md" in words:
        yield "Review the dated development log and handover updates."
    if re.search(
        r"check-session\.mjs|session[- ]documentation|docs:session:check|docs/sessions/", words
    ):
        yield "Check whether the session documentation gate applies to this mirror."
    if re.search(r"session_wrap_up|wrap-up rule|lessons learned are part of every change", words):
        yield "Review documentation and lesson updates or explain why they are unchanged."
    if creating and re.search(r"project-layout\.md.{0,100}new files", words):
        yield "Check the project layout update for a new file."
    if re.search(
        r"before (?:you )?(?:open(?:ing)? |submit(?:ting)? )?(?:a |the )?(?:pull request|pr)\b.{0,160}(?:build|test|evidence)",
        words,
    ):
        yield "Verify the required checks and PR evidence before opening a draft."
    if re.search(
        r"(?:add|update|append|include|record|write)\b.{0,60}"
        r"(?:handoff|handover|history entry|changelog\.md|tasks/todo\.md)"
        r"|(?:check|verify)[-_](?:session|governance|wrapup|changelog)"
        r"|(?:(?:every|each) (?:pr\b|pull request|push|commit|change)|must|required"
        r"|before (?:each |every )?(?:push|commit))[^.!?]{0,100}"
        r"(?:handoff|handover|wrap.up|changelog|\.md\b)"
        r"|(?:handoff|handover|changelog|wrap.up|\.md\b).{0,40}(?:is required|must be updated)",
        words,
    ):
        yield "Review the additional documentation or handoff requirement."


def evidence(text):
    """Show likely supporting records, leaving unrelated links out of the preview."""
    markdown = re.compile(r"(?<![\w./-])(?:[\w.-]+/)*[\w.<>-]+\.md\b", re.I)
    paths = markdown.findall(text)
    relevant = re.compile(
        r"handoff|handover|wrap[_-]?up|changelog|history|development_log|sessions?/|"
        r"project-layout|todo\.md|lessons_learned|backlog\.md",
        re.I,
    )
    specific = {path for path in paths if relevant.search(path)}
    for line in text.splitlines():
        if re.search(r"\b(?:must|required|every pr|each pr)\b", line, re.I):
            specific.update(markdown.findall(line))
    return sorted(specific)[:20]


async def inspect_governance(root, listing, fetch, *, creating, sources=None):
    documents = {}
    total = 0

    async def walk(prefix, tree):
        nonlocal total
        if tree.get("truncated") or not isinstance(tree.get("tree"), list):
            raise ValueError("Incomplete governance tree. Publication stopped.")
        for item in tree["tree"]:
            name = item["path"]
            path = prefix + name
            lower = path.lower()
            directory = lower in DIRECTORIES
            if not directory and not (
                name.lower() in DOCUMENTS
                or (prefix.lower() == ".github/workflows/" and lower.endswith((".yaml", ".yml")))
                or prefix.lower() == ".github/pull_request_template/"
            ):
                continue
            oid = item.get("sha", "")
            if not re.fullmatch("[0-9a-f]{40}", oid):
                raise ValueError("Invalid governance object ID.")
            if directory:
                if item["type"] != "tree" or item["mode"] != "040000":
                    raise ValueError("Unsafe governance directory.")
                subtree = await fetch(root + "/git/trees/" + oid)
                if subtree.get("sha") != oid:
                    raise ValueError("Unexpected governance tree.")
                await walk(path + "/", subtree)
            else:
                if item["type"] != "blob" or item["mode"] not in ("100644", "100755"):
                    raise ValueError("Unsafe governance file.")
                size = item["size"]
                total += size
                if not 0 <= size <= 524288 or total > MAX_BYTES or len(documents) >= 100:
                    raise ValueError("Governance scan limit exceeded. Review manually.")
                documents[path] = (oid, size)

    async def read(path):
        oid, size = documents[path]
        blob = await fetch(root + "/git/blobs/" + oid)
        if blob.get("sha") != oid or blob.get("encoding") != "base64" or blob.get("truncated"):
            raise ValueError("Cannot verify pinned governance file.")
        raw = base64.b64decode("".join(blob["content"].split()), validate=True)
        if len(raw) != size or b"\0" in raw:
            raise ValueError("Incomplete or binary governance file.")
        text = raw.decode("utf-8-sig")
        reasons = list(requirements(text, creating))
        if reasons:
            return dict(source=path, reasons=reasons, references=evidence(text))

    await walk("", listing)
    if sources is not None:
        sources.update({path: item[0] for path, item in documents.items()})
    checked = sorted(documents)
    findings = []
    for start in range(0, len(checked), 4):
        batch = await asyncio.gather(*(read(p) for p in checked[start : start + 4]))
        findings.extend(result for result in batch if result)
    return dict(blocked=bool(findings), checked=checked, findings=findings, notice=NOTICE)
