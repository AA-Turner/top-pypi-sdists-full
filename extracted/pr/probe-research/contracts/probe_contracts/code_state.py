"""Whether a run's code can be rebuilt from git, and the names a commit + diff snapshot uses (agent feedback D61-D79).

One owner per run: `meta.code_state` on its `code_snapshot` row, `{state, reason, checked}`. The server's run reads,
`code_not_tracked` alert and run page, and the SDK's warning and `probe run check`, all say it in these words
(`probe.generated.code_state`). Stdlib only.

What a client sends. First ask `GET /v1/server/features`: only a server that lists `code_diff_snapshots` takes any of
this (an older one replaces the whole record and files a diff as `other`). Then, in this order:

1. The record: `POST /v1/runs/{run}/execution-record` with `sections` (the ones this record holds: `["code"]` from a
   launch, `["deps", "hardware", ...]` from a job; the run keeps its others), `writer` (`launch` or `job`, required with
   `sections`), `recorded_at` (when it was captured, ISO 8601: it never replaces a newer one) and the sections
   themselves. The answer holds the sections sent and the `content_hash` of the merged record, never another writer's
   sections. The keys of `code`:
   - `snapshot_id`: a new id for each snapshot; the diffs and the row below carry the same one.
   - `folder_id`: a short hash that tells the launch folder from every other (`sdk/capture/code/diff/DESIGN.md`), with
     git or without. Absent from an older client.
   - `vcs` (`git`; left out when the folder is not in git), `remote` (fetchable, no login in it), `base_commit` (what
     the diff applies to; left out when there is none), `head`, `branch`, `folder` (where in the repository the run
     started), `tree_id`.
   - `diff_sha256`: the sha256 of the stored file (the gzip, not the text); left out when nothing changed or the diff
     is not sent.
   - `changed_files`: `[{path, status, old_path, size_bytes, not_saved}]`. `status` is `added`, `modified`, `deleted`
     or `renamed`; `old_path` only on a rename; `not_saved` says why the diff does not hold the file (`over 1 MiB`;
     `not compared with the commit`: of the same size, so it may be unchanged, and too large to read in time), and
     then the state is `changes_not_saved`, unless the entry has `is_optional`: a new key file, code a tool generated, or
     what is new outside the launch folder and is no code (a config or a notebook there warns when the command names it).
     Known data left out for its size (`is_data_reference`) never warns, whatever its client says: `data_notice` names it.
     An entry whose `path` is `.`, or a submodule's own `path`, speaks for that whole repository (`62 MB, over 50 MB`;
     `reading the changes took over 10 s`: its commit is here, what differed from it is not known, `CHANGES_NOT_READ`).
     `is_repository`: nothing of the repository at `path` was saved, its commit included (`timeout`); a restore says so.
   - `submodules`: `[{path, remote, base_commit, head, diff_sha256}]`, each a commit and a diff of its own (D69).
   - `is_unanswered`: true, with no `base_commit`, when a job could not ask Probe what code its run has. Any other code
     of the run wins over it, whichever lands first.
2. The diffs the record names, each a normal upload: `POST /v1/runs/{run}/artifacts/uploads`, the PUT, then
   `/v1/artifacts/{id}/confirm` (or their `many` forms). Registering one by `uri` is refused. `kind` is
   `code_diff`, `name` is `build_code_diff_name`, the body is a gzipped `git diff --binary` with mtime 0 (so a retry has
   the same hash), and `meta` is `{snapshot_id}` for the repository's own, plus `submodule_path` (the record's `path`)
   for a submodule's.
3. A held-back file the person allowed (`probe run allow-file`): its own patch against `base_commit`, sent the same
   way, with `meta.path` and no `submodule_path`. The record does not name it.
4. The snapshot row: `POST /v1/runs/{run}/artifacts`, `kind` `code_snapshot`, `name` `code-snapshot`, `is_reference`
   true, `uri` `probe-snapshot:<snapshot_id>` (the same uri again updates the row in place), and `meta` with
   `snapshot_id`, `folder_id` and `folder` (alerts are batched by both), the commit keys above and
   `code_state: {state, reason, checked}`, with `set_by_hand` true when a person or an agent named the git details. The
   server warns when it lands, so open every upload before it: a named diff with no open upload reads as not saved.
   Until it lands the state is read off the record, and never as `tracked`: with a `base_commit`, `changes_uploading`
   until the run has ended and then `not_checked`; else `git_unreadable` with a `vcs`, else `not_tracked`.

Git details set by hand (D66, D67: `probe code save RUN --repo URL --commit SHA`, `--git FOLDER`, `PROBE_GIT_*`) are the
same record and row under a new `snapshot_id`, with `set_by_hand` true in the state. The client compares the files with
the commit first; the server never contacts a remote a client names. All the same: `tracked`. Some differ: `differs`, the
count and names as the reason, each also in `changed_files` with a `not_saved`. Not possible to compare: `not_checked`,
a warning, the reason why (`CHECK_PENDING` while the client is still asking: told only if the run ends like that); or
`set_by_hand`, no warning, when somebody named the commit for this very run and its repository cannot be read from
there. The record keeps `files` (names, sizes, git hashes), so a later command can compare again. The server writes
`set_by` into the state of a row it stores: whoever sent it last, never what a client says. A `remote` that holds a
password where git reads none (`has_misplaced_login`) is dropped, by both.

   `not_tracked` with a reason can still name a commit: most of the folder's code (ten files or more, and more than git
   and its submodules track there) was never added to git, so the commit and the edits of tracked files are recorded and
   its new files are only named. `tracked` can carry a reason too (a remote Probe does not fetch from, `http://`: a
   restore needs a clone by hand; a clone nobody added, whose remote is never asked). A remote that is a folder is
   `not_pushed`: nobody else has it.

A path (`submodules[].path`, `meta.submodule_path`, `meta.path`) starts at the repository's root; send it through
`clean_repo_path`. The server does the same (a leading `./` and a trailing `/` go), and what is still not inside the
repository depends on where it is. In a record, never refused for it: that submodule's `path` is dropped (kept as
`dropped_path`), the rest of the record is stored, and the run warns `changes_not_saved` with the path in the reason. On
a diff: that one upload is refused (422). Whoever restores checks `is_safe_repo_path` again before writing anything.

The diffs of one run stay under `MAX_CODE_DIFF_BYTES` together. One over it is refused (413), so do not send it: leave its `diff_sha256` out, of `code` or of that
one submodule, send the others, and record the state `changes_not_saved` with the size as the reason (`62 MB, over 50 MB`;
`libs/layers: 62 MB, over 50 MB`). A state that already warns (`not_pushed`) stays, with that text added to its reason.

A diff rebuilt against another base (D81) goes the same way under the same name: the record first, with its new
`base_commit` and `diff_sha256`. Readers use only a diff whose hash the record names, so the old one is never applied
to the new commit.

What a client reads: `code_state` on the run (`{state, reason, checked, set_by_hand, set_by, is_warning, text, fix, data_notice}`),
never the row's own `meta`: only the server knows whether the diffs arrived. `probe run check` must read it: a warning
means git cannot rebuild the code (say its `text` and `fix`), `changes_uploading` that it is not known yet.
`GET /v1/runs/{run}/reproduce` lists the diffs in the order to apply, each with the folder to apply it in
(`apply_in`)."""

