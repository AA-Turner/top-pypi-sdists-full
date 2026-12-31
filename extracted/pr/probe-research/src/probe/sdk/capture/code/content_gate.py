"""What a scan of captured bytes for keys may spend, and the names of what it finds beyond the shared rules."""

from __future__ import annotations
import os

from probe.generated.units import BYTES_PER_MIB
#: Seconds ONE file may spend in the content scan, and seconds ONE snapshot may
#: spend scanning in total. The scanner reads text dense in its keywords at
#: ~4 MB/s -- an LLM training log printing `tokens/s` on every line is exactly
#: that, and 60 MB of it took 16-20 s at `probe.init()`. Capture stays broad (D7,
#: D12: every file up to 64 MiB); the budget is a safety stop, never a size rule.
#: A file whose scan runs past its budget, or a large (> FULL_SCAN_MAX_BYTES)
#: non-source file reached after the snapshot's budget is spent, is WITHHELD
#: with reason ``scan_budget``: recorded, never uploaded unscanned. Small files
#: and source files are always scanned with every rule, past the snapshot's
#: budget too (#2000: a vendor-only pass there let generic keys up; 5,000 small
#: data files cost +6.4 s with every rule, T51). The file budget holds too:
#: a big file's clock is read between chunks, a small file's between the
#: scanner's hits (``credential_rules``' ``deadline``; one regex pass cannot be
#: interrupted, so a small file can run a little past it). Override with the
#: env vars below; ``0`` removes a budget.
FILE_SCAN_BUDGET_SEC = 3.0
SNAPSHOT_SCAN_BUDGET_SEC = 15.0
FILE_SCAN_BUDGET_ENV = "PROBE_SNAPSHOT_FILE_SCAN_BUDGET_SEC"
SNAPSHOT_SCAN_BUDGET_ENV = "PROBE_SNAPSHOT_SCAN_BUDGET_SEC"
SCAN_BUDGET_REASON = "scan_budget"
#: ``allowed[].how`` for a file released at capture by its `.probeallow` line.
ALLOWED_BY_FILE = ".probeallow"


def _budget_seconds(env: str, default: float) -> float:
    raw = os.environ.get(env, "").strip()
    try:
        value = float(raw) if raw else default
    except ValueError:
        return default
    if value != value or value < 0:  # NaN or negative: not a budget
        return default
    return float("inf") if value == 0 else value


#: Up to this size a file gets the scanner's full rule set WITH its decoding
#: layer -- base64, ``%xx`` and ``\\uXXXX`` escapes decoded and scanned again --
#: read next to each rule's keywords. Above it, the quick check (no decoding),
#: streamed in bounded chunks. Measured 2026-09-27 on 2,000 files / 35.7 MB of
#: this repo: quick 2.5 s, quick + decoding 4.0 s, un-windowed ``scan()`` 12.7 s,
#: ``secret_gate.inspect_bytes`` 31.7 s. Almost every file a repo holds is well
#: under 2 MiB, so almost every file gets the decoding pass.
FULL_SCAN_MAX_BYTES = 2 * BYTES_PER_MIB

#: Chunks for the streamed quick scan of a big file, and how much of the previous
#: chunk each one re-reads: wider than the longest span a rule can match (a
#: private-key block, ~33K) plus a keyword's lead, so nothing is missed at a seam.
_SCAN_CHUNK = BYTES_PER_MIB
_SCAN_OVERLAP = 40_000


#: Notebooks up to this size are also read as their CODE (`_notebook_rules`).
#: The JSON of an `.ipynb` escapes every `"` inside a cell
#: (`OPENAI_API_KEY = \"...\"`), which hides a quoted literal from every rule
#: that reads quotes. Outputs (plots as base64) are what make a notebook big,
#: and parsing holds a few times the file, so there is a ceiling.
NOTEBOOK_DECODE_MAX_BYTES = 16 * BYTES_PER_MIB


#: Decompressed bytes one archive may yield to the scan; past it the archive is
#: withheld for the scan budget (a small gzip can expand to gigabytes).
ARCHIVE_EXPAND_MAX_BYTES = 256 * BYTES_PER_MIB
_UNREADABLE_ARCHIVE = "unreadable-archive"
#: A cookie jar holds live sessions under an innocent name; its header gives it
#: away (curl, wget, Python's `http.cookiejar`). Capture-only: not a shared rule.
_COOKIE_JAR = "cookie-jar"
_COOKIE_JAR_HEADS = (b"# Netscape HTTP Cookie File", b"# HTTP Cookie File")
_NAME_IN_ARCHIVE = "credential-name-in-archive"
