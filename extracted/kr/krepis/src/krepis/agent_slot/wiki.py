"""Keep an agent's side of the shared wiki current (live `wiki`): every hour refresh the copy it reads and publish its
saved reports and its own page, once a night consolidate its notes, with the push key never beside the model.

The rendered `agent-wiki-<agent>.service` runs this on its hourly timer. Consolidation runs only in the hour
`wiki.hour_utc`. Agens's `wiki consolidate` calls the model, then
scans, commits and pushes. Two bare repositories stand between it and the wiki's remote:

* the **key repository**, `<wiki.key_repo>/wiki.git` on the host, outside every folder the live container mounts.
  Only the key steps write it, so its hooks and config are the host's. The model step sees it read-only.
* the **mirror**, `<state folder>/wiki.git`, the upstream of Agens's working copy. The model step writes it.
  The key steps never run git in it: they only fetch from it, and git's local fetch runs no hook of the source
  repository and ignores its `uploadpack.packObjectsHook` (protected configuration).

One run makes up to seven short-lived containers from the live image, in order:

1. `sync` (git only, deploy key, key repository only): on the first run, or after a clone that never finished, it
   clones the key repository into a temporary folder and renames it into place. Every run fetches the remote's main
   and fast-forwards to it, unless the key repository holds commits the remote lacks (last night's, pushed in step 4).
   A remote that moved apart is merged with; only a conflicting edit is refused (`wiki_mirror_diverged`).
2. `refresh` (no credentials; every live mount but the live credentials, plus the key repository read-only): brings the
   mirror up to the key repository the same way, clones the working copy if it is missing or broken, then runs
   `agens wiki sync`, so what the agent reads holds what others pushed, pages merged by hand among them.
3. `consolidate` (only `wiki.secrets`, the router key; the same mounts and the same mirror step): runs
   `agens wiki consolidate`, which pushes to the mirror. Before it, with no credentials at all, `publish` runs
   `agens wiki publish-reports` when the Agens config has `reports`, which commits only reports/<author>/, and `page`
   runs `agens wiki publish-expert` when `wiki.own_page` is set and the agent left a new page at `<bash.workdir>/PAGE`,
   which commits only experts/<agent>/index.md. Both push to the mirror.
4. `push` (git only, deploy key; key repository read-write, mirror read-only): fast-forwards the key repository to
   the mirror, then pushes its main to the remote with hooks off. It runs whenever step 1 succeeded, so a commit
   that a failed push left behind goes out the next night.
5. `snapshot` (no credentials; the host's first agent with a wiki only, so there is one writer): scans a clone of the
   key repository with the wiki's own rules and prints it. The host stores its pages as SNAPSHOT for the console.

Key steps run git with `core.hooksPath=/dev/null` and no system config. The credentials sit on a per-step ramfs,
written before and removed after each step whatever the outcome. The unit's stop hook removes them after a killed
run. SSH trusts only the host keys in `wiki.known_hosts`.

A run publishes its record: `ok`, or `attention` when Agens reports notes waiting longer than `wiki.stale_after_s`
or the agent's own page in the wiki was last checked more than `wiki.own_page.stale_after_days` ago, or is missing. An `attention` run
also exits non-zero (`wiki_notes_stale`, `wiki_page_stale`), so it pages like any failure. A failure prints one
structured line with a fixed reason and exits non-zero, and the unit's `failure_page` stop hook pages.
Standards considered: a GitHub App token over HTTPS (the wiki's main takes direct pushes only from a deploy key)
and Agens holding the key itself (the model step would run beside it)."""
from __future__ import annotations

import base64
import io
import json
import os
import subprocess
import tarfile
from collections.abc import Callable
from datetime import date, datetime, timezone
from functools import partial
from pathlib import Path, PurePosixPath
from typing import IO, TYPE_CHECKING, cast

import yaml

from krepis.safe_arguments import ArgumentParser

from . import lead, network, secret_files, slot
from .job import agens_line

if TYPE_CHECKING:
    from .image import Runner
    from .publish_agens_health import BuildEnvelope
    from .settings import LiveSettings, Settings