from __future__ import annotations

import re
import shlex
from collections.abc import Mapping
from typing import Any

from .units import format_file_size

#: The keys of the snapshot row's `meta`; `SNAPSHOT_ID_KEY` is also in the record's `code` section and on each
#: `code_diff` row, so the three always describe one snapshot (D79).
CODE_STATE_KEY = "code_state"
SNAPSHOT_ID_KEY = "snapshot_id"
#: Which folder the run started in (`folder` is only its place in the repository): the runs one alert speaks for share it.
FOLDER_ID_KEY = "folder_id"
#: In the state, true when a person or an agent named the git details; absent otherwise.
SET_BY_HAND_KEY = "set_by_hand"
#: In the stored state, who sent those details: the server writes it.
SET_BY_KEY = "set_by"
#: The sha256 of the stored diff file, on the snapshot row and in the record's `code`; None when nothing changed.
DIFF_SHA256_KEY = "diff_sha256"
#: On a `code_diff` row that is one held-back file's own patch (`probe run allow-file`): that file's path.
DIFF_PATH_KEY = "path"
#: Beside it when that path itself held a key: the path the run lists the file under, the key in it hidden.
LISTED_AS_KEY = "listed_as"
#: In the record's `code`: the submodules. On a `code_diff` row that is one submodule's diff: that submodule's path.
SUBMODULES_KEY = "submodules"
SUBMODULE_PATH_KEY = "submodule_path"
#: On a submodule in a stored record: the path the server dropped, as it leaves the repository.
DROPPED_PATH_KEY = "dropped_path"

#: In place of a stored `remote` that held a password, in the record's `code`, one of its submodules, or the row's meta.
DROPPED_REMOTE_KEY = "dropped_remote"
#: Why such a run warns: nothing says any more where its commit is.
REMOTE_NOT_SAVED = "its remote's address may hold a password, so it was not saved: take it out, or write it as ssh://"

#: In the `code` of a job Probe did not answer when it asked what code the run has: any other code of the run wins over it.
UNANSWERED_KEY = "is_unanswered"
#: On a `code_snapshot` row whose changes git had no time for at the start, once a second read found out what it could.
READ_AGAIN_KEY = "is_read_again"

#: The artifact kind of a stored diff: a gzipped `git diff --binary` against the snapshot's base commit.
CODE_DIFF_KIND = "code_diff"
#: The largest stored diff (D62). The server refuses a larger one; the client then records `CHANGES_NOT_SAVED`.
MAX_CODE_DIFF_BYTES = 50 * 1024 * 1024

TRACKED = "tracked"
NOT_TRACKED = "not_tracked"
NOT_PUSHED = "not_pushed"
GIT_UNREADABLE = "git_unreadable"
DIFFERS = "differs"
#: Somebody named the commit for this very run, and the machine asked could not read its repository (D67).
SET_BY_HAND = "set_by_hand"
#: A commit nobody compared with what ran: the answer is still to come, or what stopped the comparison can be fixed.
NOT_CHECKED = "not_checked"
#: The commit is there and what was changed on top of it is not: a diff over the cap (the client says so, with the
#: size as the reason), or one the record names and nobody stored (the server says so).
CHANGES_NOT_SAVED = "changes_not_saved"
#: Only the server says it, of a run whose Probe is from before commit + diff snapshots: it sent copies of the code
#: files, which are no longer stored (`app/files/artifacts/capture/old_copies`).
OLD_CLIENT = "old_client"
#: Only the server says it, while a diff's upload is open; a client never stores it.
CHANGES_UPLOADING = "changes_uploading"

