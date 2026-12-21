"""what every captured file passes: one read that hashes it and scans it (compressed members included) within the time budget."""

from __future__ import annotations
import hashlib
import os
import time
from dataclasses import dataclass
from typing import Any, BinaryIO
from ... import secret_gate as _secret_gate
from probe.foundation.safe_warn import safe_warn  # never raises, even under `-W error` (#6890 review, B4a)
from .unpack import ArchiveLimits, ArchiveOverLimit, _get_archive_kind, _read_archive_members

#: The largest file whose bytes a capture will upload: the credential gate's own
#: inspection limit (``secret_gate.ScanPolicy.max_bytes``, which is also the
#: server's upload ceiling). A file above it is not scanned, so its bytes never
#: leave; it is RECORDED instead (a file-path reference: path, host, sha256), the
#: same outcome as a file over ``reference_over_bytes``. Before this, such a file
#: was classified for upload and then refused by the transport or the server.
CONTENT_SCAN_MAX_BYTES = _secret_gate.ScanPolicy().max_bytes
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
FULL_SCAN_MAX_BYTES = 2 * 1024 * 1024

#: Chunks for the streamed quick scan of a big file, and how much of the previous
#: chunk each one re-reads: wider than the longest span a rule can match (a
#: private-key block, ~33K) plus a keyword's lead, so nothing is missed at a seam.
_SCAN_CHUNK = 1 << 20
_SCAN_OVERLAP = 40_000

#: A WITHHELD entry (a file left out for a credential) carries its sha256 only
#: from this size up. Below it the file is short enough that its hash could be
#: brute-forced back to a password offline, and the manifest is readable by the
#: whole team; path, mode and size still identify it.
WITHHELD_HASH_MIN_BYTES = 1024 * 1024
#: A withheld entry names at most this many lines a credential was found on (never the values, D4).
WITHHELD_LINES_MAX = 20


#: Notebooks up to this size are also read as their CODE (`_notebook_rules`).
#: The JSON of an `.ipynb` escapes every `"` inside a cell
#: (`OPENAI_API_KEY = \"...\"`), which hides a quoted literal from every rule
#: that reads quotes. Outputs (plots as base64) are what make a notebook big,
#: and parsing holds a few times the file, so there is a ceiling.
NOTEBOOK_DECODE_MAX_BYTES = 16 * 1024 * 1024


#: Decompressed bytes one archive may yield to the scan; past it the archive is
#: withheld for the scan budget (a small gzip can expand to gigabytes).
ARCHIVE_EXPAND_MAX_BYTES = 256 * 1024 * 1024
_UNREADABLE_ARCHIVE = "unreadable-archive"
#: A cookie jar holds live sessions under an innocent name; its header gives it
#: away (curl, wget, Python's `http.cookiejar`). Capture-only: not a shared rule.
_COOKIE_JAR = "cookie-jar"
_COOKIE_JAR_HEADS = (b"# Netscape HTTP Cookie File", b"# HTTP Cookie File")
_NAME_IN_ARCHIVE = "credential-name-in-archive"