#: The bare mirror, relative to the agent's state directory.
MIRROR = "wiki.git"
#: The deploy key and known hosts file names on the step's ramfs.
KEY, KNOWN_HOSTS = "WIKI_DEPLOY_KEY", "KNOWN_HOSTS"
STEPS = ("sync", "refresh", "publish", "page", "consolidate", "push", "snapshot")
#: The agent's own page, relative to its work folder, as a scheduled job of its leaves it to be published.
PAGE = "expert/index.md"
#: The console's copy of the wiki, beside the check records. The console marks one older than three hours out of date.
SNAPSHOT = "wiki/snapshot.json"
#: A git step talks to one remote; consolidation makes one model call per inbox.
GIT_TIMEOUT_S = 5 * 60
CONSOLIDATE_TIMEOUT_S = 30 * 60
UNIT_LIMIT_S = 6 * GIT_TIMEOUT_S + CONSOLIDATE_TIMEOUT_S + 4 * 60

# Each script takes its paths and remote as positional arguments, never spliced into the text. A repository that is
# missing, or not one with a main branch (a clone that never finished), is made anew in a temporary folder renamed
# into place. `follow` moves main to the fetched ref when it is behind and keeps it when it is ahead. When the two moved
# apart (another agent pushed to the same wiki, or a push was lost), `merge` makes a merge commit of main and the ref, as
# `git pull` does: every edit on both sides is kept, a rerun finds main already holding the ref, and only an edit that
# conflicts exits 3. A replay of patches (rebase or cherry-pick) was rejected: patch identity ignores whitespace, so
# it can drop a distinct edit, and a replayed commit's changed context makes the next run's replay fail. The push step tries
# three times, merging whatever the remote took in between, so agents sharing one wiki never need a person.
_LIB = """set -eu
ok() { git --git-dir="$1" rev-parse -q --verify refs/heads/main >/dev/null 2>&1; }
merge() {
  t=$(mktemp -d)
  git --git-dir="$1" worktree prune
  git --git-dir="$1" worktree add --quiet --detach "$t/w" main
  if ! git -C "$t/w" -c user.name=agent-wiki -c user.email=agent-wiki@agens.invalid merge --no-edit --no-ff \
      -m "Merge the wiki's main" "$2" >/dev/null 2>&1; then
    git -C "$t/w" merge --abort >/dev/null 2>&1 || true
    git --git-dir="$1" worktree remove --force "$t/w"
    exit 3
  fi
  head=$(git -C "$t/w" rev-parse HEAD)
  git --git-dir="$1" worktree remove --force "$t/w"
  git --git-dir="$1" update-ref refs/heads/main "$head"
}
follow() {
  if git --git-dir="$1" merge-base --is-ancestor main "$2"; then git --git-dir="$1" update-ref refs/heads/main "$2"
  elif ! git --git-dir="$1" merge-base --is-ancestor "$2" main; then merge "$1" "$2"; fi
}
"""
SYNC = _LIB + """repo=$1/wiki.git remote=$2
if ! ok "$repo"; then
  rm -rf "$repo" "$repo.new"
  git clone --quiet --bare --single-branch --branch main "$remote" "$repo.new"
  mv "$repo.new" "$repo"
fi
git --git-dir="$repo" fetch --quiet "$remote" +refs/heads/main:refs/remotes/origin/main
follow "$repo" refs/remotes/origin/main"""
MERGE = _LIB + """key=$1/wiki.git mirror=$2 work=$3
shift 3
if ! ok "$mirror"; then
  rm -rf "$mirror" "$mirror.new"
  git clone --quiet --bare --single-branch --branch main "$key" "$mirror.new"
  mv "$mirror.new" "$mirror"
fi
git --git-dir="$mirror" fetch --quiet "$key" +refs/heads/main:refs/remotes/key/main
follow "$mirror" refs/remotes/key/main
if ! git -C "$work" rev-parse -q --verify HEAD >/dev/null 2>&1; then
  rm -rf "$work" "$work.new"
  git clone --quiet --branch main "$mirror" "$work.new"
  mv "$work.new" "$work"
fi
exec "$@"
"""
PUSH = _LIB + """repo=$1/wiki.git mirror=$2 remote=$3 page=$4
git --git-dir="$repo" fetch --quiet "$mirror" +refs/heads/main:refs/remotes/mirror/main
follow "$repo" refs/remotes/mirror/main
for try in 1 2 3; do
  if git --git-dir="$repo" push --quiet "$remote" main:main; then
    git --git-dir="$repo" show "main:$page" 2>/dev/null | sed -n '2,4s/^Last checked: //p'
    exit 0
  fi
  git --git-dir="$repo" fetch --quiet "$remote" +refs/heads/main:refs/remotes/origin/main
  follow "$repo" refs/remotes/origin/main
done
exit 1"""
#: Publishes the page when its "Last checked" date, which Agens's page rules require, is later than the wiki's. The wiki
#: itself is the record: a page lost before the push goes out again, and an old file never undoes a person's edit. A page
#: without such a date goes to Agens, which refuses it. The agent's file is read once, into this container.
SEND = """set -e
[ -f "$1" ] || exit 0
page=$(mktemp)
cat "$1" > "$page"
if [ -n "$(git --git-dir="$2" ls-tree main -- "$3")" ]; then git --git-dir="$2" show "main:$3" > "$page.wiki"
else : > "$page.wiki"; fi
checked() { sed -n '2,4s/^Last checked: \\([0-9]\\{4\\}\\)-\\([0-9][0-9]\\)-\\([0-9][0-9]\\)$/\\1\\2\\3/p' "$1" | head -n 1; }
new=$(checked "$page") old=$(checked "$page.wiki")
[ "${new:-99999999}" -gt "${old:-0}" ] || exit 0
shift 3
exec "$@" --file "$page\""""
#: Scans one commit and prints it: its id and date, then the scanned files as a tar in base64. The clone is this
#: container's own, so what is stored is what was scanned, and no page can exempt itself from the scan.
SHOW = """set -eu
t=$(mktemp -d)
git clone --quiet "$1/wiki.git" "$t/wiki"
git -C "$t/wiki" log -1 --format='%H %cI'
rm -rf "$t/wiki/.git" "$t/wiki/.gitleaksignore"
gitleaks dir --redact --no-banner --log-level error --ignore-gitleaks-allow --exit-code 4 --config "$2" "$t/wiki" >&2
tar -cf "$t/wiki.tar" -C "$t/wiki" .
base64 "$t/wiki.tar\""""
SCAN_REFUSED = 4
#: Where the key repository's folder appears in a step container.
KEY_REPO_MOUNT = "/srv/wiki-key"
DIVERGED = 3