#: Where the diffs a record names are, when one is not stored (`apply_diff_state`).
DIFF_MISSING = "missing"
DIFF_UPLOADING = "uploading"

STATE_WORDS = {
    TRACKED: "code tracked with git",
    NOT_TRACKED: "code not tracked: this folder is not in git",
    NOT_PUSHED: "code not tracked: its commit is not pushed",
    GIT_UNREADABLE: "code not tracked: git could not be read",
    DIFFERS: "code differs from its commit",
    SET_BY_HAND: "commit set by hand, not checked",
    NOT_CHECKED: "code not tracked: its commit is not checked",
    CHANGES_NOT_SAVED: "code not tracked: its changes were not saved",
    OLD_CLIENT: "code not tracked: update Probe",
    CHANGES_UPLOADING: "changes still uploading",
}

#: A client's `NOT_CHECKED` reason while its own question to the repository is still open.
CHECK_PENDING = "not checked yet"

#: A way out that commits nothing, as `make_agent_fix` finds it in a fix.
_IF_ELSEWHERE = ". If git has it elsewhere, run "
#: The states that warn until fixed, each with what fixes it. `{here}` records the code again from its folder, `{named}`
#: names a commit that is somewhere else.
_FIXES = {
    NOT_TRACKED: "commit and push the code, then run {here} in its folder" + _IF_ELSEWHERE + "{named}",
    NOT_PUSHED: "push the commit, then run {here} in that folder",
    GIT_UNREADABLE: "make git work there, then run {here} in that folder. If git has the code elsewhere, run {named}",
    DIFFERS: "commit and push the code that ran, then run {named} with that commit",
    NOT_CHECKED: "run {here} in its folder",
    CHANGES_NOT_SAVED: "commit and push the changes, then run {here} in that folder",
    OLD_CLIENT: "run `probe update`, then run {here} in its folder",
}
#: Why a file was held back, as a changed file's `not_saved`: a possible key, or one nobody could rule out.
POSSIBLE_KEY = "possible key"
NOT_CHECKABLE = "could not be checked for keys"
NOT_CHECKED_IN_TIME = "not checked for keys in time"
_HELD_WORDS = frozenset({POSSIBLE_KEY, NOT_CHECKABLE, NOT_CHECKED_IN_TIME})
#: `CHANGES_NOT_SAVED` for a held file: never "commit and push", which would publish the key. Each command runs as shown.
_FIX_HELD = (
    'if {file} holds no real key, run `probe run allow-file {run} {path} --why "..."` in its folder; if it does, run '
    "`probe run allow-file {run} {path} --skip`"
)
#: The same where other changes are missing too.
_THEN_HELD = ". Then, "
_FIX_HELD_AND_OTHERS = "commit and push the other changes, then run {here} in that folder" + _THEN_HELD + _FIX_HELD
#: `NOT_TRACKED` with a reason. No `git add .`: it would add a `.env` git was never told to ignore.
_ADD_FILES = (
    '`git add` the code files, `git commit -m "add code"` and `git push`, then run {here} in that folder'
    + _IF_ELSEWHERE + "{named}"
)
#: In a `CHANGES_NOT_SAVED` reason: a file git never had, so often data nobody wants in it.
NEW_FILE_OVER_1_MIB = "new file over 1 MiB"
#: Why such a file, and any other of that size, is not saved, as a changed file's `not_saved`.
OVER_1_MIB = "over 1 MiB"
#: What clients wrote until 2026-12; stored runs and installed clients still say it (`update_stored_reason`).
_OLD_OVER_1_MB = "over 1 MB"
#: The largest file a diff holds (D62); of a text file git tracks, the largest patch.
MAX_FILE_BYTES = 1024 * 1024
#: Why a changed Git LFS file is not saved, as a changed file's `not_saved`.
LFS_FILE = "Git LFS file"
#: Of a large file whose time stamp differs, whose size does not, and that nobody had the time to read. A
#: `CHANGES_NOT_SAVED` reason that starts with it names only such files: nothing says that they changed.
NOT_COMPARED = "not compared with the commit"
_FIX_NOT_COMPARED = (
    "run `git status` in that folder, which compares them, commit and push what it lists, then run {here} there"
)
#: Starts the reason, and a changed file's `not_saved`, of a repository whose changes git had no time to list: its commit is
#: recorded, and nobody knows what differed from it (`reading the changes took over 10 s`).
CHANGES_NOT_READ = "reading the changes took over"
#: The reason of `GIT_UNREADABLE`, and a changed file's `not_saved`, of a repository git had no time to open.
GIT_TIMEOUT = "timeout"
#: A changed file's `not_saved`: it was read later than the run's start, and its time says that it may have changed since.
CHANGED_AFTER_START = "changed after the start"
#: The folder holds other code by now: recording it as it is would say that this ran.
_PUT_BACK = "put back the code that ran, "
_FIX_CHANGED_AFTER_START = _PUT_BACK + "commit and push it, then run {here} in that folder"
_OR_IGNORE = ", or list the data in `.probeignore`"
_FIX_NEW_LARGE_FILE = f"commit and push the changes{_OR_IGNORE}, then run {{here}} in that folder"
#: The same for a commit named by hand: there may be no folder to run anything in.
_FIXES_BY_HAND = {
    NOT_PUSHED: "push the commit, then run {named} again",
    NOT_CHECKED: "where git can read that repository, run {named}",
}
#: The same where the run has a commit, so what git could not read is a submodule: no commit named here says what it was.
_FIX_UNREADABLE_SUBMODULE = "make git work there, then run {here} in that folder"
WARNING_STATES = frozenset(_FIXES)
#: `make_agent_fix`: a fix that commits or pushes. "If you may not", never "If not": a fix can end with an "If" of its own.
_ASKS_AGENT = "if you may commit and push here, "
_IF_AGENT_MAY = _ASKS_AGENT + "{fix}. If you may not, tell the researcher"
_PUSHES = re.compile(r"\bpush\b")
#: A name in a `probe` command is no instruction: a run or a file may be called `push`.
_PROBE_COMMAND = re.compile(r"`probe [^`]*`")
#: The longest named command a fix spells out; a longer one says URL and SHA.
_MAX_NAMED_CHARS = 200
_PLAIN_REMOTE = re.compile(r"[A-Za-z0-9][A-Za-z0-9._~%+@:/-]*")
_FULL_COMMIT = re.compile(r"[0-9a-f]{40}|[0-9a-f]{64}")
#: What no path in a repository is: absolute, with a backslash or a drive (`C:/`), or with an empty, `.`, `..` or `.git`
#: part. Matched without case, by Python and by Postgres (`!~*`) alike; no brace in it, as some SQL is a format string.
UNSAFE_PATH_PATTERN = r"^[a-z]:/|\\|(^|/)(\.|\.\.|\.git)?(/|\Z)"
_UNSAFE_PATH = re.compile(UNSAFE_PATH_PATTERN, re.IGNORECASE)

