"""Review one checkout and transfer its exact Git tip to a program."""

from __future__ import annotations

import io
import json
import os
import shutil
import stat
import sys
import zipfile
from contextlib import ExitStack
from dataclasses import dataclass
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

import urllib3
from dulwich import porcelain
from dulwich.bundle import read_bundle
from dulwich.client import HttpGitClient
from dulwich.errors import GitProtocolError, NotGitRepository
from dulwich.graph import can_fast_forward
from dulwich.ignore import IgnoreFilter, IgnoreFilterManager
from dulwich.index import build_index_from_tree, commit_tree
from dulwich.object_store import MemoryObjectStore, iter_tree_contents
from dulwich.objects import Blob, Commit, ObjectID, Tree
from dulwich.refs import Ref
from dulwich.repo import Repo
from dulwich.trailers import parse_trailers

from .. import __version__, programs
from .api_client import ApiClient, CliError

MAIN = Ref(b"refs/heads/main")
BASELINE = Ref(b"refs/cmpnd/zip-baseline")


def open_checkout(root: Path) -> Repo | None:
    root = root.resolve()
    try:
        repo = Repo.discover(root)
    except NotGitRepository:
        if any((parent / ".git").exists() for parent in (root, *root.parents)):
            raise CliError("Cannot open this Git checkout. Check its .git directory.") from None
        return None
    if repo.bare or Path(repo.path).resolve() != root:
        repo.close()
        raise CliError("Deploy from the checkout root. A subdirectory would share the parent repository's history.")
    return repo


@dataclass(frozen=True)
class Review:
    tip: ObjectID | None
    outgoing: list[str]
    selected: list[str]
    excluded: list[str]
    cli_retry: bool


def preview(repo: Repo, remote: ObjectID | None, *, frontend: bool) -> Review:
    tip = repo.refs.as_dict().get(Ref(b"HEAD"))
    if remote and (not tip or remote not in repo or not can_fast_forward(repo, remote, tip)):
        raise CliError(
            "Your branch is behind Git main or has diverged. Merge or rebase refs/cmpnd/main before deploying."
        )
    status = porcelain.status(repo, untracked_files="all", optional_locks=False)
    staged = {os.fsdecode(name) for names in status.staged.values() for name in names}
    paths = staged | {os.fsdecode(name) for name in (*status.unstaged, *status.untracked)}
    baseline = repo.refs.as_dict().get(BASELINE) if not remote else None
    if tip != remote and tip and tip != baseline:
        outgoing = []
        retry = True
        for entry in repo.get_walker(include=[tip], exclude=[remote] if remote else []):
            outgoing.append(entry.commit.id.decode())
            _, trailers = parse_trailers(entry.commit.message)
            retry &= any(item.key == "Cmpnd-CLI-Version" for item in trailers)
        return Review(tip, outgoing, [], sorted(paths), retry)
    if staged:
        raise CliError("Finish your staged commit before deploying. The index has not changed.")
    roots = ("frontend/",) if frontend else ("api/", "frontend/")
    selected = sorted(name for name in paths if name.startswith(roots))
    return Review(tip, [], selected, sorted(paths.difference(selected)), False)


def check_history(repo: Repo, tip: ObjectID) -> None:
    if repo.get_shallow() or len(tip) != 40:
        raise CliError("Deploy a complete SHA-1 checkout with all its history.")
    pending = [(tip, b"")]
    seen: set[ObjectID] = set()
    total = 0
    while pending:
        oid, path = pending.pop()
        if oid in seen:
            continue
        seen.add(oid)
        obj = repo[oid]
        size = obj.raw_length()
        total += size
        if isinstance(obj, Blob) and size > 8 << 20:
            raise CliError(
                f"{os.fsdecode(path)} ({oid.decode()}) has {size} bytes. The limit is 8 MiB. "
                "Amend or rebase unpushed commits."
            )
        if total > 50 << 20 or len(seen) > 100_000:
            raise CliError(
                "Git history exceeds 50 MiB or 100,000 objects. Reduce the unpushed history before deploying."
            )
        if isinstance(obj, Commit):
            pending.extend((parent, b"") for parent in obj.parents)
            pending.append((obj.tree, b""))
        elif isinstance(obj, Tree):
            for name, mode, child in obj.iteritems():
                if stat.S_IFMT(mode) != 0o160000:
                    pending.append((child, path + name + (b"/" if stat.S_ISDIR(mode) else b"")))


