"""GitHub Actions CIRunner provider: workflow runs of a repository, with the source host's token.

`job` is a workflow file name (`ci.yml`) or empty for every workflow.
"""

from __future__ import annotations

import base64
import re
import urllib.error
import urllib.request
from datetime import datetime, timedelta, timezone
from typing import Any
from urllib.parse import quote

from action_platform.abc.ci_runner import LOG_WINDOW, Check, CIRunner, LogChunk, Stage
from action_platform.core import rest
from action_platform.core.context import Check as ReadinessCheck, Run, RunRef
from action_platform.core.exception import ProviderError
from action_platform.core.security import destination
from action_platform.providers.ci.log_file import LogFile, Tails

PUBLIC_API = "https://api.github.com"
PAGES_ACTION = "actions/deploy-pages@"
MAX_JOB_LOG = 32 * 1024 * 1024
MAX_RUN_LOG = 128 * 1024 * 1024
READ_CHUNK = 1024 * 1024
PUBLISHING = timedelta(minutes=2)
FAILED_JOBS = ("failure", "timed_out", "startup_failure", "action_required")
JOB_OF_URL = re.compile(r"/actions/runs/(\d+)(?:/job/(\d+))?")

STATUSES = {
    "queued": "queued",
    "waiting": "queued",
    "pending": "queued",
    "requested": "queued",
    "in_progress": "running",
}

CONCLUSIONS = {
    "success": "success",
    "failure": "failure",
    "timed_out": "failure",
    "startup_failure": "failure",
    "action_required": "failure",
    "neutral": "unstable",
    "cancelled": "aborted",
    "skipped": "aborted",
    "stale": "aborted",
}


class LogMissing(ProviderError):
    """GitHub holds no log of the job."""


def _last(stream: Any, keep: int) -> bytes:
    """The last `keep` bytes of a response, read in chunks."""
    data = bytearray()

    while chunk := stream.read(READ_CHUNK):
        data += chunk

        if len(data) > keep:
            del data[: len(data) - keep]

    return bytes(data)


def _utc(value: str | None) -> datetime | None:
    return datetime.fromisoformat(value.replace("Z", "+00:00")) if value else None


def _just_ended(item: dict) -> bool:
    ended = _utc(item.get("completed_at"))

    return ended is not None and datetime.now(timezone.utc) - ended < PUBLISHING