#: `helper::address` names a git helper, which may repeat; the address after it is one like any other.
HELPER_PREFIX = re.compile(r"\A(?:[A-Za-z0-9][\w+.-]*::)+")
#: A URL's scheme and the login git reads in it (`clean_remote` drops that one).
_URL_START = re.compile(r"[A-Za-z][\w+.-]*://(?:[^/\s]*@)?")
#: A password where git reads none. In ssh's short form (`user:TOKEN@host:team/repo`), with an email as the user
#: (`me@corp.com:TOKEN@github.com:team/repo`), or with the scheme forgotten (`x:TOKEN@host/team/repo`): text after the first
#: `:` and before a second `host:`, or before `host/` when no path can stand there. An `@` in a path is none: after a user
#: (`git@host:team/repo@v2`), an ssh config's alias (`work:team/repo@v2/sub`), `~` (`gl:~me@corp.com/repo`) or a drive (`C:/`).
_WEB_HOST = r"@[^/@:]+\.[A-Za-z]{2,}/[^/]+/"
_SHORT_FORM_LOGIN = re.compile(
    rf"(?![A-Za-z]:[/\\])(?:[^@/:]+@)?[^@/:]*:(?:.*@[^/@:]+:|(?!~)[^/]*{_WEB_HOST})"
    rf"|(?![A-Za-z]:[/\\])[^@/:]*:(?!~)(?:[^/]*@[^/@:]+/|.*{_WEB_HOST})",
    re.S,
)
#: The same in a URL, where a `/` in the password hides it from git: `https://user:TO/KEN@host/repo`. Not a port.
_URL_LOGIN = re.compile(r"(?!\[)[^@/:]*:(?!\d*(?:[/?#]|\Z)).*?@[^/@:]+[:/]", re.S)

CODE_SUFFIXES = (
    ".py", ".pyi", ".pyx", ".pxd", ".ipynb", ".sh", ".bash", ".zsh", ".slurm", ".sbatch", ".js", ".jsx", ".mjs", ".cjs",
    ".ts", ".tsx", ".c", ".cc", ".cpp", ".cxx", ".h", ".hh", ".hpp", ".cu", ".cuh", ".metal", ".rs", ".go", ".java", ".kt",
    ".scala", ".swift", ".rb", ".pl", ".lua", ".jl", ".r", ".cs", ".f90", ".proto", ".sql",
)  # fmt: skip
#: No `.json`: a small one is config, one over 1 MiB is data.
CONFIG_SUFFIXES = (".yaml", ".yml", ".toml", ".jsonc", ".json5", ".jsonnet", ".libsonnet", ".ini", ".cfg", ".conf", ".gin")
#: What a rebuild installs from (captured as files from the root); `requirements*.txt` and `constraints*.txt` are too.
LOCKFILE_NAMES = ("uv.lock", "poetry.lock", "pyproject.toml", "environment.yml", "package-lock.json", "Cargo.lock")
_COMPRESSED_SUFFIXES = (".gz", ".bz2", ".xz", ".zst", ".zip", ".7z")
#: The only files a run may leave out for their size without a warning. Any other name warns, one without a suffix too.
#: No `.ts` (TypeScript).
DATA_SUFFIXES = frozenset((
    ".parquet", ".csv", ".tsv", ".jsonl", ".ndjson", ".arrow", ".feather", ".npy", ".npz", ".h5", ".hdf5", ".pkl", ".pickle",
    ".mat", ".db", ".sqlite", ".sqlite3", ".lmdb", ".tfrecord", ".tfrecords", ".mds", ".rrd", ".json", ".txt", ".pdf",
    ".pt", ".pth", ".ckpt", ".safetensors", ".bin", ".gguf", ".onnx", ".msgpack",
    ".png", ".jpg", ".jpeg", ".gif", ".bmp", ".webp", ".tif", ".tiff", ".svg", ".heic", ".avif", ".exr",
    ".wav", ".mp3", ".flac", ".ogg", ".opus", ".m4a", ".aac", ".aiff",
    ".mp4", ".mov", ".avi", ".mkv", ".webm", ".m4v", ".mpg", ".mpeg",
    ".tar", ".tgz", *_COMPRESSED_SUFFIXES,
))  # fmt: skip
#: The `not_saved` of a file left out for its size. A Git LFS file can be small.
_SIZE_REASONS = (OVER_1_MIB, _OLD_OVER_1_MB, NOT_COMPARED, LFS_FILE)
#: The jsonpath that finds them in a record's `code`; Postgres hands over few files for Python to judge. No brace in it.
SIZE_REASONS_PATH = "$.changed_files[*] ? (" + " || ".join(f'@.not_saved == "{why}"' for why in _SIZE_REASONS) + ")"