class ProgramPool(urllib3.PoolManager):
    """Keep the credential on the three Smart HTTP endpoints, even on redirects."""

    def __init__(self, root: str):
        super().__init__(retries=False)
        self.allowed = {
            (method, root + suffix)
            for service in ("git-upload-pack", "git-receive-pack")
            for method, suffix in (("GET", "/info/refs?service=" + service), ("POST", "/" + service))
        }

    def urlopen(self, method, url, redirect=False, **kwargs):
        if (method, url) not in self.allowed:
            raise CliError("Git requested a different repository. Check your platform address.")
        return super().urlopen(method, url, redirect=False, **kwargs)


def transport(url: str, token: str) -> HttpGitClient:
    url = url.removesuffix("/")
    address = urlsplit(url)
    if (
        address.username is not None
        or address.query
        or address.fragment
        or not (
            address.scheme == "https"
            or address.scheme == "http"
            and address.hostname in {"localhost", "127.0.0.1", "::1"}
        )
    ):
        raise CliError("Use an HTTPS address for the program repository.")
    return HttpGitClient(url + "/", username="git", password=token, pool_manager=ProgramPool(url), timeout=60)


def push(client: HttpGitClient, repo: Repo, expected: ObjectID | None, tip: ObjectID) -> None:
    check_history(repo, tip)

    def update(refs: dict[Ref, ObjectID]) -> dict[Ref, ObjectID]:
        if refs.get(MAIN) != expected:
            raise CliError("Git main moved during review. Fetch and review the changes again.")
        return {MAIN: tip}

    def pack(have, want, *, ofs_delta=False, progress=None):
        def report(text: str) -> None:
            if progress:
                progress(text.encode())

        return repo.generate_pack_data(
            set(have),
            set(want),
            ofs_delta=ofs_delta,
            progress=report if progress else None,
        )

    result = client.send_pack("", update, pack)
    if result.ref_status and result.ref_status.get(MAIN):
        raise CliError("The server refused the update to Git main. Fetch and review the changes again.")


IGNORE = b"__pycache__/\n*.py[cod]\n.venv/\n.env\n.env.*\n.pytest_cache/\n"


def check_path(name: str) -> None:
    if any(c in name for c in ("\\", ":", "\0")) or any(
        part.rstrip(" .").casefold() in {"", ".git", "git~1"} for part in name.split("/")
    ):
        raise CliError(f"Unsafe checkout path: {name!r}")


def checkout_zip(repo: Repo, raw: bytes, deployment: str) -> str | None:
    root = Path(repo.path)
    with zipfile.ZipFile(io.BytesIO(raw)) as archive:
        files = [f for f in archive.infolist() if not f.is_dir()]
        if len(files) > 100_000 or sum(f.file_size for f in files) > 50 << 20:
            raise CliError("The uploaded source exceeds the Git checkout limit.")
        for file in files:
            check_path(file.filename)
            if file.file_size > 8 << 20 or stat.S_IFMT(file.external_attr >> 16) not in (0, stat.S_IFREG):
                raise CliError(f"Cannot check out {file.filename!r}. Expected a regular file of at most 8 MiB.")
        manifest = json.loads(archive.read("manifest.json"))
        source = manifest["program"]
        simple = (
            manifest.get("authored")
            and manifest.get("entrypoint") == "program"
            and not manifest.get("routes")
            and not manifest.get("state")
            and len(files) == 2
            and source.endswith(".py")
            and source in archive.namelist()
        )
        paths = [".gitignore"]
        (root / ".gitignore").write_bytes(IGNORE)
        for file in files:
            if simple and file.filename == "manifest.json":
                continue
            name = "api/__init__.py" if simple else "legacy/" + file.filename
            path = root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            with path.open("xb") as output:
                output.write(archive.read(file))
            paths.append(name)
    work = repo.get_worktree()
    work.stage(paths)
    identity = b"Cmpnd checkout <checkout@cmpnd.invalid>"
    repo.refs[BASELINE] = work.commit(
        message=f"Import uploaded source from {deployment}\n".encode(), author=identity, committer=identity
    )
    if not simple:
        return (
            "Source preserved in legacy/. Move the program to api/__init__.py "
            "and separate any routes into frontend/ before deploying."
        )
    return None