class CIGithubActions(CIRunner):
    """
    Args:
        repo (str): "owner/name".
        token (str): the source host's token.
        base_url (str | None): API root for GitHub Enterprise, e.g. https://ghe.example.com/api/v3.
    """

    name = "github_actions"
    embedded = True

    def __init__(
        self, repo: str, token: str | None = None, base_url: str | None = None
    ) -> None:
        if not repo:
            raise ProviderError("github_actions needs a repository")

        self.repo = repo
        self.token = token
        self.api = (base_url or PUBLIC_API).rstrip("/")

    def _headers(self) -> dict[str, str]:
        headers = {"x-github-api-version": "2022-11-28"}

        if self.token:
            headers["authorization"] = f"Bearer {self.token}"

        return headers

    def test(self) -> None:
        rest.call("GET", f"{self.api}/repos/{self.repo}", self._headers())

    def publish_checks(self, job: str, ref: str) -> list[ReadinessCheck]:
        """Whether GitHub Pages is on, for a workflow that deploys to it."""
        if PAGES_ACTION not in self._workflow(job, ref):
            return []

        repository = rest.call("GET", f"{self.api}/repos/{self.repo}", self._headers())
        enabled = (repository or {}).get("has_pages")

        if enabled is None:
            return []

        return [
            ReadinessCheck(
                "github.pages",
                bool(enabled),
                f"GitHub Pages is {'on' if enabled else 'not enabled'} on {self.repo}",
                fix=None
                if enabled
                else f"a repository admin enables it: Settings > Pages of {self.repo}, Source: GitHub Actions",
            )
        ]

    def _workflow(self, job: str, ref: str) -> str:
        if not job:
            return ""

        url = f"{self.api}/repos/{self.repo}/contents/.github/workflows/{quote(job, safe='')}"

        try:
            found = rest.call(
                "GET", f"{url}?ref={quote(ref, safe='')}", self._headers()
            )
        except rest.Missing:
            return ""

        content = (found or {}).get("content") or ""

        return base64.b64decode(content).decode("utf-8", "replace")

    def runs(self, job: str, limit: int = 50) -> list[Run]:
        base = f"{self.api}/repos/{self.repo}/actions"
        url = (
            f"{base}/workflows/{quote(job, safe='')}/runs" if job else f"{base}/runs"
        ) + f"?per_page={min(int(limit), 100)}"
        payload = rest.call("GET", url, self._headers()) or {}

        return [self._run(r) for r in payload.get("workflow_runs") or []]

    def _on_run(self, method: str, number: int, path: str = "", **options: Any) -> Any:
        """A call on the run whose id is `number`; a 404 says an id is expected."""
        url = f"{self.api}/repos/{self.repo}/actions/runs/{int(number)}{path}"

        try:
            return rest.call(method, url, self._headers(), **options)
        except rest.Missing as e:
            raise rest.Missing(
                f"GitHub has no run with id {int(number)} in {self.repo}: `number` is the run id "
                f"(the one in the run's URL), not the #{int(number)} GitHub shows. {e}"
            ) from e

    def run(self, job: str, number: int) -> Run:
        return self._run(self._on_run("GET", number) or {})

    @staticmethod
    def _run(item: dict) -> Run:
        if item.get("status") == "completed":
            status = CONCLUSIONS.get(item.get("conclusion") or "", "unknown")
        else:
            status = STATUSES.get(item.get("status") or "", "unknown")

        started = _utc(item.get("run_started_at") or item.get("created_at"))
        updated = _utc(item.get("updated_at"))
        duration = (
            int((updated - started).total_seconds() * 1000)
            if started and updated and status not in ("queued", "running")
            else None
        )

        return Run(
            number=int(item["id"]),
            status=status,
            url=item.get("html_url"),
            branch=item.get("head_branch"),
            sha=item.get("head_sha"),
            trigger=item.get("event"),
            started_at=started,
            duration_ms=duration,
            name=item.get("name"),
        )

    def _state(self, item: dict) -> str:
        if item.get("status") == "completed":
            return CONCLUSIONS.get(item.get("conclusion") or "", "unknown")

        return STATUSES.get(item.get("status") or "", "unknown")

    def _jobs(self, number: int) -> list[dict]:
        found = self._on_run("GET", number, "/jobs?per_page=100")

        return (found or {}).get("jobs") or []

    def _stage(self, item: dict, key: str) -> Stage:
        started = _utc(item.get("started_at"))
        ended = _utc(item.get("completed_at"))
        duration = (
            int((ended - started).total_seconds() * 1000) if started and ended else None
        )

        return Stage(
            id=str(item[key]),
            name=str(item.get("name") or item[key]),
            status=self._state(item),
            started_at=started,
            duration_ms=duration,
        )

    def stages(self, job: str, number: int) -> list[Stage]:
        return [self._stage(j, "id") for j in self._jobs(number)]

    def _job_log(self, job_id: str) -> bytes:
        request = urllib.request.Request(
            f"{self.api}/repos/{self.repo}/actions/jobs/{int(job_id)}/logs",
            headers={"user-agent": "action-platform", **self._headers()},
        )

        try:
            with destination.urlopen(request, timeout=60) as res:
                return _last(res, MAX_JOB_LOG)
        except urllib.error.HTTPError as e:
            if e.code in (404, 410):
                raise LogMissing(
                    f"GitHub holds no log of job {job_id}: it expired, was deleted or the job never ran"
                ) from e

            raise ProviderError(
                f"GitHub refused the log of job {job_id}: {e.code} {e.reason}"
            ) from e
        except urllib.error.URLError as e:
            raise ProviderError(f"cannot reach {self.api}: {e.reason}") from e

    @staticmethod
    def _held(waiting: str, steps: list[Stage]) -> LogChunk:
        return LogChunk(text="", next_start=0, more=True, waiting=waiting, steps=steps)

    def _node_log(self, job_id: str) -> bytes | LogChunk:
        """One job's log, or what the job is doing while GitHub does not serve it yet."""
        try:
            return self._job_log(job_id)
        except LogMissing:
            url = f"{self.api}/repos/{self.repo}/actions/jobs/{int(job_id)}"
            item = rest.call("GET", url, self._headers()) or {}
            steps = [self._stage(s, "number") for s in item.get("steps") or []]
            name = item.get("name") or f"job {job_id}"

            if item.get("status") != "completed":
                return self._held(
                    f"{name} is {self._state(item)}. GitHub serves its log when the job finishes.",
                    steps,
                )

            if item.get("conclusion") == "skipped":
                raise LogMissing(f"{name} was skipped: it has no log") from None

            if _just_ended(item):
                return self._held(
                    f"{name} finished. GitHub is still saving its log.", steps
                )

            raise

    def _run_log(self, number: int) -> LogFile | LogChunk:
        """The log of the run's failed jobs, or of every job when none failed, or how its jobs go while it runs."""
        state = self.run("", number).status
        jobs = self._jobs(number)

        if state in ("queued", "running"):
            return self._held(
                f"The run is {state}. GitHub serves the log of a job when that job finishes, and the whole log when the run does.",
                [self._stage(j, "id") for j in jobs],
            )

        failed = [j for j in jobs if j.get("conclusion") in FAILED_JOBS]
        ran = [j for j in failed or jobs if j.get("conclusion") != "skipped"]
        if not ran:
            raise LogMissing("no job of this run ran: it has no log")

        log = LogFile()

        try:
            waiting = self._gather(log, ran, jobs)
        except BaseException:
            log.close()
            raise

        if waiting is not None:
            log.close()

            return waiting

        return log

    def _gather(
        self, log: LogFile, ran: list[dict], jobs: list[dict]
    ) -> LogChunk | None:
        titles = [f"==> {item.get('name')} <==\n".encode() for item in ran]
        room = max(0, MAX_RUN_LOG - sum(len(title) + 1 for title in titles) + 1)
        tails = Tails(room)
        found = False

        try:
            for item in ran:
                try:
                    body = self._job_log(str(item["id"]))
                    found = True
                except LogMissing as e:
                    if _just_ended(item):
                        return self._held(
                            "The run finished. GitHub is still saving its log.",
                            [self._stage(j, "id") for j in jobs],
                        )

                    body = f"{e}\n".encode()

                tails.add(body)
                del body

            if not found:
                raise LogMissing(
                    "GitHub holds no log of this run: it expired or was deleted"
                )

            for title, file, length in zip(
                titles, tails.files, tails.lengths, strict=True
            ):
                log.write((b"\n" if log.size else b"") + title)
                log.append(file, length)
        finally:
            tails.close()

        return None

    def _log_data(self, number: int, node: str | None) -> LogFile | LogChunk:
        if not node:
            return self._run_log(number)

        found = self._node_log(node)

        if isinstance(found, LogChunk):
            return found

        log = LogFile()
        log.write(found)

        return log

    def log_size(self, job: str, number: int, node: str | None = None) -> int:
        data = self._log_data(number, node)

        if isinstance(data, LogChunk):
            return 0

        with data:
            return data.size

    def log_tail(
        self,
        job: str,
        number: int,
        node: str | None = None,
        limit: int | None = None,
    ) -> LogChunk:
        """The last window of the log, cut from one download, from its first whole line."""
        data = self._log_data(number, node)

        if isinstance(data, LogChunk):
            return data

        with data:
            size = data.size
            start = max(0, size - max(1, int(limit or LOG_WINDOW)))
            window = data.read(start, size - start)

        if start:
            cut = window.find(b"\n")

            if cut != -1 and cut + 1 < len(window):
                start += cut + 1
                window = window[cut + 1 :]

        return LogChunk(
            text=window.decode("utf-8", errors="replace"),
            next_start=size,
            more=False,
            start=start,
            size=size,
        )

    def log(
        self,
        job: str,
        number: int,
        start: int = 0,
        node: str | None = None,
        limit: int | None = None,
    ) -> LogChunk:
        data = self._log_data(number, node)

        if isinstance(data, LogChunk):
            return data

        with data:
            return self._window(data, start, limit)

    @staticmethod
    def _window(data: LogFile, start: int, limit: int | None) -> LogChunk:
        start = max(0, int(start))
        window = data.read(start, max(1, int(limit or LOG_WINDOW)))

        if start + len(window) < data.size and b"\n" in window:
            window = window[: window.rfind(b"\n") + 1]

        end = min(data.size, start + len(window))

        return LogChunk(
            text=window.decode("utf-8", errors="replace"),
            next_start=end,
            more=end < data.size,
        )

    def head(self, ref: str) -> str:
        """The commit `ref` points at on the host."""
        found = rest.call(
            "GET",
            f"{self.api}/repos/{self.repo}/commits/{quote(ref, safe='')}",
            self._headers(),
        )

        return str(found["sha"])

    def checks(self, ref: str) -> list[Check]:
        ref = str(ref).strip()

        if not ref:
            raise ProviderError("name a branch, a commit sha or a pull request number")

        if ref.isdigit():
            pull = rest.call(
                "GET", f"{self.api}/repos/{self.repo}/pulls/{ref}", self._headers()
            )
            ref = ((pull or {}).get("head") or {}).get("sha") or ""

        url = f"{self.api}/repos/{self.repo}/commits/{quote(ref, safe='')}/check-runs?per_page=100"
        found = (rest.call("GET", url, self._headers()) or {}).get("check_runs") or []
        checks = []

        for item in found:
            ids = JOB_OF_URL.search(item.get("details_url") or "")
            started = _utc(item.get("started_at"))
            ended = _utc(item.get("completed_at"))
            checks.append(
                Check(
                    name=str(item.get("name") or ""),
                    status=self._state(item),
                    url=item.get("html_url"),
                    run=int(ids.group(1)) if ids else None,
                    job=ids.group(2) if ids else None,
                    started_at=started,
                    duration_ms=int((ended - started).total_seconds() * 1000)
                    if started and ended
                    else None,
                )
            )

        return checks

    def cancel(self, job: str, number: int) -> None:
        self._on_run("POST", number, "/cancel", ok=(200, 202))

    def retry(self, job: str, number: int) -> RunRef:
        self._on_run("POST", number, "/rerun", ok=(200, 201))

        return RunRef(
            id=str(int(number)),
            url=f"https://github.com/{self.repo}/actions/runs/{int(number)}",
        )

    def start(self, job: str, ref: str, params: dict | None = None) -> RunRef:
        if not job:
            raise ProviderError(
                "GitHub Actions starts one workflow: name the file, e.g. ci.yml"
            )

        body: dict[str, Any] = {"ref": ref, "inputs": params or {}}

        if self.api == PUBLIC_API:
            body["return_run_details"] = True

        answer = rest.call(
            "POST",
            f"{self.api}/repos/{self.repo}/actions/workflows/{quote(job, safe='')}/dispatches",
            self._headers(),
            body,
        )
        number = (answer or {}).get("workflow_run_id")

        if number:
            return RunRef(
                id=str(number),
                url=answer.get("html_url")
                or f"https://github.com/{self.repo}/actions/runs/{number}",
            )

        return RunRef(
            id=f"{job}@{ref}",
            url=f"https://github.com/{self.repo}/actions/workflows/{job}",
        )