#: The longest client-written reason a reader shows.
REASON_MAX_CHARS = 200
#: Files left out of the diff a reason names; the record names all.
_SHOWN_FILES = 3
#: The path in `changed_files` of what is said of no single file: "3 more new files outside the launch folder".
NO_SINGLE_FILE = "."
#: The longest path a fix spells out in a command.
_TYPED_PATH_CHARS = 50
#: How many dropped submodule paths a reason names, and how much of each.
_SHOWN_PATHS = 2
_SHOWN_PATH_CHARS = 80


def build_code_diff_name(snapshot_id: str, path: str | None = None, *, submodule_path: str | None = None) -> str:
    """A `code_diff` row's name: the snapshot's diff, one held-back file's patch (`path`, from the repository's root),
    or one submodule's diff. It holds the snapshot id because a run's artifacts are unique by (name, content): the same
    diff in a later snapshot must be a row of its own, carrying the later id."""
    if path is not None and submodule_path is not None:
        raise ValueError("a held-back file's path starts at the repository's root, never at a submodule")
    if submodule_path is not None:
        return f"code-diff/{snapshot_id}/submodules/{submodule_path}.diff.gz"
    return f"code-diff/{snapshot_id}/{'files/' + path if path is not None else 'code'}.diff.gz"


def get_listed_path(meta: Any) -> str | None:
    """Of a held file's own diff (its row's `meta`): the path the run's record lists that file under."""
    if not isinstance(meta, dict):
        return None
    path = meta.get(LISTED_AS_KEY) or meta.get(DIFF_PATH_KEY)
    return path if isinstance(path, str) else None


def is_safe_repo_path(path: Any) -> bool:
    """Whether `path` stays inside a repository when a diff is applied at it, and out of its `.git`."""
    return isinstance(path, str) and _UNSAFE_PATH.search(path) is None


def clean_repo_path(path: Any) -> str | None:
    """`path` without a leading `./` or a trailing `/`; None when it still is not one inside the repository."""
    if not isinstance(path, str):
        return None
    while path.startswith("./"):
        path = path[2:]
    path = path.rstrip("/")
    return path if is_safe_repo_path(path) else None


def has_misplaced_login(remote: Any) -> bool:
    """Whether a remote carries a password where git reads none: it is never stored or shown."""
    if not isinstance(remote, str):
        return False
    address = HELPER_PREFIX.sub("", remote.strip(), count=1)
    start = _URL_START.match(address)
    pattern, rest = (_SHORT_FORM_LOGIN, address) if start is None else (_URL_LOGIN, address[start.end() :])
    return pattern.match(rest) is not None


def drop_misplaced_logins(code: Mapping[str, Any]) -> dict[str, Any]:
    """A record's `code`, or a snapshot row's meta, with `DROPPED_REMOTE_KEY` for each remote that holds a password, its
    submodules' too."""
    cleaned = dict(code)
    if has_misplaced_login(cleaned.get("remote")):
        del cleaned["remote"]
        cleaned[DROPPED_REMOTE_KEY] = True
    if isinstance(modules := cleaned.get(SUBMODULES_KEY), list):
        cleaned[SUBMODULES_KEY] = [drop_misplaced_logins(module) if isinstance(module, dict) else module for module in modules]
    return cleaned


def _has_dropped_remote(code: Mapping[str, Any]) -> bool:
    modules = code.get(SUBMODULES_KEY)
    found = [code, *(modules if isinstance(modules, list) else [])]
    return any(isinstance(part, dict) and part.get(DROPPED_REMOTE_KEY) is True for part in found)


def update_stored_reason(reason: str) -> str:
    """A stored reason, or a changed file's `not_saved`, in today's words: clients wrote `over 1 MB` until 2026-12."""
    return reason.replace(_OLD_OVER_1_MB, OVER_1_MIB)


def read_code_state(meta: Any) -> dict[str, Any] | None:
    """`{state, reason, checked}` of a snapshot row's meta, and `set_by_hand` when it says so; None when it has none or a
    state no client stores (an older or newer client). `checked` is False when the remote did not answer, None when nothing says."""
    found = meta.get(CODE_STATE_KEY) if isinstance(meta, dict) else None
    if not isinstance(found, dict) or not isinstance(found.get("state"), str):
        return None
    if found["state"] not in STATE_WORDS or found["state"] == CHANGES_UPLOADING:
        return None
    reason, checked = found.get("reason"), found.get("checked")
    reason = _clean_text(update_stored_reason(reason), REASON_MAX_CHARS) if isinstance(reason, str) else None
    state = {
        "state": found["state"], "reason": reason or None, "checked": checked if isinstance(checked, bool) else None,
        **({SET_BY_HAND_KEY: True} if found.get(SET_BY_HAND_KEY) is True else {}),
    }  # fmt: skip
    return apply_dropped_remote(state, _has_dropped_remote(meta))