def fetch_main(client: ApiClient, repo: Repo, url: str, tip: ObjectID) -> None:
    if tip not in repo:
        raw = client.get_bytes(url, params={"source": "bundle", "expected": tip.decode()})
        try:
            with read_bundle(io.BytesIO(raw)) as bundle:
                if bundle.references.get(MAIN) != tip:
                    raise CliError("Git main changed. Review the program again.")
                bundle.store_objects(repo.object_store)
        except (GitProtocolError, ValueError, KeyError, OSError) as exc:
            raise CliError("Could not read the Git archive. Fetch the program again.") from exc
    repo.refs[Ref(b"refs/cmpnd/main")] = tip


def checkout(client: ApiClient, name: str) -> dict[str, Any]:
    check_path(name)
    if "/" in name:
        raise CliError("Give a program name or ID, not a path.")
    root = Path.cwd() / name
    org = client.get("/api/v1/auth/me")["organization"]["id"]
    program = programs.program_id_for(client, name)
    url = f"/api/v1/publications/{program}"
    info = client.get(url, params={"source": "info"})
    if info.get("unavailable"):
        raise CliError("The latest deployment's source is unavailable.")
    if not info.get("tip") and not info.get("deployment_id"):
        raise CliError("This program has no accepted Git source or deployment to check out.")
    try:
        root.mkdir(mode=0o700)
    except FileExistsError as exc:
        raise CliError(f"{name} already exists. Run checkout from another directory.") from exc
    try:
        with Repo.init(root, default_branch=b"main") as repo:
            if info.get("tip"):
                tip = ObjectID(info["tip"].encode())
                fetch_main(client, repo, url, tip)
                check_history(repo, tip)
                commit = repo[tip]
                assert isinstance(commit, Commit)
                for path, mode, _ in iter_tree_contents(repo.object_store, commit.tree):
                    check_path(os.fsdecode(path))
                    if not stat.S_ISREG(mode):
                        raise CliError(f"Cannot check out a link or submodule at {os.fsdecode(path)!r}.")
                repo.refs[MAIN] = tip
                build_index_from_tree(str(root), repo.index_path(), repo.object_store, commit.tree)
            else:
                deployment = info["deployment_id"]
                raw = client.get_bytes(url, params={"source": "zip", "expected": deployment})
                warning = checkout_zip(repo, raw, deployment)
                if warning:
                    info["warning"] = warning
            binding = {"endpoint": client.endpoints.app, "org": org, "program": program}
            (Path(repo.controldir()) / "cmpnd.json").write_text(json.dumps(binding))
    except BaseException as exc:
        shutil.rmtree(root)
        if isinstance(exc, (GitProtocolError, zipfile.BadZipFile, KeyError, ValueError, OSError)):
            raise CliError("Could not check out this source. Check the archive and destination.") from exc
        raise
    return {"directory": str(root), "program": program, **info}


def initial_review(root: Path) -> Review:
    generated = not (root / ".gitignore").exists()
    ignores = IgnoreFilterManager(str(root), [IgnoreFilter(IGNORE.splitlines())] if generated else [], False)
    files = [".gitignore"] if generated else []
    for folder in ("api", "frontend"):
        for path in (root / folder).rglob("*"):
            name = path.relative_to(root).as_posix()
            if not ignores.is_ignored(name) and (path.is_symlink() or path.is_file()):
                files.append(name)
    return Review(None, [], sorted(files), [], False)