def check_id(agent: str) -> str:
    return f"agent-wiki-{agent}"


def unit(agent: str) -> str:
    return f"agent-wiki-{agent}"


def label(agent: str) -> str:
    return f"Agent {agent}: wiki consolidation"


def publish_reports(config: dict[str, object]) -> bool:
    """Whether the Agens config saves reports, which the job then publishes every hour."""
    return isinstance(config.get("reports"), dict)


def credential_dir(agent: str, step: str) -> Path:
    if step not in STEPS:
        raise ValueError("wiki step refused")
    return Path(secret_files.LEAD_ROOT) / agent / f"wiki-{step}"


def container(agent: str, step: str) -> str:
    if step not in STEPS:
        raise ValueError("wiki step refused")
    return f"agent-wiki-{agent}-{step}"


class Refused(Exception):
    def __init__(self, code: str, **detail: object) -> None:
        super().__init__(code)
        self.code = code
        self.detail = detail


def ssh_command(mount: str) -> str:
    """Only the deploy key, only the pinned host keys: an unknown host key fails the step, it is never learned."""
    return " ".join(["ssh", "-i", f"{mount}/{KEY}", "-o", "IdentitiesOnly=yes", "-o", "StrictHostKeyChecking=yes",
                     "-o", f"UserKnownHostsFile={mount}/{KNOWN_HOSTS}", "-o", "BatchMode=yes"])


def wiki_paths(config: dict[str, object], state_dir: str) -> tuple[str, str]:
    """The working copy and inbox folder from the agent's Agens config, each inside the state directory, which is
    the only folder the step containers mount."""
    wiki = config.get("wiki")
    if not isinstance(wiki, dict):
        raise Refused("wiki_not_configured")
    entry = cast(dict[str, object], wiki)
    state = PurePosixPath(state_dir)
    paths: list[str] = []
    for key in ("repo_path", "inbox_path"):
        value = entry.get(key)
        path = PurePosixPath(value) if isinstance(value, str) else None
        if path is None or not path.is_absolute() or ".." in path.parts or state not in path.parents \
                or path == state / MIRROR or state / MIRROR in path.parents:
            raise Refused("wiki_paths_refused", key=key)
        paths.append(str(path))
    return paths[0], paths[1]


