from __future__ import annotations

import base64
import datetime
import difflib
import hashlib
import json
import os
import re
import shutil
import sys
import tarfile
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from collections.abc import Callable, Iterator
from dataclasses import dataclass, replace
from pathlib import Path, PurePosixPath
from typing import Any

from bitfab.mock_override import MockOverrideCtx, SpanNodeMeta
from bitfab.sandbox import (
    Sandbox,
    SandboxStartCtx,
    recorded_state,
    sandbox_now,
)
from bitfab.service_calls import ServiceCallHeldBackError, refuse, sending_own_call
from bitfab.when_no_recording import (
    FAIL,
    checked_when_no_recording,
    fails_unrecorded,
    keep_mark,
    mark_start,
    no_recording_message,
    started_empty,
)

GITHUB_SANDBOX_NAME = "GitHub"
API_URL = "https://api.github.com"
GIT_URL = "https://github.com"
DOCS_URL = "https://docs.github.com/rest"
REPLAY_TOKEN = "bitfab-replay-token"
TOKEN_ENV = "GITHUB_TOKEN"
CACHE_DIR_ENV = "BITFAB_GITHUB_CACHE_DIR"
DEFAULT_CACHE_DIR = Path.home() / ".cache" / "bitfab" / "github"
REF_READ_TIMEOUT_SECONDS = 10.0
EXPLICIT_REF_READ_TIMEOUT_SECONDS = 60.0
UPSTREAM_TIMEOUT_SECONDS = 300.0
FIRST_REPLAY_PULL = 1_000_000
FIRST_REPLAY_ID = 9_000_000_000
SEARCH_MAX_FILE_BYTES = 384 * 1024
DIFF_MAX_BLOB_BYTES = 256 * 1024
JSON_TYPE = "application/json; charset=utf-8"
JSON_ACCEPT = "application/vnd.github+json"
DIFF_ACCEPT = "application/vnd.github.diff"
DIFF_TYPE = "text/plain; charset=utf-8"
WHOLE_PER_PAGE = 100
WHOLE_MAX_PAGES = 30
MAX_SAVED_ANSWER_BYTES = 4 * 1024 * 1024
READ_REAL_WRITE_FAKE = "read-real-write-fake"
READ_WHOLE_OBJECT = "test-read-whole-object"
SEARCH_CODE_PATH = "/search/code"
SEARCH_CODE = f"GET {SEARCH_CODE_PATH}"
GITHUB_MODES = (READ_REAL_WRITE_FAKE, READ_WHOLE_OBJECT)
GITHUB_SPAN_PREFIX = "github."
MISSING = object()
USER_AGENT = "bitfab-github-sandbox"
ARCHIVE_TYPES = {"tarball": "application/x-gzip", "zipball": "application/zip"}
ARCHIVE_SUFFIXES = {"tarball": "tar.gz", "zipball": "zip"}
KEPT_HEADERS = ("Content-Type", "Link")
ANCESTOR_STATUSES = ("ahead", "identical")
REPLAY_PERSON = {"name": "Bitfab replay", "email": "replay@sandbox.invalid"}
REPLAY_USER = {"login": "bitfab-replay", "id": 0, "type": "Bot"}
PULL_FEEDBACK = {"comments": "reviewComments", "reviews": "reviews"}
REVIEW_STATES = {
    "APPROVE": "APPROVED",
    "REQUEST_CHANGES": "CHANGES_REQUESTED",
    "COMMENT": "COMMENTED",
}
SHORT_SHA = re.compile(r"^[0-9a-f]{7,40}$")
REPO_PATH = re.compile(r"^/repos/(?P<owner>[^/]+)/(?P<name>[^/]+)(?P<rest>/.*)?$")
TOKEN_PATH = re.compile(r"^/app/installations/[^/]+/access_tokens$")
SEARCH_TOKEN = re.compile(r'"[^"]*"|\S+')
SKIPPED_SEARCH_QUALIFIERS = ("language", "org", "user", "in", "size", "fork")

Reader = Callable[[str, str], tuple[int, dict[str, str], bytes]]

_archive_lock = threading.Lock()


@dataclass(frozen=True)
class Upstream:
    reader: Reader
    cache_dir: Path
    whole_objects: bool = False
    cached: bool = True


@dataclass(frozen=True)
class PullSource:
    upstream: Upstream
    name: str
    base: str


@dataclass(frozen=True)
class GitHubRequest:
    state: dict[str, Any]
    upstream: Upstream
    repo: dict[str, Any]
    method: str
    query: dict[str, Any]
    body: Any
    accept: str = JSON_ACCEPT

    @property
    def name(self) -> str:
        return self.repo["repo"]

    @property
    def base(self) -> str:
        return f"/repos/{self.repo['repo']}"