def _archive_rules(
    path: str | BinaryIO, kind: str, allowed: float, spent: float, *, is_vendor_only: bool = False
) -> tuple[set[str], float, bool]:
    """``(rules, seconds spent in total, out of budget)`` for what a compressed
    archive holds: each member's NAME against the credential-name rules and its
    decompressed bytes through the same chunked scan as a big file, under the
    same time budget. An archive that breaks before its end (truncated, corrupt,
    encrypted) adds `_UNREADABLE_ARCHIVE` after the part before the break was
    scanned (``unpack``). ``is_vendor_only``: every member
    gets the vendor-shaped rules only (the output sweep, T51)."""
    rules: set[str] = set()
    started = time.monotonic()
    limits = ArchiveLimits(ARCHIVE_EXPAND_MAX_BYTES, started + max(0.0, allowed - spent))
    try:
        for member_name, stream in _read_archive_members(path, kind, limits):
            base = member_name.rsplit("/", 1)[-1]
            if _skip_reason(base) == "secret" or _in_secret_dir(member_name):
                rules.add(_NAME_IN_ARCHIVE)
            if stream is None:  # plain in the raw bytes, already scanned: its name only
                continue
            carry = b""
            codec: str | None = None
            while True:
                chunk = stream.read(_SCAN_CHUNK)
                if not chunk:
                    break
                if not carry:
                    codec = _utf16_codec(chunk)
                window = carry + chunk
                rules |= _chunk_rules(window, base, codec, is_vendor_only=is_vendor_only)
                carry = window[-_SCAN_OVERLAP:]
                limits.check_limits()
    except ArchiveOverLimit:  # a byte or time limit, or a tar header over its cap
        limits.is_over = True
    except Exception:  # noqa: BLE001 -- corrupt, truncated, encrypted: not readable
        if not limits.is_over:  # a stream ended at a limit breaks tarfile too
            rules.add(_UNREADABLE_ARCHIVE)
    return rules, spent + time.monotonic() - started, limits.is_over


def _read_for_capture(
    path: str,
    name: str,
    *,
    scan: bool,
    limit: int,
    file_budget: float = float("inf"),
    total_left: float = float("inf"),
    lines: set[int] | None = None,
) -> tuple[str, int, tuple[str, ...], float, bool]:
    """``(sha256, size, credential rules, seconds scanning, budget ran out)`` from
    ONE read, so what is scanned is exactly what was hashed. Nothing past
    ``limit`` is scanned (the file is then too large to upload at all). A file up
    to FULL_SCAN_MAX_BYTES is scanned whole; a bigger one in overlapping chunks,
    so memory stays at a few MB whatever its size (a 60 MB keyword-dense log held
    ~530 MB before), UTF-16 included (the codec is read from the first chunk and
    windows stay on even offsets). The time budgets are checked between chunks:
    past ``file_budget`` seconds on this file -- or, for a non-source file, past
    what is ``total_left`` of the snapshot's budget -- the scan stops, hashing
    goes on, and the caller withholds the file. A whole-scanned file gets
    ``file_budget`` too, as ``credential_rules``' deadline. A compressed archive
    is then opened and its members scanned too (``_archive_rules``), and a
    notebook too big to scan whole has its code cells read up to
    NOTEBOOK_DECODE_MAX_BYTES (``_notebook_rules``). ``lines`` gets the lines
    of a whole-scanned file's hits; a chunked, archived or notebook-cell hit adds none."""
    h = hashlib.sha256()
    rules: set[str] = set()
    n = 0
    spent = 0.0
    out_of_budget = False
    source = name.lower().endswith(_SOURCE_SUFFIXES)
    allowed = file_budget if source else min(file_budget, total_left)
    head = b""
    codec: str | None = None
    with open(path, "rb") as fh:
        size = os.fstat(fh.fileno()).st_size
        whole = scan and size <= FULL_SCAN_MAX_BYTES
        if scan and not whole and allowed <= 0:
            out_of_budget = True  # the snapshot's budget is spent: do not start
        small: bytearray | None = bytearray() if whole else None
        notebook: bytearray | None = (
            bytearray()
            if scan and not whole and size <= NOTEBOOK_DECODE_MAX_BYTES and name.lower().endswith(".ipynb")
            else None
        )
        carry = b""
        for chunk in iter(lambda: fh.read(_SCAN_CHUNK), b""):
            h.update(chunk)
            if n == 0:
                head = chunk[:4096]
                codec = _utf16_codec(head)
            n += len(chunk)
            if not scan or n > limit or out_of_budget:
                small = notebook = None
                continue
            if notebook is not None:
                notebook.extend(chunk)
                if len(notebook) > NOTEBOOK_DECODE_MAX_BYTES:
                    notebook = None  # grew while being read: the raw scan still covers it
            if small is not None:
                small.extend(chunk)
                if len(small) <= FULL_SCAN_MAX_BYTES:
                    continue
                # Grew past the full-scan size while being read: stream the rest.
                window, small = small, None
            else:
                window = carry + chunk
            started = time.monotonic()
            rules |= _chunk_rules(window, name, codec)
            spent += time.monotonic() - started
            carry = bytes(window[-_SCAN_OVERLAP:])
            if spent >= allowed:
                out_of_budget = True
    if small is not None and n <= limit and not out_of_budget:
        started = time.monotonic()
        try:
            rules |= set(credential_rules(
                small, name, deadline=started + file_budget, lines=lines
            ))
        except _ScanOutOfTime:
            out_of_budget = True
        spent += time.monotonic() - started
    if notebook is not None and n <= limit and not out_of_budget:
        started = time.monotonic()
        try:
            rules |= _notebook_rules(notebook, deadline=started + max(0.0, allowed - spent))
        except _ScanOutOfTime:
            out_of_budget = True
        except Exception:  # noqa: BLE001 -- fail closed, as credential_rules does
            rules.add("inspection-failed")
        spent += time.monotonic() - started
    if scan and n <= limit and head.lstrip(b"\xef\xbb\xbf \t\r\n").startswith(_COOKIE_JAR_HEADS):
        rules.add(_COOKIE_JAR)
    kind = _get_archive_kind(head) if scan and n <= limit and not out_of_budget else None
    if kind is not None:
        archive_rules, spent, out_of_budget = _archive_rules(path, kind, allowed, spent)
        rules |= archive_rules
    return h.hexdigest(), n, tuple(sorted(rules)), spent, out_of_budget and n <= limit