def wiki_page(path: str, text: str) -> dict[str, str]:
    """One page as the console shows it. Front matter is a YAML mapping, empty or not; any other text between two rules
    is the body's. Values are read as written (`BaseLoader`): a date, a number or `false` is its own text."""
    lines = text.splitlines(keepends=True)
    fences = [number for number, line in enumerate(lines) if line.rstrip() == "---"][:2]
    front, body = cast(dict[str, object], {}), text
    if len(fences) == 2 and fences[0] == 0:
        try:
            head = cast(object, yaml.load("".join(lines[1:fences[1]]), Loader=yaml.BaseLoader))
        except yaml.YAMLError:
            head = text
        if head is None or isinstance(head, dict):
            front, body = cast(dict[str, object], head or {}), "".join(lines[fences[1] + 1:])
    return {"path": path, "name": str(front.get("name", path)), "description": str(front.get("description", "")),
            "updated": str(front.get("updated", "")), "body": body}


def snapshot_document(shown: str, now: datetime) -> dict[str, object]:
    """The console's copy, from what the snapshot step printed: the shared pages and each agent's own. A link is none."""
    first, _, archive = shown.partition("\n")
    commit, committed_at = first.split(" ")
    pages: list[dict[str, str]] = []
    with tarfile.open(fileobj=io.BytesIO(base64.b64decode(archive))) as tar:
        for member in tar:
            path = PurePosixPath(member.name)
            own = len(path.parts) == 3 and path.parts[0] == "experts"
            if member.isfile() and path.suffix == ".md" and (own or len(path.parts) == 1):
                pages.append(wiki_page(str(path), cast("IO[bytes]", tar.extractfile(member)).read().decode(errors="replace")))
    return {"schema": 1, "commit": commit, "committed_at": committed_at, "generated_at": now.isoformat(),
            "pages": sorted(pages, key=lambda page: page["path"])}


