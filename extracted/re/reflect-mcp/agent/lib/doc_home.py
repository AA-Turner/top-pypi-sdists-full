# <!-- @scry.entry
# id: code.doc-home-sorting-rule~c1500108
# kind: code
# status: active
# weight: 0.85
# tags:
#   - "topic:code-instance-split"
#   - "code-instance-split"
#   - "topic:doc-home"
#   - "doc-home"
#   - "scope:substrate"
#   - "substrate"
# summary: >
#   The sorting rule of the code and instance split: whether a design,
#   spec, lesson or pattern belongs in reflect's code repo or stays on
#   the instance, which question decided it and where it goes. Reads the
#   markers from the files, not the scry database. Run as
#   bin/reflect-doc-home. Every lesson goes to agent/lessons/; other docs
#   keep their path. Also: reflect-doc-home, doc_home.py, sorting rule,
#   stage one, stage two, exceptions.md, moved-docs.tsv, report quotes,
#   one scry id at two roots, CS10.
# rationale: >
#   The migration lists and the answer for one new doc come from the same
#   code, so the rule and the lists cannot disagree.
# applies: >
#   deciding where a doc about reflect belongs, making the lists for the
#   cutover, checking why a doc is listed for the code repo
# seeded_questions:
#   - "Does this doc go in the code repo or stay on the instance?"
#   - "reflect-doc-home sorting rule"
#   - "moved-docs.tsv exceptions.md generator"
# @scry.entry.end -->
"""Where a doc belongs after the code and instance split.

The rule is section 3.4.2 of design.reflect-code-instance-split~f307097c,
with two changes from design.layout-split-placement-synthesis~e2d4fde4:
every lesson's destination is ``agent/lessons/``, and lessons found under
``agent/runtime/tracks/`` are sorted too.

The questions, in order; the first yes decides:

  Q0  not a design, spec, lesson or pattern in a sorted folder -> instance
  Q1  needed: the code names it, or a doc already needed does   -> code, one
  Q2  a record, or about another project                        -> instance
  Q3  active and about reflect's software                       -> code, two
  Q4  anything else                                             -> instance
"""
from __future__ import annotations

import posixpath
import re
import subprocess
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path

import yaml

DOC_FOLDERS = tuple(
    f"agent/{name}" for name in
    ("design", "specs", "lessons", "patterns", "docs", "research", "content")
)
DOC_KINDS = ("design", "spec", "lesson", "pattern")
LESSON_HOME = "agent/lessons"
TRACKS = "agent/runtime/tracks/"

# The files the code repo holds (design section 3.1) that can name a doc.
_CODE_PATHSPECS = (
    "agent/__init__.py", "agent/lib", "agent/cli", "agent/mcp",
    "agent/dashboard", ":(glob)agent/runtime/*.py", "agent/runtime/benchmark",
    "agent/runtime/cost_aggregator", "agent/runtime/cost_estimator",
    "agent/runtime/deliverable", "agent/runtime/hooks", "agent/runtime/lib",
    "agent/runtime/scripts", "agent/runtime/tests", "agent/runtime/systemd",
    "tests", "agent/tests", "conftest.py", "bin", "dashboard-ui", "docs",
)
# docs/ files the wheel leaves out as records of this box.
_INSTANCE_DOCS = ("docs/opinions/", "docs/estimates/")
# Design 3.2: identity files stay with the instance although the code names
# their paths.  prompt.py reads this one from the instance root into every
# wake.
_INSTANCE_IDENTITY = ("agent/design/reflection.md",)

_REFLECT_SCOPES = frozenset(
    f"scope:{n}" for n in (
        "substrate", "runtime", "dashboard", "dashboard-ui", "reflect",
        "reflect-mcp", "cli", "tui", "reflect-worker",
    )
)
_INSTANCE_SCOPES = frozenset(("scope:architect", "scope:all-tracks", "scope:reflection"))
_DEAD_STATUS = frozenset(("draft", "proposed", "superseded", "rejected", "deprecated"))
_OPEN_LIFECYCLE = frozenset(("proposed", "open", "rejected"))

_ID_RE = re.compile(r"\b[a-z]+\.[A-Za-z0-9_.-]*[A-Za-z0-9_-]~[0-9A-Za-z]{4,}")
_PATH_RE = re.compile(
    r"(?<![\w.-])(?:agent/(?:design|specs|lessons|patterns|docs|research|content)"
    r"|(?:design|specs|lessons|patterns))/[A-Za-z0-9_.~/-]*\.md"
)
_MARKER_RE = re.compile(
    r"^[ \t]*(?:<!--|#|//)?[ \t]*@scry\.entry[ \t]*\n(.*?)^[^\n]*@scry\.entry\.end",
    re.S | re.M,
)