#: The lowest size the automatic threshold drops to. A file up to it is code-sized (almost every source file
#: is far smaller) and is always copied; when those files alone pass the upload cap, the capture is refused.
AUTO_REFERENCE_FLOOR_BYTES = 1024 * 1024


@dataclass
class _Queued:
    """One file the walk found: its entry (filled in by ``read_queued``) and its size from a stat."""

    entry: dict[str, Any]
    full: str
    rel: str
    size: int
    fixed_threshold: int | None
    is_tracked: bool
    extra: dict[str, Any]
    is_name_hold: bool = False

    def get_limit(self, threshold: int) -> int:
        """The size over which this file is recorded where it lives: its own threshold (a lockfile) or the
        picked one, at most what the scan reads; 0 when its walk-time size was already over that, so a file
        planned as a reference stays one even if it shrinks before its read."""
        limit = min(threshold if self.fixed_threshold is None else self.fixed_threshold, CONTENT_SCAN_MAX_BYTES)
        return limit if self.size <= limit else 0

    def get_reserved(self, threshold: int) -> int:
        """The bytes this file is planned to upload: its walk-time size, or 0 when planned as a reference."""
        return self.size if self.get_limit(threshold) else 0


class _ContentGate:
    """What every captured file passes before it can be classified for upload.

    A snapshot stores EXACT bytes (restore verifies each sha256), so unlike
    ``log_artifact`` it cannot redact: a file with a credential is WITHHELD. It
    stays in the manifest as ``source: "withheld"`` with its size and reason (and
    its sha256 only from WITHHELD_HASH_MIN_BYTES up), so the tree's identity does
    not depend on whether a scan ran, and it is REPORTED in ``skipped`` (reason
    ``secret``, ``found_in: content``, the rule names and line numbers). Live, before this
    existed: an untracked `.env` and a scratch file with a `probe_pat_` token
    were stored byte-identical from a git repo.

    Every upload path re-verifies the recorded sha256 on the descriptor it
    streams and pins it on the PUT, so nothing can change between this check
    and storage.

    Two passes: the walk queues each file with its size from a stat (``entry``),
    then ``read_queued`` picks the size threshold and only then reads, hashes and
    scans. ``budget`` is the bytes that could be uploaded (``max_upload_bytes``;
    None: no bound). It picks the threshold whether or not this capture uploads
    (``is_uploading``), so the same tree gives the same manifest either way; only
    an upload is refused over it. When the files under
    ``reference_over_bytes`` pass it and the caller did not choose the threshold
    (``is_threshold_chosen``), the threshold is lowered for this capture so the
    largest files are recorded where they live (T11, D7). A chosen threshold, or
    code-sized files (under AUTO_REFERENCE_FLOOR_BYTES) that pass it alone, are
    refused before any byte is read. The threshold depends on sizes and the
    budget only, never on ``scan``.

    Time is bounded too (FILE_SCAN_BUDGET_SEC for every file,
    SNAPSHOT_SCAN_BUDGET_SEC for large non-source ones): a file the scan could
    not finish in time is withheld with reason ``scan_budget``, because
    unscanned bytes are never uploaded, and the run warns about it.
    """

    def __init__(
        self,
        *,
        scan: bool = True,
        budget: int | None = None,
        reference_over_bytes: int,
        is_threshold_chosen: bool = True,
        is_uploading: bool = True,
        root: str = ".",
        allow_list: AllowList | None = None,
    ) -> None:
        self.scan = scan
        self.budget = budget
        self.reference_over_bytes = reference_over_bytes
        self.is_threshold_chosen = is_threshold_chosen
        self.is_uploading = is_uploading
        self.root = root
        #: The bytes the picked threshold leaves to upload (None: no budget) and the growth absorbed since.
        self._planned: int | None = None
        self._absorbed = 0
        self.skipped: list[dict[str, Any]] = []
        #: `.probeallow` (D14 d): a held file whose bytes match its line uploads, listed in ``allowed``.
        self.allow_list = allow_list
        self.allowed: list[dict[str, Any]] = []
        self.file_budget = _budget_seconds(FILE_SCAN_BUDGET_ENV, FILE_SCAN_BUDGET_SEC)
        self.total_budget = _budget_seconds(SNAPSHOT_SCAN_BUDGET_ENV, SNAPSHOT_SCAN_BUDGET_SEC)
        self.seconds = 0.0
        self._queued: list[_Queued] = []
        self._verdicts: CleanVerdicts | None = None

    def entry(
        self,
        full: str,
        rel: str,
        *,
        reference_over_bytes: int | None = None,
        tracked: bool = False,
        is_name_hold: bool = False,
        **extra: Any,
    ) -> dict[str, Any]:
        """Queue one regular file (a stat, no read) and return its manifest entry: ``{"path"}`` until
        ``read_queued`` fills it in. ``reference_over_bytes`` fixes this file's threshold (a lockfile);
        else the gate's applies. ``is_name_hold``: held by its name, read only because `.probeallow` names it
        (`should_read_name_hold`); its entry is emptied unless its bytes match."""
        try:
            size = os.path.getsize(full)
        except OSError:
            size = 0
        entry: dict[str, Any] = {"path": rel}
        self._queued.append(_Queued(entry, full, rel, size, reference_over_bytes, tracked, extra, is_name_hold))
        return entry

    def should_read_name_hold(self, rel: str) -> bool:
        """Does `.probeallow` name this file held by its name, so its bytes are read and maybe released?"""
        return self.allow_list is not None and self.allow_list.has_path(rel)

    def read_queued(self) -> None:
        """Pick the threshold from the queued sizes, then read every queued file into its entry. A file
        gone since the walk leaves its entry empty: the caller drops it (`ls-files` lists deleted ones too)."""
        threshold = self._pick_threshold()
        self._planned = None if self.budget is None else self._count_uploaded_bytes(threshold)
        queued, self._queued = self._queued, []
        loaded = CleanVerdicts.load() if self.scan else None
        self._verdicts = loaded if loaded is not None and loaded.path is not None else None  # off: one read a file
        try:
            for item in queued:
                try:
                    read = self._read_entry(
                        item.full,
                        item.rel,
                        reference_over_bytes=item.get_limit(threshold),
                        reserved=item.get_reserved(threshold),
                        is_tracked=item.is_tracked,
                        is_name_hold=item.is_name_hold,
                        **item.extra,
                    )
                except FileNotFoundError:
                    read = {}
                if read:
                    item.entry.update(read)
                else:
                    item.entry.clear()
        finally:
            if self._verdicts is not None:
                self._verdicts.save()  # what was scanned before a failure is not scanned again

    def _count_uploaded_bytes(self, threshold: int) -> int:
        """The queued bytes a threshold leaves to upload (withheld files count: the scan reads them)."""
        return sum(item.get_reserved(threshold) for item in self._queued)

    def _pick_threshold(self) -> int:
        """The caller's threshold when its files fit the budget. Over it, a capture that uploads raises
        SnapshotTooLarge before any read when the caller chose the threshold or the files of
        AUTO_REFERENCE_FLOOR_BYTES or less alone pass the budget; else the largest size (not under the
        floor) whose files fit. A capture that does not upload is never refused: a chosen threshold is
        kept, and when no size fits it gets the floor."""
        chosen = self.reference_over_bytes
        budget = self.budget
        if budget is None or self._count_uploaded_bytes(chosen) <= budget:
            return chosen
        if self.is_threshold_chosen or chosen <= AUTO_REFERENCE_FLOOR_BYTES:
            if not self.is_uploading:
                return chosen  # nothing will be uploaded, so nothing passes the cap: kept as passed
            raise SnapshotTooLarge(_build_over_cap_message(budget))
        floor = AUTO_REFERENCE_FLOOR_BYTES
        total = self._count_uploaded_bytes(floor)
        if total > budget and self.is_uploading:
            raise SnapshotTooLarge(
                f"{self.root}: its files of {_format_mb(floor)} MB or less alone come to {_format_mb(total)} MB, "
                f"over the {_format_mb(budget)} MB upload cap, so no code was captured (no file was read). "
                "Start from the project folder (`--cwd <project>`), or list what is not code in `.probeignore`."
            )
        threshold = floor
        sizes = sorted(
            item.size for item in self._queued
            if item.fixed_threshold is None and floor < item.size <= min(chosen, CONTENT_SCAN_MAX_BYTES)
        )
        for index, size in enumerate(sizes):
            total += size
            if total > budget:
                break
            if index + 1 == len(sizes) or sizes[index + 1] != size:  # every file of this size fits
                threshold = size
        referenced = sum(1 for item in self._queued if item.fixed_threshold is None and item.size > threshold)
        safe_warn.warn(
            f"code snapshot of {self.root}: the files up to {_format_mb(chosen)} MB would pass the "
            f"{_format_mb(budget)} MB upload cap, so the {referenced} file(s) over {_format_mb(threshold)} MB are "
            "recorded where they live (path, host, sha256) instead of copied; to choose the size yourself, "
            "`probe snapshot --reference-over-mb N` (SDK: reference_over_bytes=)",
            stacklevel=3,  # the manifest's caller of read_queued, as the growth warning
        )
        return threshold

    def _fit_growth(self, rel: str, limit: int, held: int, size: int) -> tuple[int, int]:
        """``(limit, held)`` for this file at ``size`` bytes: its limit and the bytes it now holds of the budget.
        The threshold was picked from walk-time sizes, each file holding a reservation of its own size
        (``held``), so a file that did not grow always fits. One read smaller (a rotated log) frees the
        difference, and one recorded where it lives frees all it held (#6890 review, B4b). One that grew past
        its reservation by more than the budget has left is recorded where it lives (automatic threshold: only
        that file moves, whatever the read order), or refused when the caller chose the threshold and this
        capture uploads. Which files are copied is the same with or without a scan or an upload; only the
        refusal depends on uploading. Called before the read (the size from a stat, B4c) and after it (the
        bytes hashed), so the second call settles only what changed during the read."""
        if size > limit:
            self._absorbed -= held  # over its limit: recorded where it lives, nothing uploaded
            return limit, 0
        growth = size - held
        if growth <= 0 or self._planned + self._absorbed + growth <= self.budget:
            self._absorbed += growth
            return limit, size
        if self.is_threshold_chosen:
            if self.is_uploading:
                raise SnapshotTooLarge(_build_over_cap_message(self.budget))
            return limit, held
        safe_warn.warn(
            f"code snapshot of {self.root}: {rel} grew from {held} to {size} bytes while it was captured, "
            f"past what the {_format_mb(self.budget)} MB upload cap has left, so it is recorded where it "
            "lives (path, host, sha256) instead of copied",
            stacklevel=4,  # the manifest's caller of read_queued, as the threshold warning
        )
        self._absorbed -= held
        return 0, 0

    def _read_scanned(
        self, full: str, name: str, limit: int, lines: set[int] | None = None
    ) -> tuple[str, int, tuple[str, ...], float, bool]:
        """`_read_for_capture`, skipped for content a past snapshot found clean under the same rules (T9d). A
        hash-only read looks it up. On a miss the one-read scan runs, and its verdict is kept only when the lookup
        read, the scan read and a read after the scan (an archive's members are read by path again) all hashed the
        same bytes: a file that changed meanwhile, or got a different depth of scan, is never recorded clean."""
        verdicts = self._verdicts
        sha: str | None = None
        if verdicts is not None and os.path.getsize(full) > limit:
            verdicts = None  # never scanned, so never cached: read it once
        if verdicts is not None:
            from .archive import _file_sha256

            sha, size = _file_sha256(full)
            if size <= limit and verdicts.is_clean(make_key(name, sha)):
                return sha, size, (), 0.0, False
        result = _read_for_capture(
            full,
            name,
            scan=self.scan,
            limit=limit,
            file_budget=self.file_budget,
            total_left=self.total_budget - self.seconds,
            lines=lines,
        )
        scanned_sha, scanned_size, rules, _, cut_short = result
        if verdicts is not None and scanned_size <= limit and not rules and not cut_short and scanned_sha == sha:
            if _file_sha256(full)[0] == sha:
                verdicts.add_clean(make_key(name, sha))
        return result

    def _read_entry(
        self,
        full: str,
        rel: str,
        *,
        reference_over_bytes: int,
        reserved: int,
        is_tracked: bool = False,
        is_name_hold: bool = False,
        **extra: Any,
    ) -> dict[str, Any]:
        """The manifest entry for one regular file: ``blob``, ``reference``, or
        ``withheld`` when its content holds a credential (reason ``secret``) or
        its scan ran out of time (reason ``scan_budget``). A held file whose bytes
        match its `.probeallow` line is released as it is (``allowed``); a name hold
        that does not match comes back empty (reported in ``skipped``, no entry).

        The size limit does not depend on ``scan``: which files are copied, and so
        the tree's identity, must not change with whether a scan ran."""
        limit = min(reference_over_bytes, CONTENT_SCAN_MAX_BYTES)
        held = reserved
        try:
            if self._planned is not None and limit and not self.is_threshold_chosen:
                # A file grown past what the cap has left is recorded where it lives BEFORE its scan, so it never
                # spends the snapshot's shared scan budget on bytes it will not upload (#6890 review, B4c). Never under
                # a chosen threshold: there the cap refuses the snapshot, and only on the bytes read (one that crosses
                # the threshold by then is a reference, #7092 review).
                limit, held = self._fit_growth(rel, limit, held, os.path.getsize(full))
            lines: set[int] = set()
            sha, size, rules, seconds, out_of_time = self._read_scanned(full, os.path.basename(rel), limit, lines)
        except FileNotFoundError:
            if self._planned is not None:
                self._absorbed -= held  # gone since the walk: it uploads nothing (`read_queued` drops its entry)
            raise
        self.seconds += seconds
        if self._planned is not None and limit:
            limit, held = self._fit_growth(rel, limit, held, size)
        mode = "100755" if os.access(full, os.X_OK) else "100644"
        entry: dict[str, Any] = {"path": rel, "mode": mode, "sha256": sha, "size": size, **extra}
        _classify_by_size(entry, full, reference_over_bytes=limit)
        is_held = entry["source"] == "blob" and bool(rules or out_of_time)
        if not is_held and not is_name_hold:
            return entry
        # A finding decides; a scan cut short by the clock only when none was found.
        if not is_held:
            reason = "secret"
        elif not rules:
            reason = SCAN_BUDGET_REASON
        elif set(rules) <= {"inspection-failed", _UNREADABLE_ARCHIVE}:
            reason = "uninspectable"
        else:
            reason = "secret"
        skip: dict[str, Any] = {"path": rel, "reason": reason, **({"tracked": True} if is_tracked else {})}
        if is_held and not is_name_hold:
            skip.update({
                "found_in": "content" if rules else "scan_time",
                **({"rules": list(rules)} if rules else {"seconds": round(seconds, 2)}),
                **({"lines": sorted(lines)[:WITHHELD_LINES_MAX]} if rules and lines else {}),
            })
        if self.allow_list is not None and self.allow_list.is_allowed(rel, sha):
            # D14 rev 2: an explicit allow uploads whatever fired; listed so every release shows on the run. A name
            # hold too large to copy is recorded as a reference and uploads nothing: not listed as let through.
            if entry["source"] == "blob":
                found = {k: v for k, v in skip.items() if k in ("found_in", "rules", "lines")} or {"found_in": "name"}
                self.allowed.append({"path": rel, **found, "how": ALLOWED_BY_FILE})
            return entry
        if self.allow_list is not None and self.allow_list.has_path(rel):
            skip["allowed_earlier"] = True  # its line pins other bytes: the warning says allow it again
        self.skipped.append(skip)
        if is_name_hold:
            return {}
        withheld: dict[str, Any] = {
            "path": rel, "mode": mode, "size": size, "source": "withheld", "reason": reason, **extra,
        }
        if size >= WITHHELD_HASH_MIN_BYTES:
            withheld["sha256"] = sha
        return withheld


def _format_mb(size: int) -> str:
    """A size in the unit the `--*-mb` flags take (MiB), one decimal when not whole."""
    value = size / (1024 * 1024)
    return f"{value:.0f}" if value == int(value) else f"{value:.1f}"


def _build_over_cap_message(budget: int) -> str:
    return (
        f"more than {_format_mb(budget)} MB of files would be uploaded, "
        "over the cap; raise --max-upload-mb, or lower --reference-over-mb so "
        "the large files are recorded where they live instead of copied"
    )
from probe.sdk.capture.code.code import SnapshotTooLarge, _classify_by_size, _in_secret_dir, _skip_reason  # noqa: E402 -- pieces need each other; the front door loads this one first
from probe.sdk.capture.code.scanners.source_code import (  # noqa: E402 -- pieces need each other; the front door loads this one first
    _SOURCE_SUFFIXES,
    _ScanOutOfTime,
    _chunk_rules,
    _notebook_rules,
    _utf16_codec,
    credential_rules,
)
from probe.sdk.capture.code.scanners.verdicts import CleanVerdicts, make_key  # noqa: E402 -- pieces need each other; the front door loads this one first
from probe.sdk.capture.code.allow_list import AllowList  # noqa: E402 -- pieces need each other; the front door loads this one first