def run(*, settings: Settings, agent: str, deployment: LiveSettings, command: Runner,
        resolve: Callable[[str], str], mount: Callable[[Path], None], release: Callable[[Path], None],
        s3: slot.ObjectStore, build: BuildEnvelope, now: datetime, mounts: str = "/proc/self/mounts",
        identity: Callable[[str], tuple[int, int]] | None = None, snapshot: bool = False) -> tuple[int, dict[str, object]]:
    """One hour's run: its exit status and the structured line `main` prints. `snapshot`: this agent's run writes the
    console's copy of the wiki."""
    wiki = deployment.wiki
    event: dict[str, object] = {"event": "agent_wiki", "agent": agent, "check_id": check_id(agent)}

    def failed(reason: str, **detail: object) -> tuple[int, dict[str, object]]:
        return 1, {**event, "outcome": "error", "reason": reason, **detail}

    if wiki is None:
        return failed("wiki_not_configured")
    live = lead.live_container(settings, deployment, command)
    if live is None:
        return failed("container_not_running")
    image, entrypoint, mounts_seen = live
    state_dir = str(Path(deployment.state).parent)
    sources = {destination: source for destination, (source, _) in mounts_seen.items()}
    # The model step gets every mount of the live container (config, role and prompt files, state) but its
    # credentials: Agens reads its pinned prompt and scan rules where the live container does.
    live_volumes = [f"--volume={source}:{destination}:{'rw' if writable else 'ro'}"
                    for destination, (source, writable) in sorted(mounts_seen.items())
                    if destination != secret_files.MOUNT]
    # Compared after resolving `..` and symlinks on the host, so no detour can place the key inside a live mount.
    key_repo = Path(wiki.key_repo).resolve()
    if any(key_repo == resolved or resolved in key_repo.parents or key_repo in resolved.parents
           for resolved in (Path(source).resolve() for source, _ in mounts_seen.values())):
        return failed("wiki_key_repo_refused")
    try:
        loaded = cast(object, json.loads(Path(sources[deployment.config_target]).read_text(encoding="utf-8")))
        config = cast(dict[str, object], loaded) if isinstance(loaded, dict) else {}
        repo_path, _ = wiki_paths(config, state_dir)
    except Refused as refused:
        return failed(refused.code, **refused.detail)
    except (OSError, ValueError):
        return failed("wiki_not_configured")
    bash = config.get("bash")
    workdir = cast(dict[str, object], bash).get("workdir") if isinstance(bash, dict) else None
    if wiki.own_page is not None and not isinstance(workdir, str):
        return failed("wiki_not_configured")
    consolidating, publishing = now.hour == wiki.hour_utc, publish_reports(config)
    uid, gid = (identity or lead.account)(deployment.account)
    mirror, own_page = f"{state_dir}/{MIRROR}", f"experts/{agent}/index.md"
    try:
        Path(wiki.key_repo).mkdir(mode=0o700, parents=True, exist_ok=True)
        os.chown(wiki.key_repo, uid, gid)
    except OSError as error:
        return failed("wiki_key_repo_unwritable", error_type=type(error).__name__)
    key_rw, key_ro = f"--volume={wiki.key_repo}:{KEY_REPO_MOUNT}:rw", f"--volume={wiki.key_repo}:{KEY_REPO_MOUNT}:ro"
    mirror_ro = f"--volume={sources[state_dir]}/{MIRROR}:{mirror}:ro"
    run_id = now.strftime("%Y-%m-%dT%H:%M:%SZ")

    def step(name: str, secrets: dict[str, str], argv_tail: list[str], timeout: int, volumes: list[str],
             env: dict[str, str] | None = None, files: dict[str, str] | None = None) -> subprocess.CompletedProcess[str]:
        directory, box = credential_dir(agent, name), container(agent, name)
        if not lead.remove_container(command, settings.podman, box):
            raise Refused("stale_container", step=name)
        try:
            secret_files.write(directory, secrets, resolve, uid=uid, gid=gid, mounts=mounts, mount=mount,
                               files=files)
        except secret_files.Refused as error:
            left = secret_files.remove(directory, mounts=mounts, release=release)
            raise Refused("credentials_unavailable", step=name, detail="; ".join([str(error), *left])[:200]) from None
        try:
            argv = [settings.podman, "run", "--rm", f"--name={box}", f"--timeout={timeout}", "--pull=never",
                    f"--network={network.BRIDGE}", "--read-only", "--cap-drop=all",
                    "--security-opt=no-new-privileges",
                    f"--userns=auto:uidmapping={deployment.image_uid}:{uid}:1,gidmapping={deployment.image_uid}:{gid}:1",
                    *volumes, f"--volume={directory}:{lead.LEAD_MOUNT}:ro",
                    *(f"--env={k}={v}" for k, v in secret_files.file_bindings(list(secrets), lead.LEAD_MOUNT).items()),
                    *(f"--env={k}={v}" for k, v in sorted((env or {}).items())),
                    *argv_tail[:1], image, *argv_tail[1:]]
            try:
                return command(argv, timeout=timeout)
            except subprocess.TimeoutExpired:
                # As timeout(1) reports it: a failed step like any other, so the steps after it still run.
                return subprocess.CompletedProcess(argv, 124, "", "")
        finally:
            cleanup = [] if lead.remove_container(command, settings.podman, box) else ["the container was not removed"]
            cleanup += secret_files.remove(directory, mounts=mounts, release=release)
            if cleanup:
                raise Refused("credential_cleanup_failed", step=name, detail="; ".join(cleanup)[:200])

    git_env = {"GIT_SSH_COMMAND": ssh_command(lead.LEAD_MOUNT), "HOME": "/tmp", "GIT_CONFIG_NOSYSTEM": "1",
               "GIT_CONFIG_COUNT": "1", "GIT_CONFIG_KEY_0": "core.hooksPath", "GIT_CONFIG_VALUE_0": "/dev/null"}
    key = {KEY: wiki.key}
    hosts = {KNOWN_HOSTS: "".join(f"{line}\n" for line in wiki.known_hosts)}
    shell = ["--entrypoint=/bin/sh", "-c"]
    try:
        synced = step("sync", key, [*shell, SYNC, "sync", KEY_REPO_MOUNT, wiki.remote], GIT_TIMEOUT_S, [key_rw],
                      git_env, hosts)
        if synced.returncode == DIVERGED:
            return failed("wiki_mirror_diverged")
        # git's own words go in the journal line only: the published envelope carries codes, never free text.
        if synced.returncode != 0:
            return failed("wiki_sync_failed", exit_code=synced.returncode, git_error=slot.error_lines(synced)[:400])

        def agens(name: str, *arguments: str, within: tuple[str, ...] = (), secrets: dict[str, str] | None = None,
                  timeout: int = GIT_TIMEOUT_S) -> subprocess.CompletedProcess[str]:
            """One `agens wiki` command on a copy of the key repository's main, run by the shell script `within`."""
            return step(name, secrets or {}, [*shell, MERGE, name, KEY_REPO_MOUNT, mirror, repo_path, *within,
                                              *entrypoint, "wiki", *arguments],
                        timeout, [*live_volumes, key_ro], {"HOME": "/tmp"})

        configured = ("--config", deployment.config_target)
        refreshed = agens("refresh", "sync", *configured)
        published = agens("publish", "publish-reports", *configured, "--run-id", run_id) if publishing else None
        rules = str(cast(dict[str, object], config["wiki"]).get("secret_scan_config"))
        paged = agens("page", "publish-expert", "--repo", repo_path, "--agent", agent, "--scan-config", rules,
                      "--out", f"{state_dir}/expert", "--run-id", run_id,
                      within=("/bin/sh", "-c", SEND, "page", f"{workdir}/{PAGE}", mirror, own_page)
                      ) if wiki.own_page else None
        merged = agens("consolidate", "consolidate", *configured, "--run-id", run_id, secrets=wiki.secrets,
                       timeout=CONSOLIDATE_TIMEOUT_S) if consolidating else None
        pushed = step("push", key, [*shell, PUSH, "push", KEY_REPO_MOUNT, mirror, wiki.remote, own_page], GIT_TIMEOUT_S,
                      [key_rw, mirror_ro], git_env, hosts)
        if snapshot and pushed.returncode == 0:
            # The run's line says how the copy went, whatever else failed; it is no reason to hide that.
            try:
                shown = step("snapshot", {}, [*shell, SHOW, "snapshot", KEY_REPO_MOUNT, rules], GIT_TIMEOUT_S,
                             [*live_volumes, key_ro], {"HOME": "/tmp"})
                if shown.returncode != 0:
                    raise Refused("wiki_snapshot_refused" if shown.returncode == SCAN_REFUSED else "wiki_snapshot_failed",
                                  exit_code=shown.returncode)
                document = snapshot_document(shown.stdout, now)
                s3.put_object(Bucket=settings.bucket, Key=settings.check_path(SNAPSHOT),
                              Body=json.dumps(document).encode(), ContentType="application/json")
                event["snapshot"] = {"outcome": "ok", "commit": document["commit"],
                                     "pages": len(cast(list[object], document["pages"]))}
            except Refused as refused:
                event["snapshot"] = {"outcome": refused.code, **refused.detail}
            except Exception as error:  # noqa: BLE001 - reported by reason code, never with its text
                event["snapshot"] = {"outcome": "wiki_snapshot_failed", "error_type": type(error).__name__}
    except Refused as refused:
        return failed(refused.code, **refused.detail)
    if refreshed.returncode != 0:
        return failed("wiki_refresh_failed", exit_code=refreshed.returncode, agens=agens_line(refreshed.stdout))
    # A failed publish leaves its reports in the outbox for the next hour; consolidation and the push still ran.
    reported = agens_line(published.stdout) if published is not None else None
    if published is not None and published.returncode != 0:
        return failed("wiki_publish_failed", exit_code=published.returncode, agens=reported)
    # The wiki keeps the last good page, and the agent's next job mends the refused one.
    if paged is not None and paged.returncode != 0:
        return failed("wiki_page_refused", exit_code=paged.returncode, agens=agens_line(paged.stdout))
    finished = agens_line(merged.stdout) if merged is not None else None
    if merged is not None and merged.returncode != 0:
        return failed("wiki_consolidate_failed", exit_code=merged.returncode, agens=finished)
    if pushed.returncode == DIVERGED:
        return failed("wiki_mirror_diverged")
    if pushed.returncode != 0:
        return failed("wiki_push_failed", exit_code=pushed.returncode, git_error=slot.error_lines(pushed)[:400])
    stored = cast(dict[str, object], event.get("snapshot", {})).get("outcome", "ok")
    if stored != "ok":
        return failed(str(stored))
    published_count = reported.get("published") if reported is not None else None
    if merged is None:
        # The nightly record covers the job; an hourly run that fails pages through the unit's stop hook.
        if publishing and type(published_count) is not int:
            return failed("wiki_result_unread")
        return 0, {**event, "outcome": "ok", "mode": "hourly", "published": published_count}
    # Agens reports null when no note waits. A missing line or field is unknown, never healthy.
    if finished is None or "oldest_pending_seconds" not in finished:
        return failed("wiki_result_unread")
    pending = finished["oldest_pending_seconds"]
    if pending is not None and type(pending) is not int:
        return failed("wiki_result_unread")
    age = pending or 0
    late = ["wiki_notes_stale"] if age > wiki.stale_after_s else []
    findings = [{"key": "oldest_pending_seconds", "detail": str(age)}]
    if wiki.own_page is not None:
        # What a reader of the wiki sees: the date of the page that the push just sent. A date to come is no date.
        try:
            page_days = (now.date() - date.fromisoformat(pushed.stdout.strip())).days
        except ValueError:
            page_days = None
        findings.append({"key": "page_age_days", "detail": "no page" if page_days is None else str(page_days)})
        if page_days is None or not -1 <= page_days <= wiki.own_page.stale_after_days:
            late.append("wiki_page_stale")
    status = "attention" if late else "ok"
    from .publish_agens_health import publish_envelope

    try:
        envelope = build(check_id=check_id(agent), label=label(agent), status=status,
                         summary=f"{label(agent)}: {', '.join(late) or 'done'}",
                         cadence_minutes=24 * 60,
                         findings=findings, now=now)
        publish_envelope(s3, settings, check_id(agent), envelope)
    except Exception as error:  # noqa: BLE001 - reported by reason code, never with its text
        return failed("publish_failed", error_type=type(error).__name__)
    if late:
        # The record says attention; the exit status makes the stop hook page, since it waits for a person.
        return failed(late[0], oldest_pending_seconds=age, verdict_published=True)
    return 0, {**event, "outcome": "ok", "status": status, "oldest_pending_seconds": age,
               "commits": finished.get("commits"), "published": published_count}