def apply_diff_state(found: dict[str, Any] | None, diff_state: str | None) -> dict[str, Any] | None:
    """The stored state, corrected by whether the diffs the record names arrived (`DIFF_MISSING`, `DIFF_UPLOADING`,
    None: they did, or it names none). A state that already warns stays, since its fix records the changes again too,
    and says in its reason that they are missing."""
    if found is None or diff_state is None or found["state"] == CHANGES_NOT_SAVED:
        return found
    if not is_code_warning(found["state"]):
        return {**found, "state": CHANGES_NOT_SAVED if diff_state == DIFF_MISSING else CHANGES_UPLOADING, "reason": None}
    if diff_state != DIFF_MISSING:
        return found
    return _add_reason(found, "its changes were not saved")


def apply_dropped_paths(found: dict[str, Any] | None, dropped: Any) -> dict[str, Any] | None:
    """The state of a run whose record named submodules outside the repository: a warning that names their paths."""
    paths = [path for path in dropped if isinstance(path, str)] if isinstance(dropped, list) else []
    if found is None or not paths:
        return found
    shown = ", ".join(f"'{_clean_text(path, _SHOWN_PATH_CHARS)}'" for path in paths[:_SHOWN_PATHS])
    more = f" and {len(paths) - _SHOWN_PATHS} more" if len(paths) > _SHOWN_PATHS else ""
    if not is_code_warning(found["state"]):
        found = {**found, "state": CHANGES_NOT_SAVED, "reason": None}
    return _add_reason(found, f"submodule path not inside the repository: {shown}{more}")


def apply_dropped_remote(found: dict[str, Any] | None, is_dropped: bool) -> dict[str, Any] | None:
    """The state of a run one of whose remotes was not stored (`DROPPED_REMOTE_KEY`): always a warning."""
    if found is None or not is_dropped or REMOTE_NOT_SAVED in (found["reason"] or ""):
        return found
    if not is_code_warning(found["state"]):
        found = {**found, "state": NOT_CHECKED, "reason": None, "checked": False}
    return _add_reason(found, REMOTE_NOT_SAVED)


def _add_reason(found: dict[str, Any], reason: str) -> dict[str, Any]:
    return {**found, "reason": "; ".join(filter(None, [found["reason"], reason]))}


def _clean_text(text: str, max_chars: int) -> str:
    """One line of printing characters (no colour code, no right-to-left mark), with no backtick to end the code it
    may stand beside."""
    shown = "".join(char for char in text.replace("`", "'") if char.isprintable() or char.isspace())
    return " ".join(shown.split())[:max_chars]


def _read_list(code: Mapping[str, Any], key: str) -> list[Any]:
    """A list a client wrote, or none when it wrote something else there."""
    value = code.get(key)
    return value if isinstance(value, list) else []


def has_only_files_left_out(code: Any) -> bool:
    """Whether what a `changes_not_saved` snapshot lacks is single files its `changed_files` names, every diff being
    there: a warning. Else a whole diff was never sent (too large, or no time to read the changes), or a whole repository was
    not saved. `code` is the record's section or the row's meta."""
    if not isinstance(code, dict):
        return False
    modules = {str(entry.get("path")): entry for entry in _read_list(code, SUBMODULES_KEY) if isinstance(entry, dict)}
    has_file_left_out = False
    for file in _read_list(code, "changed_files"):
        if not isinstance(file, dict):
            continue
        if file.get("not_saved"):
            if file.get("is_repository") or str(file["not_saved"]).startswith(CHANGES_NOT_READ):
                return False
            has_file_left_out |= not file.get("is_optional")
        elif file.get("status") != "deleted":
            inside = [path for path in modules if str(file.get("path")).startswith(f"{path}/")]
            if not (modules[max(inside, key=len)] if inside else code).get(DIFF_SHA256_KEY):
                return False
    return has_file_left_out


def has_unread_changes(code: Any) -> bool:
    """Whether git ran out of time for a repository of this `code` (a record's, or a row's meta): for its changes, or for a
    submodule's commit too."""
    files = _read_list(code, "changed_files") if isinstance(code, Mapping) else []
    reasons = [str(file.get("not_saved")) for file in files if isinstance(file, dict)]
    return any(reason == GIT_TIMEOUT or reason.startswith(CHANGES_NOT_READ) for reason in reasons)


def list_files_left_out(code: Any) -> list[dict[str, Any]]:
    """The files of a record's `code` (or the row's meta) that keep the run from being rebuilt, as `changed_files` has
    them. Data is none (`is_data_reference`)."""
    return [file for file in _list_not_saved(code) if not file.get("is_optional") and not is_data_reference(file)]


def list_data_references(code: Any) -> list[dict[str, Any]]:
    """The large data files a record's `code` (or the row's meta) has by path and size only."""
    return [file for file in _list_not_saved(code) if is_data_reference(file)]


def _list_not_saved(code: Any) -> list[dict[str, Any]]:
    files = _read_list(code, "changed_files") if isinstance(code, Mapping) else []
    return [file for file in files if isinstance(file, dict) and file.get("not_saved")]


