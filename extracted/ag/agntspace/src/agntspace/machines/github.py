"""The hub's GitHub calls for Machines (phase 2: runners in two clicks).

Auth follows Agent runs (``agent_runs/ci_source.py``): the token saved in the
encrypted credential store under ``github``, otherwise the GitHub CLI if it is
installed and signed in. Nothing here is cached and nothing is written to the
vault.

- registration / removal tokens for a repository's self-hosted runners;
- the official runner release asset (URL + sha256) for a machine's OS/arch,
  which the machine downloads and verifies itself;
- repository variables, and which variable a repository's workflows read to
  pick a runner (``vars.<NAME>`` with RUNNER in the name).
"""

from __future__ import annotations

import asyncio
import base64
import json
import re
from typing import Any

from agntspace.infra.process_flags import no_window_kwargs
from agntspace.integrations.gh_cli import find_gh

CREDENTIAL_SERVICE = "github"
_API = "https://api.github.com/"
_RUNNER_REPO = "actions/runner"
_REPO_RE = re.compile(r"^[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+$")
_VAR_RE = re.compile(r"vars\.([A-Za-z_][A-Za-z0-9_]*RUNNER[A-Za-z0-9_]*)")  # arch:deterministic — the GitHub Actions expression syntax for a repository variable
_OS = {"linux": "linux", "darwin": "osx", "macos": "osx", "windows": "win", "win32": "win"}  # arch:deterministic — actions/runner's asset naming
_ARCH = {"x86_64": "x64", "amd64": "x64", "x64": "x64", "arm64": "arm64", "aarch64": "arm64", "armv7l": "arm"}  # arch:deterministic — actions/runner's asset naming


class GitHubError(RuntimeError):
    """A GitHub call failed; ``code`` says why in one word."""

    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code


def check_repo(repo: str) -> str:
    clean = str(repo or "").strip().strip("/")
    if not _REPO_RE.match(clean):
        raise GitHubError("bad_repo", f"{repo!r} is not an owner/name repository")
    return clean


def runner_platform(platform: str, arch: str) -> tuple[str, str]:
    """``(os, arch)`` in actions/runner's asset vocabulary, or a GitHubError."""
    os_name = _OS.get(str(platform or "").lower())
    arch_name = _ARCH.get(str(arch or "").lower())
    if not os_name or not arch_name:
        raise GitHubError("unsupported_platform", f"GitHub publishes no runner for {platform or '?'} on {arch or '?'}")
    return os_name, arch_name


def runner_labels(platform: str, arch: str, extra: list[str] | None = None) -> list[str]:
    """The labels a runner on this machine answers to — GitHub's defaults
    (self-hosted, OS, arch) plus the owner's."""
    os_label = {"linux": "linux", "osx": "macOS", "win": "windows"}[runner_platform(platform, arch)[0]]
    arch_label = {"x64": "x64", "arm64": "arm64", "arm": "arm"}[runner_platform(platform, arch)[1]]
    labels = ["self-hosted", os_label, arch_label]
    for label in extra or []:
        clean = str(label).strip()
        if clean and clean not in labels and re.fullmatch(r"[A-Za-z0-9_.-]{1,40}", clean):
            labels.append(clean)
    return labels


async def _run(argv: list[str], stdin: bytes | None = None) -> tuple[int, str, str]:
    proc = await asyncio.create_subprocess_exec(
        *argv, stdin=asyncio.subprocess.PIPE if stdin is not None else None,
        stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE, **no_window_kwargs(),
    )
    out, err = await proc.communicate(stdin)
    return proc.returncode or 0, out.decode("utf-8", "replace"), err.decode("utf-8", "replace")


_CONCURRENCY = 8  # arch:deterministic — at most this many GitHub calls in flight from one listing


def _rate_limited() -> GitHubError:
    """GitHub answers a used-up API limit with 403, which read as "you need
    admin rights on the repository" and sent people after the wrong cause
    (seen 2026-11-21)."""
    return GitHubError(
        "github_rate_limited",
        "GitHub's API limit for this login is used up (5,000 calls an hour, shared with every tool that uses it). "
        "It resets within the hour; try again then.",
    )


async def gather_limited(factories: list[Any], limit: int = _CONCURRENCY) -> list[Any]:
    """Run ``factories`` (each returns an awaitable) at most ``limit`` at a
    time, results in order. Exceptions propagate, as with ``asyncio.gather``."""
    gate = asyncio.Semaphore(max(1, limit))

    async def one(factory: Any) -> Any:
        async with gate:
            return await factory()

    return await asyncio.gather(*(one(f) for f in factories))