def proposed_trees(root: Path, repo: Repo | None, review: Review) -> dict[str, str]:
    entries = {}
    if repo and review.tip:
        check_history(repo, review.tip)
        commit = repo[review.tip]
        if not isinstance(commit, Commit):
            raise CliError("HEAD must name a commit.")
        for name, mode, oid in iter_tree_contents(repo.object_store, commit.tree):
            if name.startswith((b"api/", b"frontend/")):
                entries[name] = (oid, mode)
    for name in review.selected:
        if name == ".gitignore":
            continue
        path = root / name
        if path.is_symlink() or path.resolve() != path:
            raise CliError(f"Remove the symbolic link at {name} before deploying.")
        if not path.exists():
            entries.pop(os.fsencode(name), None)
            continue
        if not path.is_file() or path.stat().st_size > 8 << 20:
            raise CliError(f"{name} must be a regular file of at most 8 MiB.")
        mode = 0o100755 if path.stat().st_mode & stat.S_IXUSR else 0o100644
        entries[os.fsencode(name)] = (Blob.from_string(path.read_bytes()).id, mode)
    trees = {}
    for folder in ("api", "frontend"):
        prefix = folder.encode() + b"/"
        files = [(name[len(prefix) :], oid, mode) for name, (oid, mode) in entries.items() if name.startswith(prefix)]
        if any(not stat.S_ISREG(mode) for _, _, mode in files):
            raise CliError(f"Remove links and submodules from {folder}/ before deploying.")
        if (files or folder == "api") and prefix + b"__init__.py" not in entries:
            raise CliError(f"Add {folder}/__init__.py before deploying.")
        trees[folder] = commit_tree(MemoryObjectStore(), files).decode() if files else ""
    return trees