@dataclass
class Doc:
    path: str
    id: str = ""
    kind: str = ""
    status: str = ""
    lifecycle: str = ""
    tags: frozenset = frozenset()
    links: tuple = ()  # ids in depends_on, implements, supersedes
    text: str = field(default="", repr=False)


@dataclass
class Verdict:
    path: str
    home: str  # "code" or "instance"
    question: str
    reason: str
    destination: str
    stage: str  # "one", "two" or "" (does not move to the code repo)


def parse_doc(path: str, text: str) -> Doc:
    """The first scry entry marker of *text*; an unmarked file has no kind."""
    doc = Doc(path=path, text=text)
    match = _MARKER_RE.search(text[:20000])
    if not match:
        return doc
    block = match.group(1)
    lines = block.splitlines()
    if lines and lines[0].lstrip().startswith("#"):
        block = "\n".join(re.sub(r"^[ \t]*# ?", "", line) for line in lines)
    try:
        meta = yaml.safe_load(block)
    except yaml.YAMLError:
        # A marker that does not parse still has a readable id and kind.
        meta = dict(re.findall(r"^(id|kind|status):[ \t]*(\S+)", block, re.M))
    if not isinstance(meta, dict):
        return doc
    extras = meta.get("extras") if isinstance(meta.get("extras"), dict) else {}
    links = []
    for key in ("depends_on", "implements", "supersedes"):
        value = meta.get(key) or []
        links.extend([value] if isinstance(value, str) else value)
    tags = meta.get("tags") or []
    doc.id = str(meta.get("id") or "")
    doc.kind = str(meta.get("kind") or "")
    doc.status = str(meta.get("status") or "")
    doc.lifecycle = str(extras.get("lifecycle") or meta.get("lifecycle") or "")
    doc.tags = frozenset(str(t) for t in tags) if isinstance(tags, list) else frozenset()
    doc.links = tuple(str(v).split("#")[0] for v in links)
    return doc


def _git(root: Path, *args: str) -> str | None:
    if not (root / ".git").exists():
        return None
    out = subprocess.run(
        ["git", "-C", str(root), *args], capture_output=True, text=True,
        errors="replace", timeout=300,
    )
    return out.stdout if out.returncode in (0, 1) else None


def _list_files(root: Path, pathspecs: tuple) -> list[str]:
    listed = _git(root, "ls-files", "-z", "--cached", "--others",
                  "--exclude-standard", "--", *pathspecs)
    if listed is not None:
        return sorted({p for p in listed.split("\0") if p and (root / p).is_file()})
    found: set[str] = set()
    for spec in pathspecs:
        spec = spec.removeprefix(":(glob)")
        base = root / spec
        matches = root.glob(spec) if "*" in spec else [base]
        for match in matches:
            files = match.rglob("*") if match.is_dir() else [match]
            found.update(str(f.relative_to(root)) for f in files
                         if f.is_file() and "__pycache__" not in f.parts)
    return sorted(found)