def main(argv: list[str] | None = None, *, s3: slot.ObjectStore | None = None) -> int:
    from . import context as ctx
    from . import failure_page
    from .publish_agens_health import load_builder
    from .settings import Settings

    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--config", required=True, type=Path)
    parser.add_argument("--agent", required=True)
    parser.add_argument("--cleanup", action="store_true",
                        help="the unit's stop hook: remove every step's container and credential ramfs")
    args = parser.parse_args(argv)
    settings, agents = Settings.load(args.config)
    if not ctx.AGENT.fullmatch(args.agent):
        parser.refuse("an agent name is required")
    if args.cleanup:
        failed: list[str] = []
        for name in STEPS:
            if not lead.remove_container(slot.run_command, settings.podman, container(args.agent, name)):
                failed.append(f"the {name} container was not removed")
            failed += secret_files.remove(credential_dir(args.agent, name),
                                          release=partial(secret_files.unmount, binary=settings.umount))
        print(json.dumps({"event": "agent_wiki_cleanup", "agent": args.agent,
                          "outcome": "failed" if failed else "ok", "reasons": failed}, sort_keys=True))
        return 1 if failed else 0
    deployment = agents.get(args.agent)
    if deployment is None or deployment.wiki is None:
        parser.refuse("a live agent with a wiki is required")
    store, build = s3 or slot.s3_client(settings.region), load_builder()
    status, line = run(settings=settings, agent=args.agent, deployment=deployment, command=slot.run_command,
                       resolve=partial(secret_files.ssm_secret, region=settings.region),
                       mount=partial(secret_files.mount_ramfs, binary=settings.mount),
                       release=partial(secret_files.unmount, binary=settings.umount),
                       s3=store, build=build, now=datetime.now(timezone.utc),
                       snapshot=args.agent == min(name for name, live in agents.items() if live.wiki is not None))
    failure_page.publish_run_failure(status, line, settings=settings, agents=agents, agent=args.agent,
                                     unit="wiki", s3=store, build=build)
    print(json.dumps(line, sort_keys=True))
    return status


if __name__ == "__main__":
    raise SystemExit(main())