def deploy(
    client: ApiClient, root: Path, name: str | None, *, frontend: bool = False, dry_run: bool = False, yes: bool = False
) -> dict[str, Any]:
    root = root.resolve()
    with ExitStack() as stack:
        repo = open_checkout(root)
        if repo:
            stack.enter_context(repo)
        org = client.get("/api/v1/auth/me")["organization"]["id"]
        endpoint = client.endpoints.app
        binding = Path(repo.controldir()) / "cmpnd.json" if repo else None
        program = None
        if binding and binding.exists():
            saved = json.loads(binding.read_text())
            if saved["org"] != org or saved["endpoint"] != endpoint:
                raise CliError("This checkout belongs to a different organization or platform. Check your login.")
            program = saved["program"]
        if name:
            programs.validate_program_name(name)
            try:
                resolved = programs.program_id_for(client, name)
            except CliError as exc:
                if exc.status_code != 404 or program:
                    raise
                resolved = None
            if program and resolved != program:
                raise CliError("This checkout is bound to another program.")
            program = resolved
        elif not program:
            raise CliError("Give a program name after the directory on the first deploy.")
        state = client.get(f"/api/v1/publications/{program}") if program else {}
        remote = ObjectID(state["tip"].encode()) if state.get("tip") else None
        if not repo and remote:
            raise CliError("The program already has Git history. Start from its checkout.")
        if repo and remote:
            fetch_main(client, repo, f"/api/v1/publications/{program}", remote)
        review = preview(repo, remote, frontend=frontend) if repo else initial_review(root)
        trees = proposed_trees(root, repo, review)
        if frontend and trees["api"] != state.get("api_tree"):
            raise CliError("--frontend requires the published API tree. Deploy the API changes separately.")
        if state.get("frontend_tree") and not trees["frontend"]:
            raise CliError("Keep the published frontend in the checkout. Removal requires an explicit unpublish.")
        actions = [
            action
            for folder, action in (("api", "deploy_api"), ("frontend", "publish_frontend"))
            if trees[folder] != state.get(folder + "_tree", "")
        ]
        comparison = "unknown"
        if state.get("default_api_tree"):
            if trees["api"] != state["default_api_tree"]:
                comparison = "different_tree"
            elif state.get("deployment_id") != state.get("default_deployment_id"):
                comparison = "same_tree_other_deployment"
            else:
                comparison = "same_deployment"
        warnings = ["Anyone with deployment write access can read all Git history, including deleted files."]
        if review.excluded:
            warnings.append("These edits stay local: " + ", ".join(review.excluded))
        if repo and review.tip:
            ignores = IgnoreFilterManager.from_repo(repo)
            tracked = repo[review.tip]
            assert isinstance(tracked, Commit)
            ignored = [
                os.fsdecode(path)
                for path, _, _ in iter_tree_contents(repo.object_store, tracked.tree)
                if ignores.is_ignored(os.fsdecode(path))
            ]
            if ignored:
                warnings.append("Ignore rules do not hide these tracked files from Git history: " + ", ".join(ignored))
        report = {
            "endpoint": endpoint,
            "default_api_comparison": comparison,
            "frontend_url": f"{endpoint}/ui/frontends/{program}" if program and state.get("fragment_id") else None,
            "org": org,
            "program": program,
            "name": name,
            "remote_tip": state.get("tip"),
            "local_tip": review.tip.decode() if review.tip else None,
            "outgoing": review.outgoing,
            "files": review.selected,
            "excluded": review.excluded,
            "actions": actions,
            "trees": trees,
            "published": state,
            "cli_retry": review.cli_retry,
            "warnings": warnings,
        }
        if dry_run:
            return report
        if not actions and not review.outgoing and not review.selected and state.get("publication") == "published":
            return report
        print(json.dumps(report, indent=2), file=sys.stderr)
        if not yes:
            if not sys.stdin.isatty():
                raise CliError(
                    "Review the plan and pass --yes to share this history.", error_code="confirmation_required"
                )
            if input("Share this history and publish the reviewed changes? [y/N] ").strip().lower() not in {"y", "yes"}:
                raise CliError("Deployment cancelled.")
        current = preview(repo, remote, frontend=frontend) if repo else initial_review(root)
        if current != review or proposed_trees(root, repo, current) != trees:
            raise CliError("The checkout changed during review. Review it again.")
        if not program and name:
            created = programs.send_resolve(client, name)
            if not created or not created["created"]:
                raise CliError("The program changed during review. Review it again.")
            program = created["program_id"]
        grant = client.post(f"/api/v1/programs/{program}/git-token")
        if grant["org_id"] != org:
            raise CliError("Your organization changed during review.")
        url = client.endpoints.url("GET", f"/api/v1/git/{org}/{program}/")
        git = transport(url, grant["token"])
        if repo is None:
            repo = stack.enter_context(Repo.init(root, default_branch=b"main"))
            if ".gitignore" in review.selected:
                with (root / ".gitignore").open("xb") as output:
                    output.write(IGNORE)
        try:
            fetched = git.fetch("", repo, protocol_version=0).refs.get(MAIN)
            if fetched:
                repo.refs[Ref(b"refs/cmpnd/main")] = fetched
            if fetched != remote:
                raise CliError("Git main changed during review. Review it again.")
            binding = Path(repo.controldir()) / "cmpnd.json"
            if not binding.exists():
                with binding.open("x") as output:
                    json.dump({"endpoint": endpoint, "org": org, "program": program}, output)
            tip = review.tip
            if review.selected:
                work = repo.get_worktree()
                work.stage(review.selected)
                tip = work.commit(message=f"Publish program changes\n\nCmpnd-CLI-Version: {__version__}\n".encode())
                if proposed_trees(root, repo, Review(tip, [], [], [], False)) != trees:
                    raise CliError("The committed tree changed. Check your commit before pushing.")
            if not tip:
                raise CliError("Create a commit before deploying.")
            if tip != remote:
                push(git, repo, remote, tip)
                repo.refs[Ref(b"refs/cmpnd/main")] = tip
        except GitProtocolError as exc:
            raise CliError("Git transfer failed. Check the program tip before retrying.") from exc
        published = client.post(
            f"/api/v1/publications/{program}",
            json={
                "tip": tip.decode(),
                "frontend_only": frontend,
                "cli_version": __version__,
                "retry": state.get("publication") == "failed",
            },
        )
        if published.get("fragment_id"):
            published["frontend_url"] = f"{endpoint}/ui/frontends/{program}"
        return published