def is_data_file(path: str) -> bool:
    """Whether its name says it is data, by the last suffix. Code, config or a lockfile that is packed (`train.py.gz`) is
    not."""
    name = path.rsplit("/", 1)[-1].lower()
    stem, dot, suffix = name.rpartition(".")
    if not stem or f"{dot}{suffix}" not in DATA_SUFFIXES or _is_dependency_file(name):
        return False
    return not (name.endswith(_COMPRESSED_SUFFIXES) and (stem.endswith((*CODE_SUFFIXES, *CONFIG_SUFFIXES)) or _is_dependency_file(stem)))


def _is_dependency_file(name: str) -> bool:
    is_pip_file = name.startswith(("requirements", "constraints")) and name.endswith(".txt")
    return is_pip_file or name in map(str.lower, LOCKFILE_NAMES)


def is_data_reference(file: Mapping[str, Any]) -> bool:
    """Whether a `changed_files` entry is known data (`is_data_file`) left out for its size. The run's code is whole without it, so it never
    warns, also when an older client counted it as missing: its path and size on the record are a reference."""
    path, why, size = file.get("path"), file.get("not_saved"), file.get("size_bytes")
    if not isinstance(path, str) or why not in _SIZE_REASONS or file.get("is_repository"):
        return False
    # No size test for the others: one that shrank is large in its commit.
    is_large = why != LFS_FILE or (isinstance(size, int) and size > MAX_FILE_BYTES)
    return is_large and is_data_file(path)


def describe_data_references(files: list[dict[str, Any]]) -> str | None:
    """`2 large data files are saved as references only: train.parquet (240 MiB), val.parquet (38 MiB)`, the largest first.
    None: there is none."""
    if not files:
        return None
    shown = sorted(files, key=lambda file: (-_get_size(file), str(file.get("path"))))[:_SHOWN_FILES]
    named = ", ".join(_describe_data(file) for file in shown)
    more = f" and {len(files) - len(shown):,} more" if len(files) > len(shown) else ""
    if len(files) == 1:
        return f"1 large data file is saved as a reference only: {named}"
    return f"{len(files):,} large data files are saved as references only: {named}{more}"


def _describe_data(file: Mapping[str, Any]) -> str:
    path, size = _clean_text(str(file.get("path")), _SHOWN_PATH_CHARS), _get_size(file)
    return f"{path} ({format_file_size(size)})" if size else path


def _get_size(file: Mapping[str, Any]) -> int:
    size = file.get("size_bytes")
    return size if isinstance(size, int) else 0


def is_held_file(file: Mapping[str, Any]) -> bool:
    """Whether a `changed_files` entry was held back as a possible key: `probe run allow-file` settles it."""
    why = file.get("not_saved")
    return isinstance(why, str) and why in _HELD_WORDS


def describe_files_left_out(files: list[dict[str, Any]]) -> str:
    """The reason of `CHANGES_NOT_SAVED`: the first files left out, each with why, and how many more. When nobody knows that
    any of them changed, it says so first (`describe_code_fix` reads it there)."""
    shown = files[:_SHOWN_FILES]
    if files and all(file.get("not_saved") == NOT_COMPARED for file in files):
        named = f"{NOT_COMPARED}: " + ", ".join(str(file.get("path")) for file in shown)
    else:
        named = ", ".join(_describe_left_out(file) for file in shown)
    more = len(files) - _SHOWN_FILES
    return f"{named} and {more:,} more" if more > 0 else named


def _describe_left_out(file: Mapping[str, Any]) -> str:
    """`train.py: over 1 MiB`; the reason alone for what is said of no single file."""
    reason = _describe_reason(file)
    return str(reason) if file.get("path") == NO_SINGLE_FILE else f"{file.get('path')}: {reason}"


def _describe_reason(file: Mapping[str, Any]) -> Any:
    why = file["not_saved"]
    if why not in (OVER_1_MIB, _OLD_OVER_1_MB):
        return why
    return NEW_FILE_OVER_1_MIB if file.get("status") == "added" else OVER_1_MIB


def is_code_warning(state: str) -> bool:
    return state in WARNING_STATES


def describe_code_state(
    state: str, reason: str | None = None, is_checked: bool | None = None, is_set_by_hand: bool = False
) -> str:
    """The state in words: `code not tracked: git could not be read (timeout)`. A folder in git whose code is not says so
    instead: `code not tracked: 301 code files were never added to git`."""
    if reason and (state == NOT_TRACKED or (state == CHANGES_NOT_SAVED and reason.startswith(NOT_COMPARED))):
        return f"code not tracked: {reason}"
    notes = [reason] if reason else []
    if state == TRACKED and is_checked is False:
        notes.append("not checked with the remote")
    if state == TRACKED and is_set_by_hand:
        notes.append("git details set by hand")
    return STATE_WORDS[state] + (f" ({'; '.join(notes)})" if notes else "")


def describe_code_fix(
    state: str, run_ref: str, reason: str | None = None, is_set_by_hand: bool = False, code: Mapping[str, Any] | None = None
) -> str | None:
    """What clears a warning: `push the commit, then run `probe code save RUN` in that folder`. None: no warning.
    ``reason`` is the state's: a folder that is in git needs its files added, not a repository, and a large new file may
    be no code. ``code``: what the run recorded; its `remote`, `base_commit` and `folder` are filled in when they were set by hand
    and are to be given again."""
    fix = _FIXES_BY_HAND.get(state) if is_set_by_hand else None
    words = _build_named_words(code) if fix else None
    if state == GIT_UNREADABLE and (code or {}).get("base_commit"):
        fix = _FIX_UNREADABLE_SUBMODULE
    if state == NOT_TRACKED and reason:
        fix = _ADD_FILES
    if state == CHANGES_NOT_SAVED:
        fix = _build_held_fix(run_ref, reason, code) or _choose_file_fix(reason or "", code)
    elif state in (NOT_PUSHED, NOT_CHECKED, GIT_UNREADABLE) and not is_set_by_hand and _has_late_file(code):
        fix = _FIX_CHANGED_AFTER_START
    fix = fix or _FIXES.get(state)
    command = f"probe code save {run_ref}"
    # Not `format`: a run or file name may hold a brace.
    return fix.replace("{here}", f"`{command}`").replace("{named}", f"`{command} {words or '--repo URL --commit SHA'}`") if fix else None


