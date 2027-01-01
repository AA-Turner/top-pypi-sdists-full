# @scry.bind box-archive-leak-check~6a86e1a7 design.advanced-benchmark-suite~c41949b3#1.6 content check U5 adds (1.6)
# <!-- @scry.entry
# id: code.box-archive-leak-check~ecc493fa
# kind: code
# status: active
# weight: 0.75
# tags:
#   - "topic:benchmarks"
#   - "benchmarks"
#   - "topic:advanced-benchmarks"
#   - "advanced-benchmarks"
#   - "topic:leakage"
#   - "leakage"
#   - "box-archive"
#   - "rename-map"
#   - "U5"
# summary: >
#   Content check on the code archive a benchmark box receives. Builds
#   the archive at a commit with make_code_archive (BOX_CODE_PATHS minus
#   BOX_CODE_EXCLUDES) and fails when any file in it holds a real-side
#   string or canary from any agent/benchmark-private/*/rename-map.yaml,
#   matched as check-leakage.py matches them. Spans listed in the
#   allowlist (agent/benchmark-private/box-archive-allowlist.yaml) are
#   removed first. The controller runs it before a rebuild run uploads
#   the archive; a hit stops the run before provisioning. After the code
#   split it scans the archive made from both repos and reads the maps and
#   the allowlist from the instance, also when called on a code repo
#   (reflect-publish). Also: two repos, archive
#   content check, box code leak check, rename map leak, real-side
#   string in shipped code, ArchiveLeakError, check_commit, scan_tree,
#   report-watch digest leak, allowlist.
# rationale: >
#   A list of excluded paths stops only the leaks someone already found
#   (agent/runtime/report-watch/digest.md named the real product about
#   90 times before U1 found it). Scanning the archive's content catches
#   the next one before a box receives it.
# applies: >
#   starting a rebuild benchmark run, adding a file under agent/runtime,
#   adding a rename map, adding an allowlist entry, debugging an
#   archive leak refusal
# seeded_questions:
#   - "Why did the rebuild run stop with an archive leak?"
#   - "box archive content check rename map"
#   - "How do I allow a real-side string in shipped code?"
#   - "box-archive-allowlist.yaml"
# depends_on:
#   - "design.advanced-benchmark-suite~c41949b3"
# @scry.entry.end -->
"""Content check on the box code archive against every rename map.

    python3 -m agent.runtime.benchmark.box_archive_check [COMMIT]

COMMIT is a commit of the code repo (bmk6_provisioner.make_code_archive).
Exit 0 when the archive at COMMIT (default HEAD) holds no real-side
string; exit 1 and one line per hit otherwise. The matching follows
check-leakage.py: a real-side string is a case-insensitive substring,
or a case-sensitive whole word when its entry says `match: word`; a
canary matches with any run of whitespace between its words. Repo file
names are not checked here (that rule is for the spec bundle only).
"""
from __future__ import annotations

import fnmatch
import io
import re
import sys
import tarfile
import tempfile
from dataclasses import dataclass
from pathlib import Path

import yaml

PRIVATE_DIR = "agent/benchmark-private"
ALLOWLIST_REL = f"{PRIVATE_DIR}/box-archive-allowlist.yaml"


class ArchiveLeakError(RuntimeError):
    """The box code archive holds a real-side string from a rename map."""

    def __init__(self, hits: list[str]):
        self.hits = hits
        shown = "\n".join(hits[:20]) + ("\n..." if len(hits) > 20 else "")
        super().__init__(f"box code archive holds {len(hits)} real-side string(s):\n{shown}")


@dataclass(frozen=True)
class Term:
    label: str
    rx: re.Pattern


@dataclass(frozen=True)
class Allow:
    rx: re.Pattern
    paths: tuple[str, ...]
    reason: str

    def applies(self, rel: str) -> bool:
        return not self.paths or any(fnmatch.fnmatch(rel, p) for p in self.paths)