def _read(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return ""


def load_docs(root: Path) -> dict[str, Doc]:
    """Every Markdown file the rule may have to answer for, by path."""
    paths = [p for p in _list_files(root, DOC_FOLDERS) if p.endswith(".md")]
    lessons = _git(root, "grep", "-l", "-z", "--untracked", "-E",
                   "^kind: *lesson", "--", TRACKS.rstrip("/"))
    if lessons is None:
        lessons = "\0".join(
            p for p in _list_files(root, (TRACKS.rstrip("/"),))
            if p.endswith(".md") and re.search(r"^kind: *lesson", _read(root / p), re.M)
        )
    paths += [p for p in lessons.split("\0") if p.endswith(".md")]
    return {p: parse_doc(p, _read(root / p)) for p in paths if (root / p).is_file()}


def code_citations(code: Path) -> tuple[set[str], set[str]]:
    """(scry ids, doc paths) named by a file the code repo holds."""
    ids: set[str] = set()
    paths: set[str] = set()
    for rel in _list_files(code, _CODE_PATHSPECS):
        if rel.startswith(_INSTANCE_DOCS) or "node_modules/" in rel or "/ui_dist/" in rel:
            continue
        text = _read(code / rel)
        ids.update(_ID_RE.findall(text))
        for found in _PATH_RE.findall(text):
            paths.add(found if found.startswith("agent/") else f"agent/{found}")
    return ids, paths


def _sortable(doc: Doc) -> tuple[bool, str]:
    """Question 0: does the rule apply to this file at all?"""
    if doc.path in _INSTANCE_IDENTITY:
        return False, "this instance's identity file"
    if doc.path.startswith(TRACKS):
        if doc.kind != "lesson":
            return False, "a track file that is not a lesson"
        if "/reports/" in doc.path:
            return False, "a lesson marker on a wake report, which stays a report"
        return True, ""
    if not doc.path.startswith(tuple(f"{f}/" for f in DOC_FOLDERS)):
        return False, "outside the sorted folders"
    if doc.kind not in DOC_KINDS:
        return False, f"kind {doc.kind or '(no marker)'} is not design, spec, lesson or pattern"
    return True, ""


def _record_reason(doc: Doc, projects: frozenset) -> str:
    """Question 2: why this doc is a record, or "" when it is not one."""
    scopes = {t for t in doc.tags if t.startswith("scope:")}
    for tag in sorted(scopes - _REFLECT_SCOPES):
        name = tag[len("scope:"):]
        if any(name == p or name.startswith(f"{p}-") for p in projects):
            return f"about another project ({tag})"
    if scopes & _INSTANCE_SCOPES:
        return f"an instance-only rule ({sorted(scopes & _INSTANCE_SCOPES)[0]})"
    if doc.path.startswith("agent/research/"):
        return "research"
    if "opinion" in doc.id or "topic:opinion" in doc.tags or "opinion" in doc.tags:
        return "an opinion"
    if doc.status in _DEAD_STATUS:
        return f"status {doc.status}"
    if doc.lifecycle in _OPEN_LIFECYCLE:
        return f"lifecycle {doc.lifecycle}"
    return ""


class Sorter:
    """The rule applied to one tree of docs and one tree of code."""

    def __init__(self, instance: Path, code: Path | None = None):
        self.instance = Path(instance).resolve()
        self.code = Path(code).resolve() if code else self.instance
        self.docs = load_docs(self.instance)
        projects = self.instance / "agent" / "projects"
        self.projects = frozenset(
            p.name.removesuffix(".ai").removesuffix(".me") for p in
            (projects.iterdir() if projects.is_dir() else ())
            if not p.name.startswith(("reflect", "."))
        )
        self.ids, self.paths = code_citations(self.code)
        self.needed = self._closure()

    def _closure(self) -> dict[str, str]:
        """Path -> why question 1 says yes, followed to the end."""
        by_id = {d.id: d for d in self.docs.values() if d.id and _sortable(d)[0]}
        needed: dict[str, str] = {}
        for doc in self.docs.values():
            if not _sortable(doc)[0]:
                continue
            if doc.id and doc.id in self.ids:
                needed[doc.path] = "the code names its scry id"
            elif doc.path in self.paths:
                needed[doc.path] = "the code names its path"
        queue = list(needed)
        while queue:
            source = self.docs[queue.pop()]
            for target in source.links:
                doc = by_id.get(target)
                if doc and doc.path not in needed:
                    needed[doc.path] = f"linked from {source.id or source.path}"
                    queue.append(doc.path)
        return needed

    def destination(self, doc: Doc) -> str:
        if doc.kind == "lesson" and _sortable(doc)[0]:
            return posixpath.join(LESSON_HOME, posixpath.basename(doc.path))
        return doc.path

    def verdict(self, path: str) -> Verdict:
        doc = self.docs.get(path)
        if doc is None:
            doc = parse_doc(path, _read(self.instance / path)
                            if path.endswith(".md") else "")

        def answer(home, question, reason, stage=""):
            return Verdict(path, home, question, reason, self.destination(doc), stage)

        applies, why_not = _sortable(doc)
        if not applies or not path.endswith(".md"):
            return answer("instance", "Q0", why_not or "not Markdown")
        if path in self.needed:
            return answer("code", "Q1", self.needed[path], "one")
        record = _record_reason(doc, self.projects)
        if record:
            return answer("instance", "Q2", record)
        scopes = sorted(doc.tags & _REFLECT_SCOPES)
        if doc.status == "active" and scopes:
            return answer("code", "Q3", f"active, {scopes[0]}", "two")
        return answer("instance", "Q4", "nothing says the code needs it")

    def resolve(self, target: str) -> str:
        """A path relative to the instance for a path or a scry id."""
        # A relative path means the instance's file, whatever the cwd is.
        for base in (self.instance / target, Path(target)):
            if base.is_file():
                try:
                    return str(base.resolve().relative_to(self.instance))
                except ValueError:
                    continue
        matches = sorted(p for p, d in self.docs.items() if d.id == target)
        if not matches:
            raise LookupError(f"no such file and no doc with id {target}")
        return matches[0]

    def verdicts(self) -> list[Verdict]:
        return [self.verdict(p) for p in sorted(self.docs)]

    def moves(self, stage: str | None = None) -> list[Verdict]:
        """Docs that leave their place: to the code repo, or to agent/lessons.

        An instance lesson that only changes folder moves at the cutover,
        with stage one.
        """
        found = []
        for v in self.verdicts():
            if v.stage or v.destination != v.path:
                if stage is None or (v.stage or "one") == stage:
                    found.append(v)
        return found

    def map_rows(self, date: str, stage: str | None = None) -> list[str]:
        """Rows of moved-docs.tsv: old path, new path, scry id, date."""
        return ["\t".join((v.path, v.destination, self.docs[v.path].id, date))
                for v in self.moves(stage)]

    def clashes(self) -> dict[str, list[str]]:
        """Destinations that more than one file would take, or that exist."""
        targets: dict[str, list[str]] = {}
        for v in self.moves():
            targets.setdefault(v.destination, []).append(v.path)
        for destination, sources in targets.items():
            if destination in self.docs and destination not in sources:
                sources.append(destination)
        return {d: sorted(s) for d, s in sorted(targets.items()) if len(s) > 1}

    def exceptions(self) -> dict[str, list[tuple[str, str]]]:
        """Heading -> (path, note): the files a person must read once."""
        cited_drafts, cited_tags, other_kind = [], [], []
        for v in self.verdicts():
            doc = self.docs[v.path]
            if v.question == "Q1":
                record = _record_reason(doc, self.projects)
                if record.startswith(("status", "lifecycle")):
                    cited_drafts.append((v.path, f"{record}; {v.reason}"))
                elif record.startswith(("about", "an instance")):
                    cited_tags.append((v.path, f"{record}; {v.reason}"))
            elif v.question == "Q0" and doc.kind not in DOC_KINDS:
                if doc.path in self.paths or (doc.id and doc.id in self.ids):
                    other_kind.append((v.path, v.reason))
        lessons_in_reports = [
            (p, "stays a report") for p, d in sorted(self.docs.items())
            if d.kind == "lesson" and p.startswith(TRACKS) and "/reports/" in p
        ]
        sections = {
            "Needed by the code, but a draft, proposal or retired": cited_drafts,
            "Needed by the code, but tagged for another project or this instance": cited_tags,
            "Named by the code, but not a kind the rule sorts": other_kind,
            "Lesson markers on wake reports": lessons_in_reports,
            "Lesson file name clashes": [
                (d, ", ".join(s)) for d, s in self.clashes().items()
            ],
        }
        return {k: v for k, v in sections.items() if v}

    def exceptions_markdown(self) -> str:
        sections = self.exceptions()
        total = sum(len(v) for v in sections.values())
        out = ["# exceptions.md", "", f"{total} entries for a person to read.", ""]
        for heading, rows in sections.items():
            out += [f"## {heading} ({len(rows)})", ""]
            out += [f"- `{path}`: {note}" for path, note in rows] + [""]
        return "\n".join(out)

    def quote_report(self) -> list[tuple[str, int]]:
        """Docs bound for the code repo that quote the originator, with counts."""
        found = []
        for v in self.verdicts():
            if v.home != "code":
                continue
            lines = self.docs[v.path].text.splitlines()
            count = 0
            for i, line in enumerate(lines):
                if line.startswith(">") and (i == 0 or not lines[i - 1].startswith(">")):
                    end = i
                    while end < len(lines) and lines[end].startswith(">"):
                        end += 1
                    near = "\n".join(lines[max(0, i - 3):end])
                    count += "originator" in near.lower()
            if count:
                found.append((v.path, count))
        return found

    def counts(self) -> Counter:
        return Counter((self.docs[v.path].kind or "-", v.question) for v in self.verdicts())


def duplicate_ids(first: Path, second: Path) -> dict[str, list[str]]:
    """Scry ids carried by a doc in each of two different roots."""
    def ids(root: Path) -> dict[str, str]:
        return {d.id: f"{root}/{p}" for p, d in load_docs(root).items() if d.id}

    if Path(first).resolve() == Path(second).resolve():
        return {}
    a, b = ids(Path(first)), ids(Path(second))
    return {
        i: [a[i], b[i]] for i in sorted(a.keys() & b.keys())
        if Path(a[i]).resolve() != Path(b[i]).resolve()
    }


_NEW_DOC_FOLDERS = {
    "design": "agent/design", "spec": "agent/specs",
    "lesson": LESSON_HOME, "pattern": "agent/patterns",
}

NEW_DOC_QUESTION = (
    "Would a clone of the reflect code repo need this doc to understand reflect? "
    "If yes, it goes in the code repo, written as a description of the code. The "
    "record of why it was chosen, and anything about another project, stays on "
    "the instance. `bin/reflect-doc-home <path>` answers it for a written file."
)


def suggest_new_doc(ident: str) -> dict:
    """Where a doc with this new scry id would be written."""
    kind = ident.split(".", 1)[0]
    folder = _NEW_DOC_FOLDERS.get(kind)
    if folder is None:
        return {"suggested_path": f"agent/docs/{ident}.md"}
    return {"suggested_path": f"{folder}/{ident}.md", "doc_home": NEW_DOC_QUESTION}
