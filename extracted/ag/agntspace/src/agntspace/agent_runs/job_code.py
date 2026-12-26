"""The code a running GitHub Actions job is executing now (2026-12-25).

Three sources, each named in the answer so nothing is passed off as something
else:

* GitHub's record of the job says which **step** is in progress.
* The workflow file **at the run's own commit** holds that step's code. It is
  shown as written, so an expression (``${{ matrix.suite }}``) stays one.
* A runner in this computer's WSL writes its **log** to its own ``_diag/pages``
  folder while the job runs. GitHub gives no log before a job ends, so for every
  other runner there is none, and the answer says why. The runner masks its
  secrets before it writes a line; the lines are redacted once more here, and
  its ``env:`` block is dropped.

Everything in this module is read-only: parsing is pure, and ``CiSource`` does
the reads (``CiSource.running_code``).
"""

from __future__ import annotations

import re
from typing import Any

MAX_LINES = 200
#: The runner writes its log in blocks of about 4 KB; this is the end of it that is read.
TAIL_BYTES = 96 * 1024

UNIT = re.compile(r"^[A-Za-z0-9_.@-]{1,200}$")  # arch:deterministic — it becomes a command argument

# arch:deterministic — runs in the runner's distribution with `python3 -I - UNIT SINCE`.
# A job writes one log of its own beside one per step: the one that begins with the
# runner's version. Links are never followed, and nothing is written.
LOG_SCRIPT = r'''
import os, stat, subprocess, sys
unit, since = sys.argv[1], int(sys.argv[2])
home = subprocess.run(["systemctl", "show", "-p", "WorkingDirectory", "--value", unit],
                      capture_output=True, text=True, timeout=8).stdout.strip()
def read(folder, name, start, size):
    fd = os.open(name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=folder)
    try:
        if not stat.S_ISREG(os.fstat(fd).st_mode):
            return b""
        total = os.fstat(fd).st_size
        os.lseek(fd, max(0, total - size) if start is None else start, os.SEEK_SET)
        return os.read(fd, size)
    finally:
        os.close(fd)
print("##READ")
try:
    folder = os.open(os.path.join(home, "_diag", "pages"), os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW) if home else None
except OSError:
    folder = None
if folder is not None:
    pages = {}
    for name in os.listdir(folder):
        record, _, number = name[:-4].rpartition("_")
        if name.endswith(".log") and record and number.isdigit():
            pages.setdefault(record, []).append((int(number), name))
    logs = []
    for files in pages.values():
        files.sort()
        try:
            info = os.stat(files[-1][1], dir_fd=folder, follow_symlinks=False)
            if info.st_mtime >= since and b"Current runner version" in read(folder, files[0][1], 0, 400):
                logs.append((info.st_mtime, files[-1][1]))
        except OSError:
            continue
    if logs:
        written, name = max(logs)
        print("##PAGE", int(written))
        sys.stdout.flush()
        sys.stdout.buffer.write(read(folder, name, None, TAIL_BYTES))
'''.replace("TAIL_BYTES", str(TAIL_BYTES))


# ── the workflow file ───────────────────────────────────────────────────


def _child(node: Any, key: str) -> Any:
    """The value node of ``key`` in a YAML mapping node, or None."""
    if getattr(node, "id", "") != "mapping":
        return None
    return next((v for k, v in node.value if k.value == key), None)


def _text(node: Any) -> str:
    return str(node.value).strip() if getattr(node, "id", "") == "scalar" else ""


_EXPRESSION = re.compile(r"\$\{\{.*?\}\}", re.S)


def _shows_as(template: str, shown: str, *, suffix: bool = False) -> int:
    """How surely GitHub shows ``template`` as ``shown``: its fixed characters, or -1 for no match.

    An expression's value is not known here, so it matches any text. ``suffix``
    allows the `` (value, …)`` GitHub adds to a matrix job's name.
    """
    fixed = _EXPRESSION.split(template)
    pattern = ".*".join(re.escape(p) for p in fixed) + (r"(?: \(.*\))?" if suffix else "")
    return sum(len(p) for p in fixed) + 1 if re.fullmatch(pattern, shown, re.S) else -1


def _best(rows: list[tuple[int, Any]]) -> Any:
    """The one row that matches best; None when nothing matches or two match equally well."""
    rows = sorted((r for r in rows if r[0] > 0), key=lambda r: -r[0])
    if not rows or (len(rows) > 1 and rows[0][0] == rows[1][0]):
        return None
    return rows[0][1]


def find_job(text: str, shown: str) -> dict | None:
    """The job GitHub shows as ``shown``: ``{"steps": node}``, or ``{"uses": path, "job": inner name}``."""
    import yaml  # noqa: PLC0415

    jobs = _child(yaml.compose(text, Loader=yaml.SafeLoader), "jobs")
    if getattr(jobs, "id", "") != "mapping":
        return None
    rows: list[tuple[int, Any]] = []
    for key, job in jobs.value:
        name = _text(_child(job, "name")) or str(key.value)
        matrix = _child(job, "strategy") is not None
        uses = _text(_child(job, "uses"))
        if uses:
            # A reusable workflow's jobs are shown as "caller / job".
            caller, slash, inner = shown.partition(" / ")
            if slash:
                rows.append((_shows_as(name, caller, suffix=matrix), {"uses": uses, "job": inner}))
        else:
            rows.append((_shows_as(name, shown, suffix=matrix), {"steps": _child(job, "steps")}))
    return _best(rows)