def load_terms(project_root: Path) -> list[Term]:
    """Every real-side string and canary of every rename map."""
    terms: list[Term] = []
    for m in sorted((Path(project_root) / PRIVATE_DIR).glob("*/rename-map.yaml")):
        data = yaml.safe_load(m.read_text(encoding="utf-8")) or {}
        item = data.get("item") or m.parent.name
        for r in data.get("renames") or []:
            for s in r.get("real") or []:
                if r.get("match") == "word":
                    terms.append(Term(f"{item}: real {s!r} (word)", re.compile(rf"\b{re.escape(s)}\b")))
                else:
                    terms.append(Term(f"{item}: real {s!r}", re.compile(re.escape(s), re.I)))
        for c in data.get("canaries") or []:
            words = [re.escape(w) for w in str(c).split()]
            terms.append(Term(f"{item}: canary {str(c)[:40]!r}", re.compile(r"\s+".join(words), re.I)))
    return terms


def load_allowlist(path: Path) -> list[Allow]:
    """Allowlist entries: {pattern, reason, paths?}. Each needs a reason."""
    if not Path(path).is_file():
        return []
    data = yaml.safe_load(Path(path).read_text(encoding="utf-8")) or {}
    out: list[Allow] = []
    for i, e in enumerate(data.get("allow") or []):
        if not e.get("pattern") or not str(e.get("reason") or "").strip():
            raise ValueError(f"{path}: allow entry {i} needs a pattern and a reason")
        out.append(Allow(re.compile(e["pattern"]), tuple(e.get("paths") or ()), str(e["reason"])))
    return out


def scan_text(rel: str, text: str, terms: list[Term], allow: list[Allow]) -> list[str]:
    for a in allow:
        if a.applies(rel):
            text = a.rx.sub(" ", text)
    hits = []
    for t in terms:
        for m in t.rx.finditer(text):
            line = text.count("\n", 0, m.start()) + 1
            hits.append(f"{rel}:{line}: {t.label}")
    return hits


def scan_tar(tar_path: Path, terms: list[Term], allow: list[Allow]) -> list[str]:
    """Scan every text file in a .tar or .tar.gz without unpacking it."""
    hits: list[str] = []
    with tarfile.open(tar_path) as tf:
        for member in tf:
            if not member.isfile():
                continue
            fh = tf.extractfile(member)
            if fh is None:
                continue
            try:
                text = io.TextIOWrapper(fh, encoding="utf-8").read()
            except UnicodeDecodeError:
                continue  # binary
            hits += scan_text(member.name, text, terms, allow)
    return hits


def check_archive(project_root: Path, tar_path: Path) -> list[str]:
    root = Path(project_root)
    return scan_tar(tar_path, load_terms(root), load_allowlist(root / ALLOWLIST_REL))


def check_commit(project_root: Path, commit_sha: str = "HEAD", *, _archive_fn=None) -> list[str]:
    """Build the box code archive at commit_sha and scan it. Returns hits.

    project_root is the instance or the code repo; the rename maps and the
    allowlist are the instance's (bmk6_provisioner.box_roots)."""
    from agent.runtime.benchmark.bmk6_provisioner import box_roots, make_code_archive
    archive = _archive_fn or make_code_archive
    instance = box_roots(Path(project_root))[1]
    with tempfile.TemporaryDirectory(prefix="bmk-archive-check-") as tmp:
        tar = archive(Path(project_root), commit_sha, Path(tmp) / "reflect-code.tar.gz")
        return check_archive(instance, tar)


def require_clean(project_root: Path, commit_sha: str = "HEAD", *, _archive_fn=None) -> None:
    """Raise ArchiveLeakError when the archive at commit_sha has a hit."""
    hits = check_commit(project_root, commit_sha, _archive_fn=_archive_fn)
    if hits:
        raise ArchiveLeakError(hits)


def main(argv: list[str]) -> int:
    from agent.lib.root import resolve_project_root
    root = resolve_project_root()
    commit = argv[1] if len(argv) > 1 else "HEAD"
    hits = check_commit(root, commit)
    for h in hits:
        print("LEAK", h)
    print("FAIL" if hits else "PASS", f"({len(hits)} matches in the box archive at {commit})")
    return 1 if hits else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