class GitHubClient:
    def __init__(self, credential_store: Any = None, *, transport: Any = None, github_app: Any = None) -> None:
        self._creds = credential_store
        self._transport = transport  # tests: async (method, endpoint, body) -> (status, json)
        self._github_app = github_app

    def _token(self) -> str:
        if self._creds is None:
            return ""
        try:
            rec = self._creds.get(CREDENTIAL_SERVICE) or {}
        except Exception:  # noqa: BLE001
            return ""
        return str(rec.get("token") or "").strip()

    @property
    def auth(self) -> str:
        if self._transport is not None:
            return "test"
        if self._token():
            return "token"
        return "gh" if find_gh() else "none"

    async def request(
        self, method: str, endpoint: str, body: dict[str, Any] | None = None, *, allow_404: bool = False,
        rights: str = "admin rights",
    ) -> Any:
        """``rights`` names what a refusal means for this call: runner changes need admin
        rights, cancelling or re-running a workflow run needs write access."""
        if self._transport is not None:
            status, data = await self._transport(method, endpoint, body)
            return self._check(status, data, endpoint, allow_404, rights)
        token = ""
        if self._github_app and endpoint.startswith("repos/"):
            from agntspace.agent_runs.github_app import AppError

            try:
                token = await self._github_app.token("/".join(endpoint.split("/")[1:3]), write=method != "GET")
            except AppError as exc:
                raise GitHubError("github_forbidden", str(exc)) from exc
        token = token or self._token()
        if token:
            import httpx  # noqa: PLC0415

            async with httpx.AsyncClient(timeout=30) as client:
                resp = await client.request(
                    method, _API + endpoint, json=body,
                    headers={"Authorization": f"Bearer {token}", "Accept": "application/vnd.github+json",
                             "X-GitHub-Api-Version": "2022-11-28", "User-Agent": "agntspace-machines"},
                )
            data: Any = None
            if resp.content:
                try:
                    data = resp.json()
                except ValueError:
                    data = {"message": resp.text[:300]}
            return self._check(resp.status_code, data, endpoint, allow_404, rights)
        gh = find_gh()
        if gh is None:
            raise GitHubError("github_not_connected", "No GitHub token is saved and the GitHub CLI is not installed")
        argv = [gh, "api", "-X", method, endpoint, "-H", "Accept: application/vnd.github+json"]
        stdin = None
        if body is not None:
            argv += ["--input", "-"]
            stdin = json.dumps(body).encode()
        code, out, err = await _run(argv, stdin)
        if code != 0:
            text = (err or out).strip()
            if "HTTP 404" in text and allow_404:
                return None
            if "rate limit" in text.lower():
                raise _rate_limited()
            if "auth login" in text or "not logged" in text.lower():
                raise GitHubError("github_not_connected", "The GitHub CLI is not signed in; run `gh auth login` or save a token")
            if "HTTP 403" in text or "HTTP 401" in text:
                raise GitHubError("github_forbidden", f"GitHub refused {method} {endpoint}: you need {rights} on the repository ({text[:200]})")
            if "HTTP 409" in text:
                raise GitHubError("github_conflict", f"GitHub refused {method} {endpoint}: {text[:200]}")
            if "HTTP 404" in text:
                raise GitHubError("github_not_found", f"GitHub has no {endpoint} for this login")
            raise GitHubError("github_error", text[:300] or f"gh api {endpoint} failed")
        return json.loads(out) if out.strip() else None

    @staticmethod
    def _check(status: int, data: Any, endpoint: str, allow_404: bool, rights: str = "admin rights") -> Any:
        if status == 404 and allow_404:
            return None
        message = str((data or {}).get("message") or "") if isinstance(data, dict) else ""
        if status in (403, 429) and "rate limit" in message.lower():
            raise _rate_limited()
        if status in (401, 403):
            raise GitHubError("github_forbidden", f"GitHub refused {endpoint}: you need {rights} on the repository")
        if status == 409:
            message = (data or {}).get("message") if isinstance(data, dict) else None
            raise GitHubError("github_conflict", f"GitHub refused {endpoint}" + (f": {message}" if message else ""))
        if status == 404:
            raise GitHubError("github_not_found", f"GitHub has no {endpoint} for this login")
        if status >= 400:
            message = (data or {}).get("message") if isinstance(data, dict) else None
            raise GitHubError("github_error", f"GitHub answered {status}" + (f": {message}" if message else ""))
        return data

    # ── workflow runs ───────────────────────────────────────────────
    async def get_run(self, repo: str, run_id: int) -> dict[str, Any]:
        data = await self.request("GET", f"repos/{check_repo(repo)}/actions/runs/{int(run_id)}", rights="read access")
        return data if isinstance(data, dict) else {}

    async def cancel_run(self, repo: str, run_id: int) -> None:
        """Stop a queued or running workflow run. GitHub answers 409 when it has already finished."""
        await self.request("POST", f"repos/{check_repo(repo)}/actions/runs/{int(run_id)}/cancel", rights="write access")

    async def rerun_unfinished_jobs(self, repo: str, run_id: int) -> None:
        """Run again the jobs of a finished run that failed or were cancelled; passed jobs keep their result."""
        await self.request("POST", f"repos/{check_repo(repo)}/actions/runs/{int(run_id)}/rerun-failed-jobs", rights="write access")

    # ── runners ─────────────────────────────────────────────────────
    async def registration_token(self, repo: str) -> str:
        data = await self.request("POST", f"repos/{check_repo(repo)}/actions/runners/registration-token")
        token = str((data or {}).get("token") or "")
        if not token:
            raise GitHubError("github_error", "GitHub returned no registration token")
        return token

    async def remove_token(self, repo: str) -> str:
        data = await self.request("POST", f"repos/{check_repo(repo)}/actions/runners/remove-token")
        token = str((data or {}).get("token") or "")
        if not token:
            raise GitHubError("github_error", "GitHub returned no removal token")
        return token

    async def runner_asset(self, platform: str, arch: str) -> dict[str, str]:
        """The latest official runner for this OS/arch: download URL, file
        name, version and sha256 (the machine verifies it before unpacking)."""
        os_name, arch_name = runner_platform(platform, arch)
        release = await self.request("GET", f"repos/{_RUNNER_REPO}/releases/latest")
        version = str((release or {}).get("tag_name") or "").lstrip("v")
        ext = "zip" if os_name == "win" else "tar.gz"
        wanted = f"actions-runner-{os_name}-{arch_name}-{version}.{ext}"
        for asset in (release or {}).get("assets") or []:
            if asset.get("name") == wanted:
                digest = str(asset.get("digest") or "")
                sha256 = digest.split(":", 1)[1] if digest.startswith("sha256:") else ""
                if not sha256:
                    sha256 = _sha_from_notes(str(release.get("body") or ""), wanted)
                if not sha256:
                    raise GitHubError("no_checksum", f"GitHub published no sha256 for {wanted}; refusing to install an unverified runner")
                return {"url": str(asset.get("browser_download_url") or ""), "name": wanted, "version": version, "sha256": sha256}
        raise GitHubError("unsupported_platform", f"The runner release {version} has no {wanted}")

    async def list_runners(self, repo: str) -> list[dict[str, Any]]:
        data = await self.request("GET", f"repos/{check_repo(repo)}/actions/runners?per_page=100")
        return [
            {"id": r.get("id"), "name": r.get("name"), "status": r.get("status"), "busy": bool(r.get("busy")),
             "labels": [lbl.get("name") for lbl in r.get("labels") or []]}
            for r in (data or {}).get("runners") or []
        ]

    # ── repository variables ────────────────────────────────────────
    async def get_variable(self, repo: str, name: str) -> str | None:
        data = await self.request("GET", f"repos/{check_repo(repo)}/actions/variables/{_var_name(name)}", allow_404=True)
        return None if data is None else str(data.get("value") or "")

    async def set_variable(self, repo: str, name: str, value: str) -> None:
        repo, name = check_repo(repo), _var_name(name)
        if await self.get_variable(repo, name) is None:
            await self.request("POST", f"repos/{repo}/actions/variables", {"name": name, "value": value})
        else:
            await self.request("PATCH", f"repos/{repo}/actions/variables/{name}", {"name": name, "value": value})

    async def delete_variable(self, repo: str, name: str) -> bool:
        repo, name = check_repo(repo), _var_name(name)
        if await self.get_variable(repo, name) is None:
            return False
        await self.request("DELETE", f"repos/{repo}/actions/variables/{name}")
        return True

    async def runner_variables(self, repo: str) -> list[str]:
        """The variables this repository's workflows read to choose a runner,
        found in the workflow files on the default branch."""
        listing = await self.request("GET", f"repos/{check_repo(repo)}/contents/.github/workflows", allow_404=True)
        paths = [str(e.get("path") or "") for e in listing or [] if str(e.get("path") or "").endswith((".yml", ".yaml"))]

        async def read(path: str) -> set[str]:
            item = await self.request("GET", f"repos/{repo}/contents/{path}", allow_404=True)
            try:
                text = base64.b64decode(str((item or {}).get("content") or "")).decode("utf-8", "replace")
            except ValueError:
                return set()
            return set(_VAR_RE.findall(text))

        # The files are read concurrently: one at a time, a repository with
        # twenty workflows took most of the 32 s the Repositories list needed
        # for five repositories (measured 2026-11-21 through the GitHub CLI).
        names: set[str] = set()
        for found in await gather_limited([lambda p=p: read(p) for p in paths]):
            names.update(found)
        return sorted(names)


def _var_name(name: str) -> str:
    clean = str(name or "").strip()
    if not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]{0,99}", clean):
        raise GitHubError("bad_variable", f"{name!r} is not a repository variable name")
    return clean


def _sha_from_notes(body: str, filename: str) -> str:
    """Older runner releases list checksums in the notes:
    ``<!-- BEGIN SHA osx-x64 -->abc…<!-- END SHA osx-x64 -->``."""
    parts = filename.split("-")
    key = f"{parts[2]}-{parts[3]}" if len(parts) > 3 else ""
    match = re.search(rf"<!-- BEGIN SHA {re.escape(key)} -->([0-9a-f]{{64}})<!-- END SHA {re.escape(key)} -->", body)
    return match.group(1) if match else ""