def now_iso() -> str:
    moment = sandbox_now() or datetime.datetime.now(datetime.timezone.utc)
    return moment.astimezone(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def parse_time(value: str) -> datetime.datetime:
    return datetime.datetime.fromisoformat(value.replace("Z", "+00:00"))


def git_object_sha(kind: str, payload: bytes) -> str:
    return hashlib.sha1(f"{kind} {len(payload)}\0".encode() + payload).hexdigest()


def tree_entry_bytes(entry: dict[str, Any]) -> bytes:
    mode = entry["mode"].lstrip("0") or "0"
    return f"{mode} {entry['path']}".encode() + b"\0" + bytes.fromhex(entry["sha"])


def tree_sort_key(entry: dict[str, Any]) -> bytes:
    name = entry["path"].encode()
    return name + b"/" if entry["type"] == "tree" else name


def hash_tree(entries: list[dict[str, Any]]) -> str:
    ordered = sorted(entries, key=tree_sort_key)
    return git_object_sha("tree", b"".join(tree_entry_bytes(e) for e in ordered))


def pkt_line(text: str) -> bytes:
    payload = text.encode("utf-8")
    return f"{len(payload) + 4:04x}".encode("ascii") + payload


LS_REFS_REQUEST = b"".join(
    [
        pkt_line("command=ls-refs\n"),
        pkt_line("object-format=sha1\n"),
        b"0001",
        pkt_line("peel\n"),
        pkt_line("symrefs\n"),
        pkt_line("ref-prefix HEAD\n"),
        pkt_line("ref-prefix refs/heads/\n"),
        pkt_line("ref-prefix refs/tags/\n"),
        b"0000",
    ]
)


def pkt_lines(data: bytes) -> Iterator[str]:
    position = 0
    while position + 4 <= len(data):
        length = int(data[position : position + 4], 16)
        if length < 4:
            position += 4
            continue
        yield data[position + 4 : position + length].decode("utf-8").rstrip("\n")
        position += length


def parse_ls_refs(data: bytes) -> dict[str, Any]:
    default_branch: str | None = None
    branches: dict[str, str] = {}
    tags: dict[str, str] = {}
    for line in pkt_lines(data):
        if line.startswith("ERR "):
            raise RuntimeError(f"GitHub refused the ref read: {line[4:]}")
        sha, _, rest = line.partition(" ")
        ref, *attributes = rest.split(" ")
        symref = next(
            (
                a[len("symref-target:") :]
                for a in attributes
                if a.startswith("symref-target:")
            ),
            None,
        )
        peeled = next(
            (a[len("peeled:") :] for a in attributes if a.startswith("peeled:")), None
        )
        if ref == "HEAD" and symref and symref.startswith("refs/heads/"):
            default_branch = symref[len("refs/heads/") :]
        elif ref.startswith("refs/heads/"):
            branches[ref[len("refs/heads/") :]] = sha
        elif ref.startswith("refs/tags/"):
            tags[ref[len("refs/tags/") :]] = peeled or sha
    return {
        "defaultBranch": default_branch,
        "branches": dict(sorted(branches.items())),
        "tags": dict(sorted(tags.items())),
    }


def read_repo_refs(
    repo: str, token: str | None, timeout: float = EXPLICIT_REF_READ_TIMEOUT_SECONDS
) -> dict[str, Any]:
    headers = {
        "Git-Protocol": "version=2",
        "Content-Type": "application/x-git-upload-pack-request",
        "Accept": "application/x-git-upload-pack-result",
        "User-Agent": "git/2.43 bitfab",
    }
    if token:
        basic = base64.b64encode(f"x-access-token:{token}".encode()).decode("ascii")
        headers["Authorization"] = f"Basic {basic}"
    request = urllib.request.Request(
        f"{GIT_URL}/{repo}.git/git-upload-pack",
        data=LS_REFS_REQUEST,
        method="POST",
        headers=headers,
    )
    with (
        sending_own_call(),
        urllib.request.urlopen(request, timeout=timeout) as response,
    ):
        refs = parse_ls_refs(response.read())
    if refs["defaultBranch"] is None:
        raise RuntimeError(f"GitHub reported no default branch for {repo}")
    return {"repo": repo, **refs}


def github_snapshot(
    repos: list[str],
    token: str | None,
    timeout: float = EXPLICIT_REF_READ_TIMEOUT_SECONDS,
) -> dict[str, Any]:
    captured_at = now_iso()
    names = list(dict.fromkeys(repo.strip().strip("/") for repo in repos))
    bad = [name for name in names if name.count("/") != 1]
    if bad:
        raise ValueError(
            f"record_github_refs takes repos as owner/name; got {', '.join(bad)}"
        )
    return {
        "capturedAt": captured_at,
        "repos": [read_repo_refs(name, token, timeout) for name in names],
    }


def record_github_refs(
    repos: list[str], token: str | None = None, _timeout: float | None = None
) -> None:
    """Record the GitHub snapshot a scenario run of this trace starts from.

    Reads every branch and tag head and the default branch of each repo, and
    records them on the current trace for the GitHub sandbox. Call it once at
    the start of a run that works on several repos. A run on one repo gets it
    without this call when ``Bitfab(integrations={"github": True})`` is on.
    The first recording in a trace is kept. Outside a trace it reads the
    refs and records nothing.

    Args:
        repos: Repos as ``"owner/name"``.
        token: A GitHub token that can read the repos. ``None`` uses the
            ``GITHUB_TOKEN`` environment variable, then reads without one,
            which works only for public repos.

    Raises:
        ValueError: When a repo is not ``owner/name``.
        RuntimeError: When GitHub refuses or a repo has no default branch.
    """
    snapshot = github_snapshot(
        repos,
        token or os.environ.get(TOKEN_ENV),
        _timeout or EXPLICIT_REF_READ_TIMEOUT_SECONDS,
    )
    client = sys.modules.get("bitfab.client")
    if client is not None:
        client.get_current_trace().record_sandbox_state(GITHUB_SANDBOX_NAME, snapshot)


def url_reader(token: str | None) -> Reader:
    def read(path: str, accept: str) -> tuple[int, dict[str, str], bytes]:
        headers = {
            "Accept": accept,
            "X-GitHub-Api-Version": "2022-11-28",
            "User-Agent": USER_AGENT,
        }
        if token:
            headers["Authorization"] = f"Bearer {token}"
        request = urllib.request.Request(API_URL + path, headers=headers)
        try:
            with (
                sending_own_call(),
                urllib.request.urlopen(
                    request, timeout=UPSTREAM_TIMEOUT_SECONDS
                ) as response,
            ):
                return response.status, dict(response.headers), response.read()
        except urllib.error.HTTPError as error:
            return error.code, dict(error.headers or {}), error.read()

    return read


def read_answer_key(path: str, accept: str) -> str:
    return f"{accept} {path}"


def saved_read_answer(
    status: int, headers: dict[str, str], body: bytes
) -> dict[str, Any]:
    kept = {"status": status, "headers": _kept_headers(headers)}
    try:
        return {**kept, "text": body.decode("utf-8")}
    except UnicodeDecodeError:
        return {**kept, "base64": base64.b64encode(body).decode("ascii")}


def recording_reader(reader: Reader, answers: dict[str, Any]) -> Reader:
    def read(path: str, accept: str) -> tuple[int, dict[str, str], bytes]:
        status, headers, body = reader(path, accept)
        if status in (200, 404) and len(body) <= MAX_SAVED_ANSWER_BYTES:
            answers[read_answer_key(path, accept)] = saved_read_answer(
                status, headers, body
            )
        return status, headers, body

    return read


def stored_reader(state: dict[str, Any]) -> Reader:
    def read(path: str, accept: str) -> tuple[int, dict[str, str], bytes]:
        saved = (state.get("readAnswers") or {}).get(read_answer_key(path, accept))
        if not isinstance(saved, dict):
            if fails_unrecorded(state):
                raise _no_recording(f"GET {path}", READ_WHOLE_OBJECT)
            missed = state.setdefault("notRecorded", [])
            if path not in missed:
                missed.append(path)
            message = (
                f"Not Found: the GitHub sandbox store holds no copy of GET {path}, "
                f'and in mode="{READ_WHOLE_OBJECT}" a scenario run never reads from GitHub.'
            )
            body = {"message": message, "documentation_url": DOCS_URL, "status": "404"}
            return 404, {"Content-Type": JSON_TYPE}, json.dumps(body).encode()
        if "base64" in saved:
            body_bytes = base64.b64decode(saved["base64"])
        else:
            body_bytes = str(saved.get("text") or "").encode("utf-8")
        return int(saved["status"]), dict(saved.get("headers") or {}), body_bytes

    return read


class GitHubNotRecordedError(ServiceCallHeldBackError):
    pass


def _no_recording(what: str, mode: str) -> GitHubNotRecordedError:
    return refuse(
        GitHubNotRecordedError(
            no_recording_message(GITHUB_SANDBOX_NAME, "github", mode, what)
        )
    )


def _without_snapshot(
    state: dict[str, Any], upstream: Upstream, what: str, repo: str
) -> dict[str, Any]:
    if fails_unrecorded(state):
        mode = READ_WHOLE_OBJECT if upstream.whole_objects else READ_REAL_WRITE_FAKE
        raise _no_recording(what, mode)
    if not started_empty(state):
        return _no_snapshot(repo)
    if what == SEARCH_CODE:
        found = {"total_count": 0, "incomplete_results": False, "items": []}
        return _result(200, found, "started-empty")
    return _not_found("started-empty")


def empty_writes() -> dict[str, Any]:
    return {
        "blobs": {},
        "trees": {},
        "commits": {},
        "branches": {},
        "deletedBranches": {},
        "pulls": {},
        "nextPull": FIRST_REPLAY_PULL,
        "comments": {},
        "commentEdits": {},
        "reviews": {},
        "reviewComments": {},
        "statuses": {},
        "checkRuns": {},
        "nextId": FIRST_REPLAY_ID,
    }


def _repo_entry(raw: dict[str, Any]) -> dict[str, Any]:
    return {
        "repo": raw["repo"],
        "defaultBranch": raw.get("defaultBranch") or raw.get("default_branch"),
        "branches": dict(raw.get("branches") or {}),
        "tags": dict(raw.get("tags") or {}),
    }


def state_from_snapshot(snapshot: Any) -> dict[str, Any]:
    given = snapshot if isinstance(snapshot, dict) else {}
    repos = [
        _repo_entry(repo)
        for repo in given.get("repos") or []
        if isinstance(repo, dict) and repo.get("repo")
    ]
    notes = list(given.get("notes") or [])
    if not repos:
        notes.append(
            "The original trace has no GitHub snapshot, so the sandbox cannot tell "
            "which commit a repo was at."
        )
    return {
        "capturedAt": given.get("capturedAt"),
        "repos": repos,
        "writes": {**empty_writes(), **(given.get("writes") or {})},
        "wholePulls": dict(given.get("wholePulls") or {}),
        "readAnswers": dict(given.get("readAnswers") or {}),
        "served": {"trees": {}, "blobs": {}, **(given.get("served") or {})},
        "resolvedHeads": dict(given.get("resolvedHeads") or {}),
        "notes": notes,
    }


def _result(
    status: int,
    body: Any,
    treatment: str,
    source: str = "sandbox",
    headers: dict[str, str] | None = None,
) -> dict[str, Any]:
    return {
        "status": status,
        "headers": {"Content-Type": JSON_TYPE, **(headers or {})},
        "json": body,
        "treatment": treatment,
        "source": source,
    }


def _not_found(treatment: str, message: str = "Not Found") -> dict[str, Any]:
    return _result(
        404,
        {"message": message, "documentation_url": DOCS_URL, "status": "404"},
        treatment,
    )


def _refused(why: str) -> dict[str, Any]:
    return _result(403, {"message": f"Refused by the GitHub sandbox: {why}"}, "refused")


def _no_snapshot(repo: str) -> dict[str, Any]:
    return _not_found(
        "refused",
        f"This trace has no GitHub snapshot, so the GitHub sandbox cannot tell "
        f"which commit {repo} was at. Record one on the original run with "
        f'bitfab.record_github_refs(["{repo}"]) or turn on '
        f'Bitfab(integrations={{"github": True}}).',
    )


def _not_in_snapshot(repo: str) -> dict[str, Any]:
    return _not_found(
        "refused",
        f"This trace's GitHub snapshot does not include {repo}. Record it on the "
        f'original run with bitfab.record_github_refs(["{repo}", ...]).',
    )


def _kept_headers(headers: dict[str, str]) -> dict[str, str]:
    lowered = {key.lower(): value for key, value in headers.items()}
    return {
        name: lowered[name.lower()] for name in KEPT_HEADERS if name.lower() in lowered
    }


def _repo_dir(upstream: Upstream, repo: str) -> Path:
    return upstream.cache_dir / repo.lower().replace("/", "__")


def _fetch(
    upstream: Upstream, repo: str, path: str, keep: bool, accept: str = JSON_ACCEPT
) -> tuple[int, dict[str, str], bytes, str]:
    folder = _repo_dir(upstream, repo) / "answers"
    key = hashlib.sha256(f"{accept} {path}".encode()).hexdigest()
    meta_file = folder / f"{key}.json"
    body_file = folder / f"{key}.body"
    keep = keep and upstream.cached
    if keep and meta_file.exists() and body_file.exists():
        meta = json.loads(meta_file.read_text())
        return meta["status"], meta["headers"], body_file.read_bytes(), "cache"
    status, headers, body = upstream.reader(path, accept)
    kept = _kept_headers(headers)
    if keep and status in (200, 404):
        folder.mkdir(parents=True, exist_ok=True)
        body_file.write_bytes(body)
        meta_file.write_text(
            json.dumps({"status": status, "headers": kept, "path": path})
        )
    return status, kept, body, "github"


def _decoded(body: bytes) -> Any:
    if not body:
        return None
    return json.loads(body)


def _forwarded(
    status: int, headers: dict[str, str], body: bytes, treatment: str, source: str
) -> dict[str, Any]:
    try:
        parsed = _decoded(body)
    except ValueError:
        return {
            "status": status,
            "headers": headers,
            "text": body.decode("utf-8", "replace"),
            "treatment": treatment,
            "source": source,
        }
    return _result(status, parsed, treatment, source, headers)


def _fetch_json(req: GitHubRequest, path: str) -> Any:
    status, _, body, _ = _fetch(req.upstream, req.name, path, keep=True)
    if status != 200:
        return None
    return json.loads(body)


def _query_value(query: dict[str, Any], name: str) -> str | None:
    value = query.get(name)
    if isinstance(value, list):
        value = value[-1] if value else None
    return None if value is None else str(value)


def _query_string(query: dict[str, Any]) -> str:
    return urllib.parse.urlencode(sorted(query.items()), doseq=True)


def _mark(state: dict[str, Any], kind: str, sha: Any) -> None:
    if isinstance(sha, str):
        state["served"][kind][sha] = True


def _mark_tree(state: dict[str, Any], data: Any) -> None:
    if not isinstance(data, dict):
        return
    _mark(state, "trees", data.get("sha"))
    for entry in data.get("tree") or []:
        if entry.get("type") == "tree":
            _mark(state, "trees", entry.get("sha"))
        elif entry.get("type") == "blob":
            _mark(state, "blobs", entry.get("sha"))


def _mark_contents(state: dict[str, Any], data: Any) -> None:
    for item in data if isinstance(data, list) else [data]:
        if not isinstance(item, dict):
            continue
        if item.get("type") == "file":
            _mark(state, "blobs", item.get("sha"))
        elif item.get("type") == "dir":
            _mark(state, "trees", item.get("sha"))


def _mark_commit(state: dict[str, Any], data: Any) -> None:
    if not isinstance(data, dict):
        return
    commit = data.get("commit") if isinstance(data.get("commit"), dict) else data
    _mark(state, "trees", (commit.get("tree") or {}).get("sha"))


def _writes(state: dict[str, Any]) -> dict[str, Any]:
    return state["writes"]


def _own_commit(state: dict[str, Any], sha: str) -> str | None:
    commits = _writes(state)["commits"]
    if sha in commits:
        return sha
    return next((own for own in commits if own.startswith(sha)), None)


def _branches(state: dict[str, Any], repo: dict[str, Any]) -> dict[str, str]:
    name = repo["repo"]
    deleted = set(_writes(state)["deletedBranches"].get(name) or [])
    merged = {b: sha for b, sha in repo["branches"].items() if b not in deleted}
    merged.update(_writes(state)["branches"].get(name) or {})
    return merged


def _remember_head(state: dict[str, Any], repo: dict[str, Any], sha: str) -> None:
    heads = state["resolvedHeads"].setdefault(repo["repo"], [])
    if sha not in heads and _own_commit(state, sha) is None:
        heads.append(sha)


def _resolve(
    state: dict[str, Any], repo: dict[str, Any], ref: str | None
) -> tuple[str | None, bool]:
    name = urllib.parse.unquote(ref or "")
    if name in ("", "HEAD"):
        name = repo["defaultBranch"] or ""
    for prefix in ("refs/heads/", "heads/"):
        if name.startswith(prefix):
            name = name[len(prefix) :]
    branches = _branches(state, repo)
    if name in branches:
        return branches[name], True
    tag = name
    for prefix in ("refs/tags/", "tags/"):
        if tag.startswith(prefix):
            tag = tag[len(prefix) :]
    if tag in repo["tags"]:
        return repo["tags"][tag], True
    if SHORT_SHA.fullmatch(name):
        return name, False
    return None, False


def _ancestor_verdict(upstream: Upstream, repo: str, sha: str, head: str) -> str | None:
    folder = _repo_dir(upstream, repo) / "ancestry"
    verdict_file = folder / f"{sha}...{head}"
    if upstream.cached and verdict_file.exists():
        return verdict_file.read_text().strip() or None
    status, _, body = upstream.reader(
        f"/repos/{repo}/compare/{sha}...{head}?per_page=1", JSON_ACCEPT
    )
    if status == 200:
        data = json.loads(body)
        full = (
            (data.get("base_commit") or {}).get("sha") or ""
            if data.get("status") in ANCESTOR_STATUSES
            else ""
        )
    elif status in (404, 422):
        full = ""
    else:
        return None
    if upstream.cached:
        folder.mkdir(parents=True, exist_ok=True)
        verdict_file.write_text(full)
    return full or None


def available_commit(
    state: dict[str, Any], upstream: Upstream, repo: dict[str, Any], sha: str
) -> str | None:
    own = _own_commit(state, sha)
    if own is not None:
        return own
    heads = [*repo["branches"].values(), *repo["tags"].values()]
    named = next((head for head in heads if head.startswith(sha)), None)
    if named is not None:
        return named
    default_head = repo["branches"].get(repo["defaultBranch"] or "")
    candidates = list(
        dict.fromkeys(
            [
                *([default_head] if default_head else []),
                *(state["resolvedHeads"].get(repo["repo"]) or []),
            ]
        )
    )
    for head in candidates:
        verdict = _ancestor_verdict(upstream, repo["repo"], sha, head)
        if verdict:
            return verdict
    return None


def _commit_for(req: GitHubRequest, ref: str | None) -> tuple[str | None, str]:
    sha, named = _resolve(req.state, req.repo, ref)
    if sha is None:
        return None, "branch-to-commit"
    if named:
        _remember_head(req.state, req.repo, sha)
        return sha, "branch-to-commit"
    full = available_commit(req.state, req.upstream, req.repo, sha)
    if full is None:
        return None, "refused"
    return full, "commit"


def _tree_entries(req: GitHubRequest, tree_sha: str) -> list[dict[str, Any]]:
    trees = _writes(req.state)["trees"]
    if tree_sha in trees:
        return [dict(entry) for entry in trees[tree_sha]]
    data = _fetch_json(req, f"{req.base}/git/trees/{tree_sha}")
    if data is None:
        raise KeyError(tree_sha)
    return [{k: e[k] for k in ("path", "mode", "type", "sha")} for e in data["tree"]]


def _commit_tree(req: GitHubRequest, commit_sha: str) -> str:
    commits = _writes(req.state)["commits"]
    if commit_sha in commits:
        return commits[commit_sha]["tree"]
    data = _fetch_json(req, f"{req.base}/git/commits/{commit_sha}")
    if data is None:
        raise KeyError(commit_sha)
    return data["tree"]["sha"]


def _blob(req: GitHubRequest, blob_sha: str) -> bytes:
    blobs = _writes(req.state)["blobs"]
    if blob_sha in blobs:
        return base64.b64decode(blobs[blob_sha])
    data = _fetch_json(req, f"{req.base}/git/blobs/{blob_sha}")
    if data is None:
        raise KeyError(blob_sha)
    return base64.b64decode(data["content"])


def _find_path(req: GitHubRequest, tree_sha: str, path: str) -> dict[str, Any] | None:
    entry: dict[str, Any] = {
        "type": "tree",
        "sha": tree_sha,
        "path": "",
        "mode": "040000",
    }
    for part in [p for p in path.strip("/").split("/") if p]:
        if entry["type"] != "tree":
            return None
        match = next(
            (e for e in _tree_entries(req, entry["sha"]) if e["path"] == part), None
        )
        if match is None:
            return None
        entry = match
    return entry


def _store_blob(state: dict[str, Any], content: bytes) -> str:
    sha = git_object_sha("blob", content)
    _writes(state)["blobs"][sha] = base64.b64encode(content).decode("ascii")
    return sha


def _store_tree(state: dict[str, Any], entries: list[dict[str, Any]]) -> str:
    sha = hash_tree(entries)
    _writes(state)["trees"][sha] = entries
    return sha


def replace_path(
    req: GitHubRequest,
    tree_sha: str | None,
    parts: list[str],
    blob_sha: str | None,
    mode: str = "100644",
) -> str | None:
    entries = _tree_entries(req, tree_sha) if tree_sha else []
    name = parts[0]
    existing = next((e for e in entries if e["path"] == name), None)
    entries = [e for e in entries if e["path"] != name]
    if len(parts) == 1:
        if blob_sha is not None:
            entries.append(
                {
                    "path": name,
                    "mode": existing["mode"] if existing else mode,
                    "type": "blob",
                    "sha": blob_sha,
                }
            )
    else:
        sub_tree = existing["sha"] if existing and existing["type"] == "tree" else None
        new_sub = replace_path(req, sub_tree, parts[1:], blob_sha, mode)
        if new_sub is not None:
            entries.append(
                {"path": name, "mode": "040000", "type": "tree", "sha": new_sub}
            )
    if not entries:
        return None
    return _store_tree(req.state, entries)


def store_commit(
    state: dict[str, Any],
    tree: str,
    parents: list[str],
    message: str,
    author: dict[str, Any] | None,
) -> str:
    person = {
        "name": (author or REPLAY_PERSON).get("name") or REPLAY_PERSON["name"],
        "email": (author or REPLAY_PERSON).get("email") or REPLAY_PERSON["email"],
    }
    stamp = int(time.time())
    signature = f"{person['name']} <{person['email']}> {stamp} +0000"
    lines = [f"tree {tree}"] + [f"parent {p}" for p in parents]
    lines += [f"author {signature}", f"committer {signature}", "", message]
    sha = git_object_sha("commit", "\n".join(lines).encode())
    when = datetime.datetime.fromtimestamp(stamp, datetime.timezone.utc).strftime(
        "%Y-%m-%dT%H:%M:%SZ"
    )
    _writes(state)["commits"][sha] = {
        "sha": sha,
        "tree": tree,
        "parents": parents,
        "message": message,
        "author": {**person, "date": when},
        "committer": {**person, "date": when},
    }
    return sha


def commit_response(sha: str, commit: dict[str, Any]) -> dict[str, Any]:
    return {
        "sha": sha,
        "commit": {
            "message": commit["message"],
            "tree": {"sha": commit["tree"]},
            "author": commit["author"],
            "committer": commit["committer"],
        },
        "parents": [{"sha": p} for p in commit["parents"]],
    }


def _git_commit_response(commit: dict[str, Any]) -> dict[str, Any]:
    return {
        **commit,
        "tree": {"sha": commit["tree"]},
        "parents": [{"sha": p} for p in commit["parents"]],
    }


def contents_from_tree(
    req: GitHubRequest, commit_sha: str, path: str, ref_label: str
) -> tuple[int, Any]:
    entry = _find_path(req, _commit_tree(req, commit_sha), path)
    if entry is None:
        return 404, {"message": "Not Found", "status": "404"}
    clean = path.strip("/")
    if entry["type"] == "tree":
        listing = []
        for child in _tree_entries(req, entry["sha"]):
            child_path = f"{clean}/{child['path']}".strip("/")
            listing.append(
                {
                    "name": child["path"],
                    "path": child_path,
                    "sha": child["sha"],
                    "type": "dir" if child["type"] == "tree" else "file",
                    "url": f"{API_URL}{req.base}/contents/{child_path}?ref={ref_label}",
                }
            )
        return 200, listing
    content = _blob(req, entry["sha"])
    return 200, {
        "type": "file",
        "encoding": "base64",
        "size": len(content),
        "name": clean.rsplit("/", 1)[-1],
        "path": clean,
        "sha": entry["sha"],
        "content": base64.encodebytes(content).decode(),
        "url": f"{API_URL}{req.base}/contents/{clean}?ref={ref_label}",
    }


def _sha_not_found(treatment: str, ref: str) -> dict[str, Any]:
    return _result(
        422,
        {
            "message": f"No commit found for SHA: {ref}",
            "documentation_url": DOCS_URL,
            "status": "422",
        },
        treatment,
    )


def _read_repo_info(req: GitHubRequest) -> dict[str, Any]:
    status, headers, body, source = _fetch(req.upstream, req.name, req.base, keep=False)
    if status != 200:
        return _forwarded(status, headers, body, "repo-info-approximate", source)
    info = json.loads(body)
    info["default_branch"] = req.repo["defaultBranch"]
    return _result(200, info, "repo-info-approximate", source)


def _read_contents(req: GitHubRequest, path: str | None) -> dict[str, Any]:
    ref = _query_value(req.query, "ref")
    sha, treatment = _commit_for(req, ref)
    clean = urllib.parse.unquote(path or "")
    if sha is None:
        return _not_found(treatment, f"No commit found for the ref {ref}")
    if sha in _writes(req.state)["commits"]:
        status, body = contents_from_tree(req, sha, clean, ref or sha)
        return _result(status, body, "replay-writes")
    status, headers, raw, source = _fetch(
        req.upstream,
        req.name,
        f"{req.base}/contents/{urllib.parse.quote(clean)}?ref={sha}",
        keep=True,
    )
    answer = _forwarded(status, headers, raw, treatment, source)
    if status == 200:
        _mark_contents(req.state, answer.get("json"))
    return answer


def _read_readme(req: GitHubRequest, folder: str | None) -> dict[str, Any]:
    sha, treatment = _commit_for(req, _query_value(req.query, "ref"))
    if sha is None or sha in _writes(req.state)["commits"]:
        return _not_found(treatment)
    status, headers, raw, source = _fetch(
        req.upstream, req.name, f"{req.base}/readme{folder or ''}?ref={sha}", keep=True
    )
    answer = _forwarded(status, headers, raw, treatment, source)
    if status == 200:
        _mark_contents(req.state, answer.get("json"))
    return answer


def _flatten_tree(
    req: GitHubRequest, tree_sha: str, prefix: str
) -> list[dict[str, Any]]:
    flat: list[dict[str, Any]] = []
    for entry in _tree_entries(req, tree_sha):
        path = f"{prefix}{entry['path']}"
        flat.append({**entry, "path": path})
        if entry["type"] != "tree":
            continue
        if entry["sha"] in _writes(req.state)["trees"]:
            flat.extend(_flatten_tree(req, entry["sha"], f"{path}/"))
            continue
        data = _fetch_json(req, f"{req.base}/git/trees/{entry['sha']}?recursive=1")
        for child in (data or {}).get("tree") or []:
            flat.append(
                {
                    **{k: child[k] for k in ("mode", "type", "sha")},
                    "path": f"{path}/{child['path']}",
                }
            )
    return flat


def _own_tree_answer(req: GitHubRequest, tree_sha: str) -> dict[str, Any]:
    entries = (
        _flatten_tree(req, tree_sha, "")
        if _query_value(req.query, "recursive")
        else _writes(req.state)["trees"][tree_sha]
    )
    _mark_tree(req.state, {"sha": tree_sha, "tree": entries})
    return _result(
        200, {"sha": tree_sha, "tree": entries, "truncated": False}, "replay-writes"
    )


def _forward_tree(req: GitHubRequest, sha: str, treatment: str) -> dict[str, Any]:
    recursive = "?recursive=1" if _query_value(req.query, "recursive") else ""
    status, headers, raw, source = _fetch(
        req.upstream, req.name, f"{req.base}/git/trees/{sha}{recursive}", keep=True
    )
    answer = _forwarded(status, headers, raw, treatment, source)
    if status == 200:
        _mark_tree(req.state, answer.get("json"))
    return answer


def _read_tree(req: GitHubRequest, ref: str) -> dict[str, Any]:
    writes = _writes(req.state)
    if ref in writes["trees"]:
        return _own_tree_answer(req, ref)
    if ref in writes["commits"]:
        tree_sha = writes["commits"][ref]["tree"]
        if tree_sha in writes["trees"]:
            return _own_tree_answer(req, tree_sha)
        return _forward_tree(req, tree_sha, "replay-writes")
    if ref in req.state["served"]["trees"]:
        return _forward_tree(req, ref, "commit")
    sha, treatment = _commit_for(req, ref)
    if sha is None:
        return _not_found(treatment)
    if sha in writes["commits"]:
        return _read_tree(req, sha)
    return _forward_tree(req, sha, treatment)


def _read_blob(req: GitHubRequest, sha: str) -> dict[str, Any]:
    blobs = _writes(req.state)["blobs"]
    if sha in blobs:
        content = base64.b64decode(blobs[sha])
        return _result(
            200,
            {
                "sha": sha,
                "size": len(content),
                "encoding": "base64",
                "content": blobs[sha],
            },
            "replay-writes",
        )
    if sha not in req.state["served"]["blobs"]:
        return _not_found("refused")
    status, headers, raw, source = _fetch(
        req.upstream, req.name, f"{req.base}/git/blobs/{sha}", keep=True
    )
    return _forwarded(status, headers, raw, "commit", source)


def _read_git_commit(req: GitHubRequest, sha: str) -> dict[str, Any]:
    own = _writes(req.state)["commits"].get(sha)
    if own is not None:
        return _result(200, _git_commit_response(own), "replay-writes")
    full = available_commit(req.state, req.upstream, req.repo, sha)
    if full is None:
        return _not_found("refused")
    status, headers, raw, source = _fetch(
        req.upstream, req.name, f"{req.base}/git/commits/{full}", keep=True
    )
    answer = _forwarded(status, headers, raw, "commit", source)
    if status == 200:
        _mark_commit(req.state, answer.get("json"))
    return answer


def _read_branches_where_head(req: GitHubRequest, sha: str) -> dict[str, Any]:
    heads = [
        {"name": n, "commit": {"sha": s}, "protected": False}
        for n, s in _branches(req.state, req.repo).items()
        if s == sha
    ]
    return _result(200, heads, "ref-list-at-trace-time")


def _read_commit(req: GitHubRequest, ref: str) -> dict[str, Any]:
    sha, treatment = _commit_for(req, ref)
    if sha is None:
        return _sha_not_found(treatment, ref)
    own = _writes(req.state)["commits"].get(sha)
    if own is not None:
        return _result(200, commit_response(sha, own), "replay-writes")
    status, headers, raw, source = _fetch(
        req.upstream, req.name, f"{req.base}/commits/{sha}", keep=True
    )
    answer = _forwarded(status, headers, raw, treatment, source)
    if status == 200:
        _mark_commit(req.state, answer.get("json"))
    return answer


def _read_history(req: GitHubRequest) -> dict[str, Any]:
    sha, treatment = _commit_for(req, _query_value(req.query, "sha"))
    if sha is None:
        return _not_found(treatment)
    own = []
    commits = _writes(req.state)["commits"]
    walk: str | None = sha
    while walk in commits:
        commit = commits[walk]
        own.append(commit_response(walk, commit))
        walk = commit["parents"][0] if commit["parents"] else None
    if walk is None:
        return _result(200, own, "replay-writes")
    params = {k: v for k, v in req.query.items() if k != "sha"}
    params["sha"] = walk
    status, headers, raw, source = _fetch(
        req.upstream, req.name, f"{req.base}/commits?{_query_string(params)}", keep=True
    )
    answer = _forwarded(
        status, headers, raw, "replay-writes" if own else treatment, source
    )
    if status == 200 and isinstance(answer.get("json"), list):
        for item in answer["json"]:
            _mark_commit(req.state, item)
        answer["json"] = own + answer["json"]
    return answer


def _blob_text(req: GitHubRequest, sha: str | None) -> list[str] | None:
    if sha is None:
        return []
    content = _blob(req, sha)
    if len(content) > DIFF_MAX_BLOB_BYTES or b"\0" in content:
        return None
    return content.decode("utf-8", "replace").splitlines(keepends=True)


def _file_change(
    req: GitHubRequest,
    path: str,
    old: dict[str, Any] | None,
    new: dict[str, Any] | None,
) -> dict[str, Any]:
    status = "added" if old is None else "removed" if new is None else "modified"
    change: dict[str, Any] = {
        "filename": path,
        "status": status,
        "sha": (new or old or {}).get("sha"),
    }
    before = _blob_text(req, old["sha"] if old else None)
    after = _blob_text(req, new["sha"] if new else None)
    if before is None or after is None:
        return {**change, "additions": 0, "deletions": 0, "changes": 0}
    lines = list(difflib.unified_diff(before, after, n=3))[2:]
    additions = sum(1 for line in lines if line.startswith("+"))
    deletions = sum(1 for line in lines if line.startswith("-"))
    return {
        **change,
        "additions": additions,
        "deletions": deletions,
        "changes": additions + deletions,
        "patch": "".join(lines),
    }


def _diff_trees(
    req: GitHubRequest, old_sha: str | None, new_sha: str | None, prefix: str
) -> list[dict[str, Any]]:
    if old_sha == new_sha:
        return []
    old = {e["path"]: e for e in _tree_entries(req, old_sha)} if old_sha else {}
    new = {e["path"]: e for e in _tree_entries(req, new_sha)} if new_sha else {}
    files: list[dict[str, Any]] = []
    for name in sorted(set(old) | set(new)):
        before, after = old.get(name), new.get(name)
        if before and after and before["sha"] == after["sha"]:
            continue
        path = f"{prefix}{name}"
        old_tree = before["sha"] if before and before["type"] == "tree" else None
        new_tree = after["sha"] if after and after["type"] == "tree" else None
        if old_tree or new_tree:
            files.extend(_diff_trees(req, old_tree, new_tree, f"{path}/"))
        old_blob = before if before and before["type"] == "blob" else None
        new_blob = after if after and after["type"] == "blob" else None
        if old_blob or new_blob:
            files.append(_file_change(req, path, old_blob, new_blob))
    return files


def _own_compare(req: GitHubRequest, base_sha: str, head_sha: str) -> dict[str, Any]:
    commits = _writes(req.state)["commits"]
    chain: list[dict[str, Any]] = []
    walk: str | None = head_sha
    while walk is not None and walk != base_sha and walk in commits:
        chain.append(commit_response(walk, commits[walk]))
        parents = commits[walk]["parents"]
        walk = parents[0] if parents else None
    if walk != base_sha:
        return _result(
            501,
            {
                "message": "The GitHub sandbox compares the run's own commits only "
                "against a commit on their first-parent history."
            },
            "replay-writes",
        )
    files = _diff_trees(
        req, _commit_tree(req, base_sha), _commit_tree(req, head_sha), ""
    )
    return _result(
        200,
        {
            "status": "identical" if not chain else "ahead",
            "ahead_by": len(chain),
            "behind_by": 0,
            "total_commits": len(chain),
            "base_commit": {"sha": base_sha},
            "merge_base_commit": {"sha": base_sha},
            "commits": list(reversed(chain)),
            "files": files,
        },
        "replay-writes",
    )


def _read_compare(req: GitHubRequest, base: str, head: str) -> dict[str, Any]:
    base_sha, base_treatment = _commit_for(req, base)
    head_sha, head_treatment = _commit_for(req, head)
    if base_sha is None or head_sha is None:
        return _not_found(
            "refused"
            if "refused" in (base_treatment, head_treatment)
            else "branch-to-commit"
        )
    commits = _writes(req.state)["commits"]
    if base_sha in commits or head_sha in commits:
        return _own_compare(req, base_sha, head_sha)
    query = f"?{_query_string(req.query)}" if req.query else ""
    status, headers, raw, source = _fetch(
        req.upstream,
        req.name,
        f"{req.base}/compare/{base_sha}...{head_sha}{query}",
        keep=True,
    )
    return _forwarded(status, headers, raw, "branch-to-commit", source)


def _download_archive(
    req: GitHubRequest, sha: str, kind: str
) -> tuple[Path | None, dict[str, Any] | None, str]:
    folder = _repo_dir(req.upstream, req.name) / "archives"
    target = folder / f"{sha}.{ARCHIVE_SUFFIXES[kind]}"
    with _archive_lock:
        if req.upstream.cached and target.exists():
            return target, None, "cache"
        status, headers, body = req.upstream.reader(f"{req.base}/{kind}/{sha}", "*/*")
        if status != 200:
            return (
                None,
                _forwarded(status, _kept_headers(headers), body, "commit", "github"),
                "github",
            )
        folder.mkdir(parents=True, exist_ok=True)
        partial = target.with_name(target.name + ".partial")
        partial.write_bytes(body)
        partial.replace(target)
        return target, None, "github"


def _read_archive(req: GitHubRequest, kind: str, ref: str | None) -> dict[str, Any]:
    sha, treatment = _commit_for(req, ref)
    if sha is None or sha in _writes(req.state)["commits"]:
        return _not_found(treatment)
    archive, failed, source = _download_archive(req, sha, kind)
    if archive is None:
        return failed or _not_found(treatment)
    return {
        "status": 200,
        "headers": {"Content-Type": ARCHIVE_TYPES[kind]},
        "file": str(archive),
        "treatment": treatment,
        "source": source,
    }


def _page(query: dict[str, Any], rows: list[Any]) -> list[Any]:
    per_page = min(int(_query_value(query, "per_page") or "30"), 100)
    page = int(_query_value(query, "page") or "1")
    return rows[(page - 1) * per_page : page * per_page]


def _read_branch_list(req: GitHubRequest) -> dict[str, Any]:
    rows = [
        {
            "name": n,
            "commit": {"sha": s, "url": f"{API_URL}{req.base}/commits/{s}"},
            "protected": False,
        }
        for n, s in sorted(_branches(req.state, req.repo).items())
    ]
    return _result(200, _page(req.query, rows), "ref-list-at-trace-time")


def _read_tag_list(req: GitHubRequest) -> dict[str, Any]:
    rows = [
        {
            "name": n,
            "commit": {"sha": s, "url": f"{API_URL}{req.base}/commits/{s}"},
            "zipball_url": f"{API_URL}{req.base}/zipball/refs/tags/{n}",
            "tarball_url": f"{API_URL}{req.base}/tarball/refs/tags/{n}",
        }
        for n, s in sorted(req.repo["tags"].items(), reverse=True)
    ]
    return _result(200, _page(req.query, rows), "ref-list-at-trace-time")


def _read_branch(req: GitHubRequest, branch: str) -> dict[str, Any]:
    name = urllib.parse.unquote(branch)
    sha = _branches(req.state, req.repo).get(name)
    if sha is None:
        return _not_found("ref-list-at-trace-time", "Branch not found")
    own = _writes(req.state)["commits"].get(sha)
    if own is not None:
        return _result(
            200,
            {"name": name, "commit": commit_response(sha, own), "protected": False},
            "ref-list-at-trace-time",
        )
    _remember_head(req.state, req.repo, sha)
    status, _, raw, source = _fetch(
        req.upstream, req.name, f"{req.base}/commits/{sha}", keep=True
    )
    commit = json.loads(raw) if status == 200 else {"sha": sha}
    _mark_commit(req.state, commit)
    return _result(
        200,
        {"name": name, "commit": commit, "protected": False},
        "ref-list-at-trace-time",
        source,
    )


def _ref_rows(req: GitHubRequest, namespace: str | None) -> list[tuple[str, str]]:
    rows: list[tuple[str, str]] = []
    if namespace in (None, "heads"):
        rows += [
            (f"heads/{n}", s) for n, s in sorted(_branches(req.state, req.repo).items())
        ]
    if namespace in (None, "tags"):
        rows += [(f"tags/{n}", s) for n, s in sorted(req.repo["tags"].items())]
    return rows


def _ref_object(req: GitHubRequest, ref: str, sha: str) -> dict[str, Any]:
    return {
        "ref": f"refs/{ref}",
        "url": f"{API_URL}{req.base}/git/refs/{ref}",
        "object": {
            "sha": sha,
            "type": "commit",
            "url": f"{API_URL}{req.base}/git/commits/{sha}",
        },
    }


def _read_refs(
    req: GitHubRequest, kind: str, namespace: str | None, name: str | None
) -> dict[str, Any]:
    wanted = f"{namespace}/{urllib.parse.unquote(name or '')}" if namespace else ""
    rows = _ref_rows(req, namespace)
    exact = [_ref_object(req, r, s) for r, s in rows if r == wanted]
    matching = [_ref_object(req, r, s) for r, s in rows if r.startswith(wanted)]
    if kind == "matching-refs":
        return _result(200, matching, "ref-list-at-trace-time")
    if kind == "ref":
        if not exact:
            return _not_found("ref-list-at-trace-time")
        return _result(200, exact[0], "ref-list-at-trace-time")
    if exact:
        return _result(200, exact[0], "ref-list-at-trace-time")
    if not matching:
        return _not_found("ref-list-at-trace-time")
    return _result(200, matching, "ref-list-at-trace-time")


def _created_by_trace_time(
    state: dict[str, Any], item: Any, field: str = "created_at"
) -> bool:
    captured = state.get("capturedAt")
    created = item.get(field) if isinstance(item, dict) else None
    if not captured or not created:
        return True
    return parse_time(created) <= parse_time(captured)


def _read_pull_or_issue_list(req: GitHubRequest, kind: str) -> dict[str, Any]:
    query = f"?{_query_string(req.query)}" if req.query else ""
    status, headers, raw, source = _fetch(
        req.upstream, req.name, f"{req.base}/{kind}{query}", keep=False
    )
    if status != 200:
        return _forwarded(status, headers, raw, "outside-git-approximate", source)
    items = [i for i in json.loads(raw) if _created_by_trace_time(req.state, i)]
    if kind == "pulls":
        own = _writes(req.state)["pulls"].get(req.name) or {}
        items = [own[n] for n in sorted(own, key=int)] + items
    return _result(200, items, "outside-git-approximate", source)


def _next_id(state: dict[str, Any]) -> int:
    writes = _writes(state)
    found = int(writes["nextId"])
    writes["nextId"] = found + 1
    return found


def _kept(state: dict[str, Any], group: str, repo: str, key: str) -> list[Any]:
    return list((_writes(state)[group].get(repo) or {}).get(key) or [])


def _keep(state: dict[str, Any], group: str, repo: str, key: str, item: Any) -> None:
    _writes(state)[group].setdefault(repo, {}).setdefault(key, []).append(item)


def _with_edits(state: dict[str, Any], repo: str, item: Any) -> Any:
    if not isinstance(item, dict):
        return item
    edit = (_writes(state)["commentEdits"].get(repo) or {}).get(str(item.get("id")))
    return item if edit is None else {**item, **edit}


def _feedback_group(kind: str, sub: str) -> str | None:
    if kind == "issues" and sub == "/comments":
        return "comments"
    if kind == "pulls":
        return PULL_FEEDBACK.get(sub.lstrip("/"))
    return None


@dataclass(frozen=True)
class PullPart:
    name: str
    path: Callable[[str, str], str]
    rows: str | None = None
    query: dict[str, str] | None = None
    accept: str | None = None
    single: bool = False


PULL_PARTS: tuple[PullPart, ...] = (
    PullPart("diff", lambda n, _s: f"/pulls/{n}", accept=DIFF_ACCEPT, single=True),
    PullPart("issue", lambda n, _s: f"/issues/{n}", single=True),
    PullPart("files", lambda n, _s: f"/pulls/{n}/files"),
    PullPart("commits", lambda n, _s: f"/pulls/{n}/commits"),
    PullPart("reviewComments", lambda n, _s: f"/pulls/{n}/comments"),
    PullPart("reviews", lambda n, _s: f"/pulls/{n}/reviews"),
    PullPart("comments", lambda n, _s: f"/issues/{n}/comments"),
    PullPart("statuses", lambda _n, sha: f"/commits/{sha}/statuses"),
    PullPart("status", lambda _n, sha: f"/commits/{sha}/status", rows="statuses"),
    PullPart(
        "checkRuns",
        lambda _n, sha: f"/commits/{sha}/check-runs",
        rows="check_runs",
        query={"filter": "all"},
    ),
)
PULL_SUBS = {
    "/files": "files",
    "/commits": "commits",
    "/comments": "reviewComments",
    "/reviews": "reviews",
}
COMMIT_SUBS = {"statuses": "statuses", "status": "status", "check-runs": "checkRuns"}
PULL_PART_PATH = re.compile(r"^/(pulls|issues)/(\d+)(/[a-z_-]+)?$")
COMMIT_PART_PATH = re.compile(r"^/commits/([0-9a-f]{40})/(statuses|status|check-runs)$")


def _is_json_accept(accept: str) -> bool:
    return accept == JSON_ACCEPT or "json" in accept or accept == "*/*"


def pull_target(rest: str, accept: str) -> tuple[str | None, str | None, str] | None:
    commit = COMMIT_PART_PATH.match(rest)
    if commit:
        return None, commit.group(1), COMMIT_SUBS[commit.group(2)]
    found = PULL_PART_PATH.match(rest)
    if found is None:
        return None
    kind, number, sub = found.groups()
    if kind == "issues":
        if sub is None:
            return number, None, "issue"
        return (number, None, "comments") if sub == "/comments" else None
    if sub is not None:
        part = PULL_SUBS.get(sub)
        return None if part is None else (number, None, part)
    if accept == DIFF_ACCEPT:
        return number, None, "diff"
    return (number, None, "pull") if _is_json_accept(accept) else None


def _read_all_pages(req: PullSource, path: str, part: PullPart) -> Any:
    rows: list[Any] = []
    first: Any = None
    for page in range(1, WHOLE_MAX_PAGES + 1):
        query = {
            **(part.query or {}),
            "page": str(page),
            "per_page": str(WHOLE_PER_PAGE),
        }
        status, headers, raw, _ = _fetch(
            req.upstream,
            req.name,
            f"{req.base}{path}?{_query_string(query)}",
            keep=False,
        )
        if status != 200:
            return MISSING
        body = _decoded(raw)
        if first is None:
            first = body
        listed = body.get(part.rows) if part.rows and isinstance(body, dict) else body
        rows.extend(item for item in listed or [] if isinstance(item, dict))
        if _is_last_page(headers):
            break
    if part.rows:
        return {**(first if isinstance(first, dict) else {}), part.rows: rows}
    return rows


def _read_pull_part(req: PullSource, part: PullPart, number: str, head_sha: str) -> Any:
    path = part.path(number, head_sha)
    if not part.single:
        if not head_sha and path.startswith("/commits/"):
            return MISSING
        return _read_all_pages(req, path, part)
    status, _, raw, _ = _fetch(
        req.upstream,
        req.name,
        f"{req.base}{path}",
        keep=False,
        accept=part.accept or JSON_ACCEPT,
    )
    if status != 200:
        return MISSING
    if part.accept == DIFF_ACCEPT:
        return raw.decode("utf-8", "replace")
    return _decoded(raw)


def read_whole_issue(req: PullSource, number: str) -> Any:
    status, _, raw, _ = _fetch(
        req.upstream, req.name, f"{req.base}/issues/{number}", keep=False
    )
    if status == 404:
        return None
    if status != 200:
        raise RuntimeError(f"GitHub answered {status} for issue {number}.")
    parts: dict[str, Any] = {"issue": _decoded(raw)}
    for part in PULL_PARTS:
        if part.name == "comments":
            found = _read_pull_part(req, part, number, "")
            if found is not MISSING:
                parts[part.name] = found
    return {"readAt": now_iso(), "headSha": "", "parts": parts}


def read_whole_pull(req: PullSource, number: str) -> Any:
    status, _, raw, _ = _fetch(
        req.upstream, req.name, f"{req.base}/pulls/{number}", keep=False
    )
    if status == 404:
        return read_whole_issue(req, number)
    if status != 200:
        raise RuntimeError(f"GitHub answered {status} for pull request {number}.")
    pull = _decoded(raw)
    head = pull.get("head") if isinstance(pull.get("head"), dict) else {}
    head_sha = str(head.get("sha") or "")
    parts: dict[str, Any] = {"pull": pull}
    for part in PULL_PARTS:
        found = _read_pull_part(req, part, number, head_sha)
        if found is not MISSING:
            parts[part.name] = found
    return {"readAt": now_iso(), "headSha": head_sha, "parts": parts}


def _saved_pulls(req: GitHubRequest) -> dict[str, Any]:
    return (req.state.get("wholePulls") or {}).get(req.name) or {}


def _whole_pull(req: GitHubRequest, number: str) -> Any:
    return _saved_pulls(req).get(number)


def _pull_at_head(req: GitHubRequest, sha: str) -> str | None:
    for number, pull in _saved_pulls(req).items():
        if pull is not None and pull.get("headSha") == sha:
            return number
    return None


def read_pull_at_head(source: PullSource, sha: str) -> str | None:
    status, _, raw, _ = _fetch(
        source.upstream, source.name, f"{source.base}/commits/{sha}/pulls", keep=False
    )
    if status != 200:
        return None
    numbers = sorted(
        int(pull["number"])
        for pull in _decoded(raw) or []
        if isinstance(pull, dict)
        and isinstance(pull.get("head"), dict)
        and pull["head"].get("sha") == sha
    )
    return str(numbers[0]) if numbers else None


def _since_filter(query: dict[str, Any], rows: list[Any]) -> list[Any]:
    since = _query_value(query, "since")
    try:
        moment = parse_time(since) if since else None
    except ValueError:
        moment = None
    if moment is None:
        return rows
    return [
        row
        for row in rows
        if parse_time(str(row.get("updated_at") or row.get("created_at"))) >= moment
    ]


def _check_run_filter(query: dict[str, Any], rows: list[Any]) -> list[Any]:
    wanted_name = _query_value(query, "check_name")
    wanted_status = _query_value(query, "status")
    found = [
        check
        for check in rows
        if (wanted_name is None or check.get("name") == wanted_name)
        and (wanted_status is None or check.get("status") == wanted_status)
    ]
    if _query_value(query, "filter") == "all":
        return found
    latest: dict[Any, Any] = {}
    for check in found:
        seen = latest.get(check.get("name"))
        if seen is None or int(check.get("id") or 0) > int(seen.get("id") or 0):
            latest[check.get("name")] = check
    return [check for check in found if latest.get(check.get("name")) is check]


def _page_links(req: GitHubRequest, rest: str, total: int) -> dict[str, str]:
    per_page = min(int(_query_value(req.query, "per_page") or "30"), 100)
    page = int(_query_value(req.query, "page") or "1")
    last = max(1, -(-total // per_page))
    if page >= last:
        return {}

    def link(to: int) -> str:
        query = _query_string({**req.query, "page": str(to)})
        return f"<{API_URL}{req.base}{rest}?{query}>"

    return {"Link": f'{link(page + 1)}; rel="next", {link(last)}; rel="last"'}


Fetched = tuple[int, dict[str, str], bytes, str]


def _saved_fetched(body: Any, headers: dict[str, str] | None = None) -> Fetched:
    return (
        200,
        {"Content-Type": JSON_TYPE, **(headers or {})},
        json.dumps(body).encode(),
        "saved",
    )


def _answer_from_pull(
    req: GitHubRequest, rest: str, part: str, pull: dict[str, Any]
) -> Fetched | None:
    parts = pull.get("parts") or {}
    if part not in parts:
        return None
    saved = parts[part]
    if part == "diff":
        return 200, {"Content-Type": DIFF_TYPE}, str(saved).encode(), "saved"
    if part in ("pull", "issue"):
        return _saved_fetched(saved)
    if part in ("status", "checkRuns"):
        key = "statuses" if part == "status" else "check_runs"
        every = list(saved.get(key) or [])
        rows = _check_run_filter(req.query, every) if part == "checkRuns" else every
        body = {**saved, "total_count": len(rows), key: _page(req.query, rows)}
        return _saved_fetched(body, _page_links(req, rest, len(rows)))
    rows = _since_filter(req.query, list(saved or []))
    return _saved_fetched(_page(req.query, rows), _page_links(req, rest, len(rows)))


def _saved_pull_answer(req: GitHubRequest, rest: str, accept: str) -> Fetched | None:
    target = pull_target(rest, accept)
    if target is None:
        return None
    number, sha, part = target
    if number is None:
        number = _pull_at_head(req, sha or "")
    if number is None:
        return None
    pull = _whole_pull(req, number)
    if not isinstance(pull, dict) or (sha is not None and pull.get("headSha") != sha):
        return None
    return _answer_from_pull(req, rest, part, pull)


def _fetch_pull_path(
    req: GitHubRequest, rest: str, accept: str = JSON_ACCEPT
) -> Fetched:
    if req.upstream.whole_objects:
        saved = _saved_pull_answer(req, rest, accept)
        if saved is not None:
            return saved
    query = f"?{_query_string(req.query)}" if req.query else ""
    return _fetch(
        req.upstream, req.name, f"{req.base}{rest}{query}", keep=False, accept=accept
    )


def _saved_by_id(req: GitHubRequest, parts: tuple[str, ...], item_id: str) -> Any:
    if not req.upstream.whole_objects:
        return None
    for pull in (req.state.get("wholePulls", {}).get(req.name) or {}).values():
        if pull is None:
            continue
        for part in parts:
            saved = (pull.get("parts") or {}).get(part)
            rows = saved.get("check_runs") if isinstance(saved, dict) else saved
            for row in rows or []:
                if isinstance(row, dict) and str(row.get("id")) == item_id:
                    return row
    return None


def _read_feedback(
    req: GitHubRequest, kind: str, number: str, group: str, own_pull: bool
) -> dict[str, Any]:
    kept = _kept(req.state, group, req.name, number)
    if own_pull:
        return _result(200, _page(req.query, kept), "replay-writes")
    sub = "comments" if group != "reviews" else "reviews"
    status, headers, raw, source = _fetch_pull_path(req, f"/{kind}/{number}/{sub}")
    if status != 200:
        return _forwarded(status, headers, raw, "outside-git-approximate", source)
    listed = json.loads(raw)
    real = [
        _with_edits(req.state, req.name, item)
        for item in listed
        if _created_by_trace_time(req.state, item)
        or str(item.get("id"))
        in (_writes(req.state)["commentEdits"].get(req.name) or {})
    ]
    shown = real + kept if _shows_kept(headers, listed, req.query) else real
    return _result(200, shown, "outside-git-approximate", source, headers)


def _is_last_page(headers: dict[str, str]) -> bool:
    return 'rel="next"' not in (headers.get("Link") or "")


def _is_first_page(query: dict[str, Any]) -> bool:
    return int(_query_value(query, "page") or "1") <= 1


def _shows_kept(
    headers: dict[str, str], listed: list[Any], query: dict[str, Any]
) -> bool:
    return _is_last_page(headers) and (bool(listed) or _is_first_page(query))


def _real_for_commit(
    req: GitHubRequest, sha: str, sub: str
) -> tuple[int, dict[str, str], bytes, str] | None:
    if sha in _writes(req.state)["commits"]:
        return None
    return _fetch_pull_path(req, f"/commits/{sha}/{sub}")


def _read_statuses(req: GitHubRequest, ref: str) -> dict[str, Any]:
    sha, treatment = _commit_for(req, ref)
    if sha is None:
        return _sha_not_found(treatment, ref)
    kept = list(reversed(_kept(req.state, "statuses", req.name, sha)))
    fetched = _real_for_commit(req, sha, "statuses")
    if fetched is None:
        return _result(200, _page(req.query, kept), "replay-writes")
    status, headers, raw, source = fetched
    if status != 200:
        return _forwarded(status, headers, raw, "outside-git-approximate", source)
    listed = json.loads(raw)
    real = [i for i in listed if _created_by_trace_time(req.state, i)]
    shown = kept + real if _shows_kept(headers, listed, req.query) else real
    return _result(200, shown, "outside-git-approximate", source, headers)


def _latest_per_context(statuses: list[Any]) -> list[Any]:
    latest: dict[Any, Any] = {}
    for status in statuses:
        latest.setdefault(status.get("context"), status)
    return list(latest.values())


def _combined_state(statuses: list[Any]) -> str:
    states = [status.get("state") for status in statuses]
    if any(state in ("error", "failure") for state in states):
        return "failure"
    if not states or "pending" in states:
        return "pending"
    return "success"


def _read_combined_status(req: GitHubRequest, ref: str) -> dict[str, Any]:
    sha, treatment = _commit_for(req, ref)
    if sha is None:
        return _sha_not_found(treatment, ref)
    kept = list(reversed(_kept(req.state, "statuses", req.name, sha)))
    fetched = _real_for_commit(req, sha, "status")
    if fetched is None:
        status, headers, source = 200, {}, "sandbox"
        body: dict[str, Any] = {
            "sha": sha,
            "statuses": [],
            "total_count": 0,
            "commit_url": f"{API_URL}{req.base}/commits/{sha}",
            "url": f"{API_URL}{req.base}/commits/{sha}/status",
        }
    else:
        status, headers, raw, source = fetched
        if status != 200:
            return _forwarded(status, headers, raw, "outside-git-approximate", source)
        body = json.loads(raw)
    listed = list(body.get("statuses") or [])
    real = [s for s in listed if _created_by_trace_time(req.state, s)]
    merged = _latest_per_context(kept + real)
    shown = (
        merged if _shows_kept(headers, listed, req.query) else _latest_per_context(real)
    )
    complete = _is_last_page(headers) and _is_first_page(req.query)
    elsewhere = (
        [{"state": body["state"]}]
        if not complete and isinstance(body.get("state"), str)
        else []
    )
    earlier = int(body.get("total_count") or len(listed)) - len(listed)
    answer = {
        **body,
        "state": _combined_state(merged + elsewhere),
        "statuses": shown,
        "total_count": earlier + len(merged),
    }
    treatment = "replay-writes" if fetched is None else "outside-git-approximate"
    return _result(200, answer, treatment, source, headers)


def _kept_check_runs(req: GitHubRequest, sha: str) -> list[dict[str, Any]]:
    wanted_name = _query_value(req.query, "check_name")
    wanted_status = _query_value(req.query, "status")
    found = [
        check
        for check in reversed(_kept(req.state, "checkRuns", req.name, sha))
        if (wanted_name is None or check.get("name") == wanted_name)
        and (wanted_status is None or check.get("status") == wanted_status)
    ]
    if _query_value(req.query, "filter") == "all":
        return found
    latest: dict[Any, dict[str, Any]] = {}
    for check in found:
        latest.setdefault(check.get("name"), check)
    return list(latest.values())


def _read_check_runs(req: GitHubRequest, ref: str) -> dict[str, Any]:
    sha, treatment = _commit_for(req, ref)
    if sha is None:
        return _sha_not_found(treatment, ref)
    kept = _kept_check_runs(req, sha)
    fetched = _real_for_commit(req, sha, "check-runs")
    if fetched is None:
        rows = _page(req.query, kept)
        return _result(
            200, {"total_count": len(kept), "check_runs": rows}, "replay-writes"
        )
    status, headers, raw, source = fetched
    if status != 200:
        return _forwarded(status, headers, raw, "outside-git-approximate", source)
    body = json.loads(raw)
    listed = list(body.get("check_runs") or [])
    replaced = (
        set()
        if _query_value(req.query, "filter") == "all"
        else {check.get("name") for check in kept}
    )
    real = [
        check
        for check in listed
        if _created_by_trace_time(req.state, check, "started_at")
        and check.get("name") not in replaced
    ]
    rows = kept + real if _shows_kept(headers, listed, req.query) else real
    total = int(body.get("total_count") or len(listed)) - len(listed) + len(real)
    answer = {**body, "total_count": total + len(kept), "check_runs": rows}
    return _result(200, answer, "outside-git-approximate", source, headers)


def _read_check_run(req: GitHubRequest, check_id: str) -> dict[str, Any]:
    for checks in (_writes(req.state)["checkRuns"].get(req.name) or {}).values():
        for check in checks:
            if str(check["id"]) == check_id:
                return _result(200, check, "replay-writes")
    saved = _saved_by_id(req, ("checkRuns",), check_id)
    if saved is not None:
        return _result(200, saved, "outside-git-approximate", "saved")
    status, headers, raw, source = _fetch(
        req.upstream, req.name, f"{req.base}/check-runs/{check_id}", keep=False
    )
    return _forwarded(status, headers, raw, "outside-git-approximate", source)


def _read_pull_or_issue(
    req: GitHubRequest, kind: str, number: str, sub: str | None
) -> dict[str, Any]:
    own = (_writes(req.state)["pulls"].get(req.name) or {}).get(number)
    group = _feedback_group(kind, sub or "")
    if group is not None:
        return _read_feedback(req, kind, number, group, own is not None)
    if own is not None and not sub:
        return _result(200, own, "replay-writes")
    status, headers, raw, source = _fetch_pull_path(
        req, f"/{kind}/{number}{sub or ''}", req.accept
    )
    return _forwarded(status, headers, raw, "outside-git-approximate", source)


def _own_comment(state: dict[str, Any], repo: str, comment_id: str) -> Any:
    for group in ("comments", "reviewComments"):
        for items in (_writes(state)[group].get(repo) or {}).values():
            for item in items:
                if str(item.get("id")) == comment_id:
                    return item
    return None


def _read_issue_comment(req: GitHubRequest, comment_id: str) -> dict[str, Any]:
    own = _own_comment(req.state, req.name, comment_id)
    if own is not None:
        return _result(200, own, "replay-writes")
    saved = _saved_by_id(req, ("comments",), comment_id)
    if saved is not None:
        found = _with_edits(req.state, req.name, saved)
        return _result(200, found, "outside-git-approximate", "saved")
    status, headers, raw, source = _fetch(
        req.upstream, req.name, f"{req.base}/issues/comments/{comment_id}", keep=False
    )
    if status != 200:
        return _forwarded(status, headers, raw, "outside-git-approximate", source)
    found = _with_edits(req.state, req.name, json.loads(raw))
    return _result(200, found, "outside-git-approximate", source)


READS: tuple[tuple[str, Callable[..., dict[str, Any]]], ...] = (
    (r"^$", _read_repo_info),
    (r"^/contents(?:/(?P<path>.*))?$", _read_contents),
    (r"^/readme(?P<folder>/.*)?$", _read_readme),
    (r"^/git/trees/(?P<ref>.+)$", _read_tree),
    (r"^/git/blobs/(?P<sha>[0-9a-f]{40})$", _read_blob),
    (r"^/git/commits/(?P<sha>[0-9a-f]{7,40})$", _read_git_commit),
    (r"^/commits/(?P<sha>.+?)/branches-where-head$", _read_branches_where_head),
    (r"^/commits/(?P<ref>.+?)/statuses$", _read_statuses),
    (r"^/commits/(?P<ref>.+?)/status$", _read_combined_status),
    (r"^/commits/(?P<ref>.+?)/check-runs$", _read_check_runs),
    (r"^/commits/(?P<ref>.+)$", _read_commit),
    (r"^/commits$", _read_history),
    (r"^/compare/(?P<base>.+?)\.\.\.(?P<head>.+)$", _read_compare),
    (r"^/(?P<kind>tarball|zipball)(?:/(?P<ref>.+))?$", _read_archive),
    (r"^/branches$", _read_branch_list),
    (r"^/branches/(?P<branch>.+)$", _read_branch),
    (r"^/tags$", _read_tag_list),
    (
        r"^/git/(?P<kind>ref|matching-refs|refs)(?:/(?P<namespace>heads|tags)(?:/(?P<name>.*))?)?/?$",
        _read_refs,
    ),
    (r"^/(?P<kind>pulls|issues)$", _read_pull_or_issue_list),
    (
        r"^/(?P<kind>pulls|issues)/(?P<number>\d+)(?P<sub>/(?:files|commits|comments|reviews|events|timeline))?$",
        _read_pull_or_issue,
    ),
    (r"^/issues/comments/(?P<comment_id>\d+)$", _read_issue_comment),
    (r"^/check-runs/(?P<check_id>\d+)$", _read_check_run),
)


def _known_commit(req: GitHubRequest, sha: Any) -> str | None:
    if not isinstance(sha, str) or not SHORT_SHA.fullmatch(sha):
        return None
    return available_commit(req.state, req.upstream, req.repo, sha)


def _write_create_ref(req: GitHubRequest) -> dict[str, Any]:
    ref = str(req.body.get("ref") or "")
    if not ref.startswith("refs/heads/"):
        return _refused(
            f"creating {ref or 'that ref'}; the sandbox takes branch refs only"
        )
    branch = ref[len("refs/heads/") :]
    if branch in _branches(req.state, req.repo):
        return _result(422, {"message": "Reference already exists"}, "replay-writes")
    sha = _known_commit(req, req.body.get("sha"))
    if sha is None:
        return _result(422, {"message": "Object does not exist"}, "replay-writes")
    writes = _writes(req.state)
    writes["branches"].setdefault(req.name, {})[branch] = sha
    deleted = writes["deletedBranches"].get(req.name) or []
    writes["deletedBranches"][req.name] = [b for b in deleted if b != branch]
    return _result(201, _ref_object(req, f"heads/{branch}", sha), "replay-writes")


def _write_move_ref(req: GitHubRequest, ref: str) -> dict[str, Any]:
    branch = urllib.parse.unquote(ref)
    current = _branches(req.state, req.repo).get(branch)
    if current is None:
        return _result(422, {"message": "Reference does not exist"}, "replay-writes")
    new = req.body.get("sha")
    commits = _writes(req.state)["commits"]
    ancestors: set[str] = set()
    walk = new
    while walk in commits:
        parents = commits[walk]["parents"]
        ancestors.update(parents)
        walk = parents[0] if parents else None
    if current not in ancestors and current != new and not req.body.get("force"):
        return _result(
            422, {"message": "Update is not a fast forward"}, "replay-writes"
        )
    if _known_commit(req, new) is None:
        return _result(422, {"message": "Object does not exist"}, "replay-writes")
    _writes(req.state)["branches"].setdefault(req.name, {})[branch] = new
    return _result(200, _ref_object(req, f"heads/{branch}", new), "replay-writes")


def _write_delete_ref(req: GitHubRequest, ref: str) -> dict[str, Any]:
    branch = urllib.parse.unquote(ref)
    writes = _writes(req.state)
    (writes["branches"].get(req.name) or {}).pop(branch, None)
    deleted = writes["deletedBranches"].setdefault(req.name, [])
    if branch not in deleted:
        deleted.append(branch)
    return _result(204, None, "replay-writes")


def _write_blob(req: GitHubRequest) -> dict[str, Any]:
    content = req.body.get("content") or ""
    raw = (
        base64.b64decode(content)
        if req.body.get("encoding") == "base64"
        else content.encode("utf-8")
    )
    sha = _store_blob(req.state, raw)
    return _result(
        201,
        {"sha": sha, "url": f"{API_URL}{req.base}/git/blobs/{sha}"},
        "replay-writes",
    )


def _usable_tree(req: GitHubRequest, sha: Any) -> bool:
    return isinstance(sha, str) and (
        sha in _writes(req.state)["trees"] or sha in req.state["served"]["trees"]
    )


def _write_tree(req: GitHubRequest) -> dict[str, Any]:
    tree = req.body.get("base_tree")
    if tree is not None and not _usable_tree(req, tree):
        return _result(
            422, {"message": "base_tree is not a valid tree oid"}, "replay-writes"
        )
    for item in req.body.get("tree") or []:
        blob_sha = (
            _store_blob(req.state, item["content"].encode("utf-8"))
            if "content" in item
            else item.get("sha")
        )
        tree = replace_path(
            req, tree, item["path"].split("/"), blob_sha, item.get("mode", "100644")
        )
    tree = tree or _store_tree(req.state, [])
    return _result(
        201,
        {
            "sha": tree,
            "tree": _writes(req.state)["trees"].get(tree, []),
            "truncated": False,
        },
        "replay-writes",
    )


def _write_commit(req: GitHubRequest) -> dict[str, Any]:
    parents = list(req.body.get("parents") or [])
    known = [_known_commit(req, parent) for parent in parents]
    if any(sha is None for sha in known):
        return _result(
            422,
            {"message": "Parent SHA does not exist or is not a commit object"},
            "replay-writes",
        )
    sha = store_commit(
        req.state,
        req.body["tree"],
        [sha for sha in known if sha is not None],
        req.body.get("message") or "",
        req.body.get("author"),
    )
    return _result(
        201, _git_commit_response(_writes(req.state)["commits"][sha]), "replay-writes"
    )


def _write_file(req: GitHubRequest, path: str) -> dict[str, Any]:
    clean = urllib.parse.unquote(path).strip("/")
    branch = req.body.get("branch") or req.repo["defaultBranch"]
    head = _branches(req.state, req.repo).get(branch)
    if head is None:
        return _not_found("replay-writes", f"Branch {branch} not found")
    tree = _commit_tree(req, head)
    existing = _find_path(req, tree, clean)
    if existing is not None and req.body.get("sha") != existing["sha"]:
        status = 409 if req.body.get("sha") else 422
        return _result(
            status,
            {"message": f"{clean} does not match {req.body.get('sha')}"},
            "replay-writes",
        )
    if req.method == "DELETE" and existing is None:
        return _not_found("replay-writes")
    blob_sha = (
        _store_blob(req.state, base64.b64decode(req.body.get("content") or ""))
        if req.method == "PUT"
        else None
    )
    new_tree = replace_path(req, tree, clean.split("/"), blob_sha) or _store_tree(
        req.state, []
    )
    commit_sha = store_commit(
        req.state,
        new_tree,
        [head],
        req.body.get("message") or f"Update {clean}",
        req.body.get("committer"),
    )
    _writes(req.state)["branches"].setdefault(req.name, {})[branch] = commit_sha
    content = None
    if blob_sha:
        content = {
            "name": clean.rsplit("/", 1)[-1],
            "path": clean,
            "sha": blob_sha,
            "size": len(base64.b64decode(_writes(req.state)["blobs"][blob_sha])),
            "type": "file",
        }
    result = {
        "content": content,
        "commit": {
            "sha": commit_sha,
            "tree": {"sha": new_tree},
            "parents": [{"sha": head}],
            "message": req.body.get("message"),
        },
    }
    return _result(201 if existing is None else 200, result, "replay-writes")


def _write_pull(req: GitHubRequest) -> dict[str, Any]:
    head_ref = str(req.body.get("head") or "")
    base_ref = str(req.body.get("base") or "")
    head, _ = _resolve(req.state, req.repo, head_ref.split(":")[-1])
    base_sha, _ = _resolve(req.state, req.repo, base_ref)
    if head is None or base_sha is None or not head_ref or not base_ref:
        return _result(
            422,
            {"message": "Validation Failed: head or base not found"},
            "replay-writes",
        )
    writes = _writes(req.state)
    number = writes["nextPull"]
    writes["nextPull"] = number + 1
    pull = {
        "number": number,
        "state": "open",
        "title": req.body.get("title", ""),
        "body": req.body.get("body"),
        "draft": bool(req.body.get("draft")),
        "created_at": now_iso(),
        "head": {"ref": head_ref, "sha": head},
        "base": {"ref": base_ref, "sha": base_sha},
        "url": f"{API_URL}{req.base}/pulls/{number}",
        "html_url": f"{GIT_URL}/{req.name}/pull/{number}",
    }
    writes["pulls"].setdefault(req.name, {})[str(number)] = pull
    return _result(201, pull, "replay-writes")


def _comment(
    req: GitHubRequest, kind: str, number: str, extra: dict[str, Any] | None = None
) -> dict[str, Any]:
    comment_id = _next_id(req.state)
    created = now_iso()
    page = "pull" if kind == "pulls" else "issues"
    return {
        "id": comment_id,
        "body": str(req.body.get("body") or ""),
        "user": REPLAY_USER,
        "created_at": created,
        "updated_at": created,
        "html_url": f"{GIT_URL}/{req.name}/{page}/{number}#issuecomment-{comment_id}",
        **(extra or {}),
    }


def _issue_exists(req: GitHubRequest, number: str) -> bool:
    if number in (_writes(req.state)["pulls"].get(req.name) or {}):
        return True
    if req.upstream.whole_objects and isinstance(_whole_pull(req, number), dict):
        return True
    status, _, _, _ = _fetch(
        req.upstream, req.name, f"{req.base}/issues/{number}", keep=True
    )
    return status == 200


def _no_issue(number: str) -> dict[str, Any]:
    return _not_found("replay-writes", f"Issue or pull request {number} not found")


def _write_issue_comment(req: GitHubRequest, number: str) -> dict[str, Any]:
    if not req.body.get("body"):
        return _result(
            422, {"message": "Validation Failed: body is missing"}, "replay-writes"
        )
    if not _issue_exists(req, number):
        return _no_issue(number)
    comment = _comment(
        req,
        "issues",
        number,
        {"issue_url": f"{API_URL}{req.base}/issues/{number}"},
    )
    _keep(req.state, "comments", req.name, number, comment)
    return _result(201, comment, "replay-writes")


def _review_comment(
    req: GitHubRequest, number: str, raw: dict[str, Any]
) -> dict[str, Any]:
    head = ((_writes(req.state)["pulls"].get(req.name) or {}).get(number) or {}).get(
        "head"
    )
    comment_id = _next_id(req.state)
    created = now_iso()
    return {
        "id": comment_id,
        "pull_request_review_id": raw.get("pull_request_review_id"),
        "body": str(raw.get("body") or ""),
        "path": raw.get("path"),
        "line": raw.get("line"),
        "side": raw.get("side") or "RIGHT",
        "start_line": raw.get("start_line"),
        "commit_id": raw.get("commit_id") or (head or {}).get("sha"),
        "in_reply_to_id": raw.get("in_reply_to"),
        "user": REPLAY_USER,
        "created_at": created,
        "updated_at": created,
        "html_url": f"{GIT_URL}/{req.name}/pull/{number}#discussion_r{comment_id}",
    }


def _write_review_comment(req: GitHubRequest, number: str) -> dict[str, Any]:
    if not req.body.get("body"):
        return _result(
            422, {"message": "Validation Failed: body is missing"}, "replay-writes"
        )
    if not _issue_exists(req, number):
        return _no_issue(number)
    comment = _review_comment(req, number, req.body)
    _keep(req.state, "reviewComments", req.name, number, comment)
    return _result(201, comment, "replay-writes")


def _write_review(req: GitHubRequest, number: str) -> dict[str, Any]:
    if not _issue_exists(req, number):
        return _no_issue(number)
    event = str(req.body.get("event") or "").upper()
    review_id = _next_id(req.state)
    review = {
        "id": review_id,
        "body": str(req.body.get("body") or ""),
        "state": REVIEW_STATES.get(event, "PENDING"),
        "commit_id": req.body.get("commit_id"),
        "user": REPLAY_USER,
        "submitted_at": now_iso() if event in REVIEW_STATES else None,
        "html_url": f"{GIT_URL}/{req.name}/pull/{number}#pullrequestreview-{review_id}",
    }
    for raw in req.body.get("comments") or []:
        if isinstance(raw, dict):
            inline = {
                "commit_id": req.body.get("commit_id"),
                **raw,
                "pull_request_review_id": review_id,
            }
            _keep(
                req.state,
                "reviewComments",
                req.name,
                number,
                _review_comment(req, number, inline),
            )
    _keep(req.state, "reviews", req.name, number, review)
    return _result(200, review, "replay-writes")


def _comment_to_edit(req: GitHubRequest, comment_id: str) -> Any:
    saved = _saved_by_id(req, ("comments",), comment_id)
    if saved is not None:
        return saved
    status, _, raw, _ = _fetch(
        req.upstream, req.name, f"{req.base}/issues/comments/{comment_id}", keep=True
    )
    return json.loads(raw) if status == 200 else None


def _write_comment_edit(req: GitHubRequest, comment_id: str) -> dict[str, Any]:
    if "body" not in req.body:
        return _result(
            422, {"message": "Validation Failed: body is missing"}, "replay-writes"
        )
    edit = {"body": str(req.body["body"]), "updated_at": now_iso()}
    own = _own_comment(req.state, req.name, comment_id)
    if own is not None:
        own.update(edit)
        return _result(200, own, "replay-writes")
    original = _comment_to_edit(req, comment_id)
    if original is None:
        return _not_found("replay-writes", f"Comment {comment_id} not found")
    _writes(req.state)["commentEdits"].setdefault(req.name, {})[comment_id] = edit
    return _result(200, {**original, **edit}, "replay-writes")


def _write_status(req: GitHubRequest, sha: str) -> dict[str, Any]:
    if req.body.get("state") not in ("error", "failure", "pending", "success"):
        return _result(
            422, {"message": "Validation Failed: state is invalid"}, "replay-writes"
        )
    status = {
        "id": _next_id(req.state),
        "state": req.body["state"],
        "context": req.body.get("context") or "default",
        "description": req.body.get("description"),
        "target_url": req.body.get("target_url"),
        "creator": REPLAY_USER,
        "created_at": now_iso(),
        "updated_at": now_iso(),
    }
    _keep(req.state, "statuses", req.name, sha, status)
    return _result(201, status, "replay-writes")


def _write_check_run(req: GitHubRequest) -> dict[str, Any]:
    if not req.body.get("name") or not req.body.get("head_sha"):
        return _result(
            422,
            {"message": "Validation Failed: name and head_sha are required"},
            "replay-writes",
        )
    check_id = _next_id(req.state)
    check = {
        "id": check_id,
        "name": req.body["name"],
        "head_sha": req.body["head_sha"],
        "status": req.body.get("status") or "queued",
        "conclusion": req.body.get("conclusion"),
        "output": req.body.get("output"),
        "started_at": now_iso(),
        "completed_at": req.body.get("completed_at"),
        "html_url": f"{GIT_URL}/{req.name}/runs/{check_id}",
    }
    _keep(req.state, "checkRuns", req.name, str(req.body["head_sha"]), check)
    return _result(201, check, "replay-writes")


def _write_check_run_update(req: GitHubRequest, check_id: str) -> dict[str, Any]:
    for checks in (_writes(req.state)["checkRuns"].get(req.name) or {}).values():
        for check in checks:
            if str(check["id"]) == check_id:
                check.update(
                    {
                        key: req.body[key]
                        for key in (
                            "status",
                            "conclusion",
                            "output",
                            "completed_at",
                            "name",
                        )
                        if key in req.body
                    }
                )
                return _result(200, check, "replay-writes")
    return _refused(f"check run {check_id} was not created in this run")


WRITES: tuple[tuple[str, str, Callable[..., dict[str, Any]]], ...] = (
    ("POST", r"^/git/refs$", _write_create_ref),
    ("PATCH", r"^/git/refs/heads/(?P<ref>.+)$", _write_move_ref),
    ("DELETE", r"^/git/refs/heads/(?P<ref>.+)$", _write_delete_ref),
    ("POST", r"^/git/blobs$", _write_blob),
    ("POST", r"^/git/trees$", _write_tree),
    ("POST", r"^/git/commits$", _write_commit),
    ("PUT", r"^/contents/(?P<path>.+)$", _write_file),
    ("DELETE", r"^/contents/(?P<path>.+)$", _write_file),
    ("POST", r"^/pulls$", _write_pull),
    ("POST", r"^/issues/(?P<number>\d+)/comments$", _write_issue_comment),
    ("PATCH", r"^/issues/comments/(?P<comment_id>\d+)$", _write_comment_edit),
    ("POST", r"^/pulls/(?P<number>\d+)/comments$", _write_review_comment),
    ("POST", r"^/pulls/(?P<number>\d+)/reviews$", _write_review),
    ("POST", r"^/statuses/(?P<sha>[0-9a-f]{40})$", _write_status),
    ("POST", r"^/check-runs$", _write_check_run),
    ("PATCH", r"^/check-runs/(?P<check_id>\d+)$", _write_check_run_update),
)


def _safe_extract(archive: Path, target: Path) -> Path:
    target.mkdir(parents=True, exist_ok=True)
    with tarfile.open(archive) as tar:
        for member in tar:
            parts = PurePosixPath(member.name).parts
            if not parts or member.name.startswith("/") or ".." in parts:
                continue
            destination = target.joinpath(*parts)
            if member.isdir():
                destination.mkdir(parents=True, exist_ok=True)
            elif member.isfile():
                destination.parent.mkdir(parents=True, exist_ok=True)
                source = tar.extractfile(member)
                if source is None:
                    continue
                with source, destination.open("wb") as out:
                    shutil.copyfileobj(source, out)
    roots = sorted(p for p in target.iterdir() if p.is_dir())
    if not roots:
        raise RuntimeError(f"the archive {archive.name} held no files")
    return roots[0]


def _extracted(req: GitHubRequest, sha: str) -> Path | dict[str, Any]:
    archive, failed, _ = _download_archive(req, sha, "tarball")
    if archive is None:
        return failed or _not_found("search-over-commit")
    target = _repo_dir(req.upstream, req.name) / "trees" / sha
    marker = target / ".complete"
    with _archive_lock:
        if req.upstream.cached and marker.exists():
            return target / marker.read_text().strip()
        if target.exists():
            shutil.rmtree(target)
        root = _safe_extract(archive, target)
        marker.write_text(root.name)
        return root


def _files_under(root: Path) -> list[Path]:
    found: list[Path] = []
    for folder, children, files in os.walk(root):
        children.sort()
        for name in sorted(files):
            path = Path(folder) / name
            if path.is_file() and not path.is_symlink():
                found.append(path)
    return found


def _search_terms(
    q: str,
) -> tuple[list[str], str | None, list[str], list[str], list[str]]:
    terms: list[str] = []
    repo_name: str | None = None
    path_filters: list[str] = []
    names: list[str] = []
    extensions: list[str] = []
    for token in SEARCH_TOKEN.findall(q):
        key, sep, value = token.partition(":")
        value = value.strip('"')
        if sep and key == "repo":
            repo_name = value
        elif sep and key == "path":
            path_filters.append(value.strip("/"))
        elif sep and key == "filename":
            names.append(value)
        elif sep and key == "extension":
            extensions.append(value.lstrip("."))
        elif sep and key in SKIPPED_SEARCH_QUALIFIERS:
            continue
        else:
            terms.append(token.strip('"'))
    return terms, repo_name, path_filters, names, extensions


def _search_code(
    state: dict[str, Any], upstream: Upstream, query: dict[str, Any]
) -> dict[str, Any]:
    terms, repo_name, path_filters, names, extensions = _search_terms(
        _query_value(query, "q") or ""
    )
    repos = state["repos"]
    if not repos:
        return _without_snapshot(state, upstream, SEARCH_CODE, repo_name or "the repo")
    repo = (
        _find_repo(state, repo_name)
        if repo_name
        else (repos[0] if len(repos) == 1 else None)
    )
    if repo is None:
        return _result(
            422,
            {
                "message": "The GitHub sandbox searches only the trace's repos. Add repo:owner/name."
            },
            "search-over-commit",
        )
    if not terms:
        return _result(
            422, {"message": "Validation Failed: no search terms"}, "search-over-commit"
        )
    req = GitHubRequest(state, upstream, repo, "GET", query, None)
    sha = repo["branches"][repo["defaultBranch"]]
    root = _extracted(req, sha)
    if isinstance(root, dict):
        return root
    items = []
    for file_path in _files_under(root):
        rel = file_path.relative_to(root).as_posix()
        if file_path.stat().st_size > SEARCH_MAX_FILE_BYTES:
            continue
        if path_filters and not any(
            rel.startswith(p + "/") or rel == p for p in path_filters
        ):
            continue
        if names and file_path.name not in names:
            continue
        if extensions and file_path.suffix.lstrip(".") not in extensions:
            continue
        data = file_path.read_bytes()
        if b"\0" in data:
            continue
        text = data.decode("utf-8", "replace")
        if not all(term in text for term in terms):
            continue
        blob_sha = git_object_sha("blob", data)
        _mark(state, "blobs", blob_sha)
        items.append(
            {
                "name": file_path.name,
                "path": rel,
                "sha": blob_sha,
                "url": f"{API_URL}{req.base}/contents/{rel}?ref={sha}",
                "git_url": f"{API_URL}{req.base}/git/blobs/{blob_sha}",
                "html_url": f"{GIT_URL}/{req.name}/blob/{sha}/{rel}",
                "repository": {"full_name": req.name, "name": req.name.split("/")[1]},
                "score": 1.0,
            }
        )
    return _result(
        200,
        {
            "total_count": len(items),
            "incomplete_results": False,
            "items": _page(query, items),
        },
        "search-over-commit",
    )


def _installation_token() -> dict[str, Any]:
    expires = datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(hours=1)
    return _result(
        201,
        {
            "token": REPLAY_TOKEN,
            "expires_at": expires.strftime("%Y-%m-%dT%H:%M:%SZ"),
            "permissions": {},
            "repository_selection": "all",
        },
        "replay-token",
    )


def _find_repo(state: dict[str, Any], name: str) -> dict[str, Any] | None:
    return next(
        (repo for repo in state["repos"] if repo["repo"].lower() == name.lower()), None
    )


def _route_repo(
    state: dict[str, Any],
    upstream: Upstream,
    method: str,
    found: re.Match[str],
    query: dict[str, Any],
    body: Any,
    accept: str | None = None,
) -> dict[str, Any]:
    name = f"{found.group('owner')}/{found.group('name')}"
    if not state["repos"]:
        what = f"{method} {found.group(0)}"
        return _without_snapshot(state, upstream, what, name)
    repo = _find_repo(state, name)
    if repo is None:
        return _not_in_snapshot(name)
    rest = found.group("rest") or ""
    req = GitHubRequest(
        state,
        upstream,
        repo,
        method,
        query,
        body if isinstance(body, dict) else {},
        accept or JSON_ACCEPT,
    )
    if method == "GET":
        for pattern, read in READS:
            matched = re.match(pattern, rest)
            if matched:
                return read(req, **matched.groupdict())
        return _refused(f"GET {rest or '/'} is outside code and history")
    for verb, pattern, write in WRITES:
        matched = re.match(pattern, rest)
        if verb == method and matched:
            return write(req, **matched.groupdict())
    return _refused(f"{method} {rest} is a write the sandbox does not take")


def answer_github_request(
    state: dict[str, Any], upstream: Upstream, params: dict[str, Any]
) -> dict[str, Any]:
    method = str(params.get("method") or "GET").upper()
    path = str(params.get("path") or "/")
    query = dict(params.get("query") or {})
    body = params.get("body")
    if method == "POST" and TOKEN_PATH.match(path):
        return _installation_token()
    if method == "GET" and path == SEARCH_CODE_PATH:
        return _search_code(state, upstream, query)
    found = REPO_PATH.match(path)
    if found is None:
        return _refused(
            f"{method} {path} is not a repo endpoint, code search, or an installation token"
        )
    return _route_repo(
        state, upstream, method, found, query, body, params.get("accept")
    )


GITHUB_READ_VERBS = frozenset({"GET", "HEAD"})


def is_github_write(call: MockOverrideCtx) -> bool:
    return str(call.kwargs.get("method") or "GET").upper() not in GITHUB_READ_VERBS


def github_accessed_object(call: MockOverrideCtx) -> str | None:
    path = call.kwargs.get("path")
    return path if isinstance(path, str) and path else None


def replay_upstream(state: dict[str, Any], upstream: Upstream) -> Upstream:
    if not upstream.whole_objects:
        return upstream
    return replace(upstream, reader=stored_reader(state), cached=False)


class GitHubWriteRefusedError(ServiceCallHeldBackError):
    pass


def _is_write(params: dict[str, Any]) -> bool:
    return str(params.get("method") or "GET").upper() not in ("GET", "HEAD")


def _fail_refused_write(params: dict[str, Any], answer: dict[str, Any]) -> None:
    method = str(params.get("method") or "GET").upper()
    if answer.get("treatment") != "refused" or not _is_write(params):
        return
    raise refuse(
        GitHubWriteRefusedError(
            f"{method} {params.get('path')} was refused by the GitHub sandbox "
            "instead of being sent to GitHub. Answer it with your own sandbox "
            "in run_scenarios()'s sandboxes, or mock the function that makes the call."
        )
    )


def answer_github_call(
    state: dict[str, Any], call: MockOverrideCtx, upstream: Upstream
) -> dict[str, Any]:
    upstream = replay_upstream(state, upstream)
    params = dict(call.kwargs)
    try:
        answer = answer_github_request(state, upstream, params)
    except GitHubNotRecordedError:
        raise
    except Exception as error:
        if _is_write(params):
            raise refuse(
                GitHubWriteRefusedError(
                    f"{params.get('method')} {params.get('path')} was not sent to "
                    "GitHub: the GitHub sandbox failed while answering it "
                    f"({error!r})."
                )
            ) from error
        return _result(500, {"message": f"GitHub sandbox error: {error!r}"}, "error")
    _fail_refused_write(params, answer)
    return answer


def is_github_call(node: SpanNodeMeta) -> bool:
    return node.trace_function_key.startswith(GITHUB_SPAN_PREFIX)


def make_upstream(
    token: str | None,
    cache_dir: str | os.PathLike[str] | None,
    reader: Reader | None,
    whole_objects: bool = False,
) -> Upstream:
    chosen_dir = cache_dir or os.environ.get(CACHE_DIR_ENV) or DEFAULT_CACHE_DIR
    return Upstream(
        reader=reader or url_reader(token or os.environ.get(TOKEN_ENV)),
        cache_dir=Path(chosen_dir).expanduser(),
        whole_objects=whole_objects,
    )


def github_sandbox(
    start: Callable[[SandboxStartCtx], Any] | None = None,
    token: str | None = None,
    cache_dir: str | os.PathLike[str] | None = None,
    mode: str = READ_REAL_WRITE_FAKE,
    _reader: Reader | None = None,
    when_no_recording: str = FAIL,
    inside_trace_only: bool = False,
) -> Sandbox:
    """The GitHub sandbox: answers GitHub REST calls during a scenario run as of the trace's time.

    It answers calls to ``api.github.com`` made through ``requests`` (which
    PyGithub and most GitHub clients use). A branch, a tag, ``HEAD`` or no
    ref is read at the commit the trace's GitHub snapshot recorded for it;
    branch and tag lists come from the snapshot; a commit named directly is
    served only if it existed at the trace's time. Writes (branches, blobs,
    trees, commits, file updates, pull requests) stay in the sandbox for the
    rest of the scenario run and never reach GitHub. Reads at a fixed commit
    are fetched from GitHub once and kept on disk. It is on by default; pass
    it only to change its mode, snapshot, token, or cache.

    Args:
        start: Builds the starting state for one scenario run from a
            ``SandboxStartCtx``. Return a snapshot:
            ``{"capturedAt": ..., "repos": [{"repo": "owner/name",
            "defaultBranch": ..., "branches": {name: sha}, "tags":
            {name: sha}}]}``. ``None`` uses the snapshot recorded on the
            original trace.
        token: A GitHub token for the reads at a fixed commit. ``None`` uses
            the ``GITHUB_TOKEN`` environment variable, then reads without
            one, which works only for public repos.
        cache_dir: Where those reads are kept. ``None`` uses
            ``BITFAB_GITHUB_CACHE_DIR``, then ``~/.cache/bitfab/github``.
        mode: ``"read-real-write-fake"`` (default) reads pull requests,
            issues, comments, reviews, statuses and check runs from GitHub on
            every read, leaving out those created after the original trace
            started. ``"test-read-whole-object"`` never reaches GitHub and
            answers every read from the state saved for the trace: when the
            original run records with
            ``Bitfab(integrations={"github": "test-read-whole-object"})``, it
            saves each pull request or issue it reads whole (comments,
            reviews, files, commits, statuses and check runs too) and the
            answers behind every other read, such as files, trees and
            commits. A read the saved state has no copy of, such as another
            pull request, a list with other filters, or a file the original
            run never opened, answers 404 Not Found and is listed as
            ``notRecorded`` in the state on the run's trace. Archives and
            code search are never saved, so they answer 404 in this mode.
            Writes stay in the sandbox in both modes. The test mode may
            change or be removed.
        when_no_recording: What a scenario run does with a trace that has no
            GitHub recording it can use (no snapshot), such as one from before GitHub
            recording was turned on. ``"fail"`` (default) fails the scenario run
            on the first call that needs GitHub's original data, even when the
            code being run catches the error, and the error names the ways to
            run the trace. ``"empty"`` starts from an empty GitHub instead: code
            search finds nothing and every other repository read or write gets a
            404, and the scenario run goes on. A trace that did record GitHub is
            run from its recording either way, and with ``start`` this has
            no effect.
        inside_trace_only: ``True`` answers only the calls your traced
            function makes before it returns. A call made outside it, such as
            one in a background task that runs after the response, goes to the
            real service, and what it writes there stays. ``False`` (default)
            answers every call during a scenario run.

    Raises:
        ValueError: When ``mode`` or ``when_no_recording`` is not one the
            sandbox has.
    """
    if mode not in GITHUB_MODES:
        raise ValueError(
            f"The GitHub sandbox has no mode {mode!r}. Its modes are "
            f"{', '.join(repr(m) for m in GITHUB_MODES)}."
        )
    upstream = make_upstream(token, cache_dir, _reader, mode == READ_WHOLE_OBJECT)
    when = checked_when_no_recording(GITHUB_SANDBOX_NAME, when_no_recording)

    def start_from_trace(ctx: SandboxStartCtx) -> dict[str, Any]:
        state = state_from_snapshot(recorded_state(ctx))
        if state["repos"] and mode != READ_WHOLE_OBJECT:
            return state
        return mark_start(state, ctx, when)

    return Sandbox(
        name=GITHUB_SANDBOX_NAME,
        match=is_github_call,
        handle=lambda state, call: answer_github_call(state, call, upstream),
        is_write=is_github_write,
        accessed_object=github_accessed_object,
        start=start_from_trace
        if start is None
        else lambda ctx: state_from_snapshot(start(ctx)),
        integration="github",
        mode=mode,
        inside_trace_only=inside_trace_only,
        load=lambda _ctx, value: keep_mark(state_from_snapshot(value), value, when),
    )