def make_agent_fix(fix: str) -> str:
    """`describe_code_fix`'s answer as an agent is told it: one that commits or pushes only where the agent may. What
    commits nothing is outside that condition: a held file's commands and `.probeignore` before it, the commit git has
    elsewhere after it. One told so already stays as it is."""
    instructions = _PROBE_COMMAND.sub("", fix)
    if _ASKS_AGENT in instructions or not _PUSHES.search(instructions):
        return fix
    changes, _, held = fix.partition(_THEN_HELD)
    changes, or_else, named = changes.partition(_IF_ELSEWHERE)
    if held and changes.startswith(_PUT_BACK):
        changes, held = changes.removeprefix(_PUT_BACK), f"{_PUT_BACK}then {held}"
    ignore = "list the data in `.probeignore`, or " if _OR_IGNORE in changes else ""
    may = _IF_AGENT_MAY.format(fix=changes.replace(f"{_OR_IGNORE}, then", "; then", 1))  # both ways out end with the save
    return (held + _THEN_HELD if held else "") + ignore + may + or_else + named


def make_agent_record(record: Any) -> Any:
    """A run, its check or its reproduction record as the server answers it, with its `code_state.fix` as an agent is told
    it (`make_agent_fix`). The server's own answer stays in the words the dashboard shows a person."""
    if not isinstance(record, dict):
        return record
    if isinstance(record.get("run"), dict):
        return {**record, "run": make_agent_record(record["run"])}
    state = record.get("code_state")
    if not isinstance(state, dict) or not isinstance(state.get("fix"), str):
        return record
    return {**record, "code_state": {**state, "fix": make_agent_fix(state["fix"])}}


def _has_late_file(code: Mapping[str, Any] | None) -> bool:
    return any(CHANGED_AFTER_START in str(file["not_saved"]) for file in list_files_left_out(code))


def _choose_file_fix(reason: str, code: Mapping[str, Any] | None) -> str:
    """`CHANGES_NOT_SAVED` with no file held as a possible key. The reason names the first files only, so those of ``code``
    say it too: a snapshot of a file that changed since the start would record what did not run."""
    if CHANGED_AFTER_START in reason or _has_late_file(code):
        return _FIX_CHANGED_AFTER_START
    if reason.startswith(NOT_COMPARED) or CHANGES_NOT_READ in reason or has_unread_changes(code):
        return _FIX_NOT_COMPARED
    return _FIX_NEW_LARGE_FILE if NEW_FILE_OVER_1_MIB in reason else _FIXES[CHANGES_NOT_SAVED]


def _build_held_fix(run_ref: str, reason: str | None, code: Mapping[str, Any] | None) -> str | None:
    """What settles the files held as possible keys, once however many; None when none is held. Other changes are
    missing too unless the reason names held files only."""
    files = list_files_left_out(code)
    held = [file for file in files if is_held_file(file)]
    if not held:
        return None
    said = _clean_text(reason or "", REASON_MAX_CHARS)
    is_all = len(held) == len(files) and said == _clean_text(describe_files_left_out(files), REASON_MAX_CHARS)
    path = _quote_path(held[0].get("path")) if len(held) == 1 else None
    fix = _FIX_HELD if is_all else _FIX_HELD_AND_OTHERS
    if NEW_FILE_OVER_1_MIB in said:
        fix = fix.replace("the other changes,", f"the other changes{_OR_IGNORE},")
    if _has_late_file(code):
        fix = _PUT_BACK + fix
    return fix.replace("{file}", "the file" if len(held) == 1 else "a file").replace("{run}", run_ref).replace("{path}", path or "PATH")


def _quote_path(path: Any) -> str | None:
    """A path for a shell, inside a text; None for one with a key hidden in it, one that reads as a flag, or one too long
    or odd to print."""
    if not isinstance(path, str) or not path.isprintable() or path.startswith("-") or set(path) & set("`<{"):
        return None
    quoted = shlex.quote(path)
    return quoted if len(quoted) <= _TYPED_PATH_CHARS else None


def _build_named_words(code: Mapping[str, Any] | None) -> str | None:
    """`--repo https://host/a --commit 1f... --path rl`, to be copied as it is; None when a part is missing or odd: the
    text is a client's."""
    remote, commit, folder = ((code or {}).get(key) for key in ("remote", "base_commit", "folder"))
    if not isinstance(remote, str) or not _PLAIN_REMOTE.fullmatch(remote) or has_misplaced_login(remote):
        return None
    if not isinstance(commit, str) or not _FULL_COMMIT.fullmatch(commit):
        return None
    if folder and (not is_safe_repo_path(folder) or "`" in folder or not folder.isprintable()):
        return None
    words = shlex.join(["--repo", remote, "--commit", commit, *(["--path", folder] if folder else [])])
    return words if len(words) <= _MAX_NAMED_CHARS else None