def find_step(text: str, steps: Any, shown: str, nth: int = 0) -> dict | None:
    """The code of the step GitHub shows as ``shown`` (its ``nth``, when several are shown alike).

    ``kind`` is ``run`` (a script) or ``uses`` (an action, given as the step's own
    YAML). ``line`` is the code's first line in the file.
    """
    if getattr(steps, "id", "") != "sequence":
        return None
    rows: list[tuple[int, dict]] = []
    for step in steps.value:
        run, uses = _child(step, "run"), _child(step, "uses")
        node = run if run is not None else uses
        command = _text(node)
        if not command:
            continue
        name = _text(_child(step, "name")) or "Run " + command.split("\n")[0].strip()
        score = _shows_as(name, shown)
        if score < 0:
            continue
        if run is not None:
            block = run.style in ("|", ">")
            found = {"kind": "run", "text": str(run.value).rstrip("\n"), "line": run.start_mark.line + (2 if block else 1)}
        else:
            lines = text.split("\n")[step.start_mark.line : max(step.end_mark.line, step.start_mark.line + 1)]
            pad = " " * step.start_mark.column
            body = [lines[0][step.start_mark.column :], *[line[len(pad) :] if line.startswith(pad) else line.strip() for line in lines[1:]]]
            found = {"kind": "uses", "text": "\n".join(body).rstrip(), "line": step.start_mark.line + 1}
        rows.append((score, found))
    best = max((r[0] for r in rows), default=0)
    alike = [found for score, found in rows if score == best]
    if len(alike) == 1:
        return alike[0]
    return alike[nth] if nth < len(alike) else None


def current_step(steps: list[dict]) -> tuple[dict | None, int]:
    """The step in progress, and how many earlier steps of the job are shown by the same name."""
    for i, step in enumerate(steps):
        if step.get("status") == "in_progress":
            return step, sum(1 for s in steps[:i] if s.get("name") == step.get("name"))
    return None, 0


# ── the runner's log ────────────────────────────────────────────────────

_STAMP = re.compile(r"^\ufeff?\d{4}-\d\d-\d\dT[\d:.]+Z ?")
_ANSI = re.compile(r"\x1b\[[0-9;?]*[ -/]*[@-~]")
#: The runner prints a script's own lines in this colour, and nothing else in its header.
_SCRIPT_COLOUR = "\x1b[36;1m"


def parse_log(raw: str, limit: int = MAX_LINES) -> dict:
    """The last command in a runner's log and what it has printed since: ``command``, ``code``, ``lines``, ``more``.

    ``more`` counts the lines printed before the ones returned. When the end that
    was read holds no command, ``code`` is empty and every line is output.
    """
    command = ""
    code: list[str] = []
    lines: list[str] = []
    header = False
    for row in raw.replace("\r\n", "\n").split("\n"):
        line = _STAMP.sub("", row)
        if line.startswith("##[group]Run "):
            command, code, lines, header = _ANSI.sub("", line[len("##[group]Run ") :]).strip(), [], [], True
            continue
        if header:
            if line.startswith("##[endgroup]"):
                header = False
            elif _SCRIPT_COLOUR in line:
                code.append(_ANSI.sub("", line).rstrip())
            continue  # its shell, inputs and environment are not output
        # A line redrawn in place keeps only what stood last.
        line = _ANSI.sub("", line.rsplit("\r", 1)[-1]).rstrip()
        if line.startswith("##[endgroup]"):
            continue
        line = re.sub(r"^##\[(?:group|debug|command)\]", "", line)
        line = re.sub(r"^##\[(error|warning|notice)\]", lambda m: f"{m.group(1)}: ", line)
        line = re.sub(r"^\[command\]", "$ ", line)
        if line or lines:
            lines.append(line)
    while lines and not lines[-1]:
        lines.pop()
    return {"command": command, "code": "\n".join(code), "lines": lines[-limit:], "more": max(0, len(lines) - limit)}


def split_read(out: str) -> tuple[int, str] | None:
    """``LOG_SCRIPT``'s answer as (written at, text), or None when the job has no log yet."""
    head, found, rest = out.partition("##PAGE ")
    if not found:
        return None
    stamp, _, text = rest.partition("\n")
    # The tail starts in the middle of a line.
    return int(stamp.strip() or 0), text.partition("\n")[2] if len(text) >= TAIL_BYTES - 4 else text


def for_model(answer: dict) -> dict:
    """The answer for the agent tool: names, code and log are written by whoever can push, so they travel enveloped."""
    from agntspace.security.prompt_guard import sanitize_for_llm  # noqa: PLC0415

    step, code, log = answer.get("step") or {}, answer.get("code") or {}, answer.get("log") or {}
    text = "\n".join(
        part for part in (
            f"Job: {' '.join(str(answer.get('job') or '').split())}",
            f"Step: {' '.join(str(step.get('name')).split())}" if step else "Step: none in progress",
            f"Code in {code.get('path')} line {code.get('line')}:\n{code.get('text')}" if code else "",
            f"Runner's own command:\n{log.get('code')}" if log.get("code") else "",
            "Last lines of its log:\n" + "\n".join(log.get("lines", [])[-60:]) if log.get("lines") else "",
        ) if part
    )
    return {
        "ok": True, "repo": answer["repo"], "job_id": answer["job_id"], "run_id": answer["run_id"],
        "status": answer["status"], "started": answer["started"], "runner": answer["runner"],
        "code_missing": answer["code_missing"], "log_missing": answer["log_missing"],
        "log_written": log.get("written"),
        "job_text": sanitize_for_llm(text, source="untrusted_repository", context="A running GitHub Actions job's code and log"),
    }
