"""Outlook COM client — PowerShell subprocess bridge.

Mirrors the onenote-import COM bridge architecture. Modern Microsoft 365
Office exposes its COM interface via coclasses whose IDispatch fails the
type-info introspection pywin32 relies on; PowerShell's .NET COM interop
handles them correctly. So we shell out to ``powershell`` for the COM calls.
No pywin32 dependency. PowerShell ships with every supported Windows.

Outlook desktop aggregates ALL the user's signed-in accounts (work M365 +
personal Outlook.com) under one MAPI namespace, so a single bridge reaches
every mailbox for free — no per-account OAuth, no Azure app registration.
This is exactly why the COM track was chosen over Microsoft Graph for the
many-accounts case.

Windows-only. On other platforms, ``connect()`` raises early.

The PowerShell scripts emit ``ConvertTo-Json`` with UTF-8-no-BOM output so
international subjects/bodies survive the stdout pipe. Windows PowerShell 5.1
``ConvertTo-Json`` unwraps single-element arrays to a scalar object, so the
pure parsers below tolerate BOTH a JSON list and a single JSON object.
"""

from __future__ import annotations

import json
import logging
import subprocess
import sys
from dataclasses import dataclass

log = logging.getLogger(__name__)

# COM ProgID + MAPI constants. Deterministic infrastructure — these mirror
# the Outlook COM type library, not tunable strategy.
_OUTLOOK_PROGID = "Outlook.Application"  # arch:deterministic — Outlook COM ProgID
_OL_FOLDER_INBOX = 6  # arch:deterministic — olDefaultFolders.olFolderInbox
_OL_MAIL_CLASS = 43  # arch:deterministic — OlObjectClass.olMail
_OL_MAILITEM_TYPE = 0  # arch:deterministic — OlItemType.olMailItem (DefaultItemType)
# PR_INTERNET_MESSAGE_ID — stable, globally-unique email identifier.
_PR_INTERNET_MESSAGE_ID = (
    "http://schemas.microsoft.com/mapi/proptag/0x1035001F"  # arch:deterministic — MAPI proptag
)
# DASL category property (the "Keywords" schema name maps to Outlook Categories).
_DASL_KEYWORDS = (
    "urn:schemas-microsoft-com:office:office#Keywords"  # arch:deterministic — DASL Keywords
)

# Registry roots for CLASSIC Outlook MAPI profiles (newest Office first).
# 16.0 = Office 2016/2019/2021/365; 15.0 = 2013. Read-only pre-flight only.
_OFFICE_OUTLOOK_KEYS = (  # arch:deterministic — Office MAPI profile registry roots
    r"Software\Microsoft\Office\16.0\Outlook",
    r"Software\Microsoft\Office\15.0\Outlook",
)
# Each account is a subkey under this GUID container inside a profile; counting
# its subkeys gives the configured-account count for that profile.
_MAPI_ACCOUNT_GUID = (
    "9375CFF0413111d3B88A00104B2A6676"  # arch:deterministic — MAPI account container key
)

# PowerShell subprocess timeout (seconds). A category search recurses every
# folder of every store; on a large mailbox that can take a while. The
# importer runs this off the event loop so a slow search doesn't block the
# server, but a hard cap prevents a wedged COM call hanging the worker.
_PS_TIMEOUT = 180
_PS_PROBE_TIMEOUT = 15


class OutlookCOMError(Exception):
    """Raised when the PowerShell bridge can't complete an Outlook call."""


@dataclass
class EmailRef:
    """Lightweight metadata for one email — the list/probe shape.

    The full body is fetched separately via ``get_email(entry_id, store_id)``
    so the importer can show a total count + per-email progress before
    paying the body-fetch cost (mirrors OneNote's list-then-fetch).
    """

    entry_id: str
    store_id: str
    subject: str
    sender: str
    received: str
    message_id: str = ""
    categories: str = ""
    folder: str = ""
    snippet: str = ""

    @property
    def uid(self) -> str:
        """Stable per-email key: prefer Message-ID, fall back to EntryID."""
        return self.message_id or self.entry_id


class OutlookCOMClient:
    """Thin wrapper over a PowerShell-based Outlook COM bridge.

        client = OutlookCOMClient()
        client.connect()                          # raises if Outlook missing
        refs = client.list_categorized("AgntSpace")
        raw = client.get_email(ref.entry_id, ref.store_id)
        client.close()
    """

    def __init__(self) -> None:
        self._connected = False

    def connect(self) -> None:
        """Verify PowerShell + Outlook COM + MAPI namespace are all available."""
        if sys.platform != "win32":
            raise OutlookCOMError(
                f"Outlook COM is Windows-only. This platform is {sys.platform!r}."
            )
        # Read-only registry pre-flight BEFORE touching COM. Cold-starting
        # Classic Outlook via `New-Object Outlook.Application` against an empty
        # default MAPI profile pops Outlook's blocking "Add Account" wizard —
        # a GUI modal the user must dismiss, with no value. Detect "no usable
        # Classic profile" from the registry (no COM, no dialog) and fail fast
        # with an actionable message. This is the common case for users whose
        # mail lives in "New Outlook" (the Store app) or Outlook-on-the-web,
        # neither of which exposes a COM/MAPI surface.
        ok, detail = evaluate_classic_profiles(_read_classic_profiles())
        if not ok:
            raise OutlookCOMError(
                f"Cannot import from Outlook: {detail}. This plugin drives "
                "CLASSIC Outlook via COM; it cannot reach 'New Outlook' (the "
                "Store app) or Outlook-on-the-web, which have no COM/MAPI "
                "surface. Open Classic Outlook and add at least one account, "
                "or use an IMAP / Microsoft Graph ingestion path instead. "
                "(No COM object was created, so no Outlook dialog was shown.)"
            )
        probe = (
            f"$outlook = New-Object -ComObject {_OUTLOOK_PROGID}; "
            "$ns = $outlook.GetNamespace('MAPI'); "
            "Write-Output $outlook.GetType().Name"
        )
        result = _run_powershell(probe, timeout=_PS_PROBE_TIMEOUT)
        type_name = result.strip()
        if "Application" not in type_name:
            raise OutlookCOMError(
                "Outlook.Application COM probe returned unexpected type: "
                f"{type_name!r}. Is the Outlook desktop app installed and "
                "signed in? (Outlook on the web / new-Outlook UWP does not "
                "expose COM.)"
            )
        log.info("outlook-import: connected via PowerShell (%s)", type_name)
        self._connected = True

    def close(self) -> None:
        self._connected = False

    def __enter__(self) -> OutlookCOMClient:
        self.connect()
        return self

    def __exit__(self, exc_type: object, exc: object, tb: object) -> None:
        self.close()

    # ── category-tagged enumeration (primary import mode) ─────────────

    def list_categorized(self, category: str) -> list[EmailRef]:
        """Find every mail item tagged with ``category`` across all stores.

        Recurses every store's folder tree, restricting each mail folder on
        the DASL Keywords property with a ``LIKE '%category%'`` filter. The
        LIKE can false-positive on a category whose name CONTAINS the target;
        callers re-check exact membership with
        ``converter.is_category_match``.
        """
        if not self._connected:
            raise OutlookCOMError("Not connected. Call connect() first.")
        if not category.strip():
            raise OutlookCOMError("category must be non-empty")
        out = _run_powershell(
            _categorized_script(category), timeout=_PS_TIMEOUT
        )
        return parse_categorized_list(out)

    # ── recent inbox (pick mode probe) ────────────────────────────────

    def list_recent(self, *, limit: int = 25) -> list[EmailRef]:
        """Most-recent emails from the default account's Inbox (newest first).

        Phase 1 scopes to the default store's Inbox; multi-account recent
        listing is a Phase-2 enhancement. The category mode already spans all
        stores, so the pick-mode probe being default-inbox-only is an
        acceptable starting limitation.
        """
        if not self._connected:
            raise OutlookCOMError("Not connected. Call connect() first.")
        limit = max(1, min(200, int(limit)))
        out = _run_powershell(_recent_script(limit), timeout=_PS_TIMEOUT)
        return parse_categorized_list(out)

    # ── single email fetch (full body) ────────────────────────────────

    def get_email(self, entry_id: str, store_id: str = "") -> dict:
        """Fetch one email's full content by EntryID (+ optional StoreID).

        Returns a dict consumed by ``converter.convert_email``:
        ``{entry_id, subject, sender, sender_email, to, cc, received,
        html_body, plain_body, message_id, categories}``.
        """
        if not self._connected:
            raise OutlookCOMError("Not connected. Call connect() first.")
        if not entry_id.strip():
            raise OutlookCOMError("entry_id must be non-empty")
        out = _run_powershell(
            _get_email_script(entry_id, store_id), timeout=_PS_TIMEOUT
        )
        parsed = parse_email(out)
        if parsed is None:
            raise OutlookCOMError(
                f"get_email returned no parseable item for entry_id={entry_id!r}"
            )
        return parsed


# ── PowerShell script builders ───────────────────────────────────────


def _ps_escape(s: str) -> str:
    """Escape for embedding inside PowerShell single quotes (only '' needs it)."""
    return s.replace("'", "''")


def _categorized_script(category: str) -> str:
    cat = _ps_escape(category)
    # Build the DASL @SQL filter at runtime in PS so the quoting is robust.
    return (
        "$ErrorActionPreference = 'Stop'; "
        f"$outlook = New-Object -ComObject {_OUTLOOK_PROGID}; "
        "$ns = $outlook.GetNamespace('MAPI'); "
        f"$cat = '{cat}'; "
        f"$filter = '@SQL=' + [char]34 + '{_DASL_KEYWORDS}' + [char]34 + "
        "\" like '%\" + $cat + \"%'\"; "
        "$results = New-Object System.Collections.ArrayList; "
        "$skip = @('Calendar','Contacts','Tasks','Notes','Journal','Outbox',"
        "'Deleted Items','Junk Email','Sync Issues','Conflicts','Local Failures',"
        "'Server Failures','RSS Feeds','Conversation History',"
        "'Conversation Action Settings','Quick Step Settings'); "
        "function Walk($folder) { "
        "  try { "
        "    if (($skip -notcontains $folder.Name) -and ($folder.DefaultItemType -eq "
        f"{_OL_MAILITEM_TYPE})) {{ "
        "      try { "
        "        $items = $folder.Items.Restrict($filter); "
        "        foreach ($item in $items) { "
        "          try { "
        f"            if ($item.Class -ne {_OL_MAIL_CLASS}) {{ continue }} "
        "            $msgId = ''; "
        f"            try {{ $msgId = $item.PropertyAccessor.GetProperty('{_PR_INTERNET_MESSAGE_ID}') }} catch {{}} "
        "            $rcv = ''; "
        "            try { $rcv = $item.ReceivedTime.ToString('o') } catch {} "
        "            $null = $results.Add([PSCustomObject]@{ "
        "              entry_id = $item.EntryID; "
        "              store_id = $folder.StoreID; "
        "              subject = $item.Subject; "
        "              sender = $item.SenderName; "
        "              received = $rcv; "
        "              message_id = $msgId; "
        "              categories = $item.Categories; "
        "              folder = $folder.Name }); "
        "          } catch {} "
        "        } "
        "      } catch {} "
        "    } "
        "  } catch {} "
        "  foreach ($sub in $folder.Folders) { Walk $sub } "
        "} "
        "foreach ($store in $ns.Stores) { try { Walk $store.GetRootFolder() } catch {} } "
        "[System.Console]::OutputEncoding = [System.Text.UTF8Encoding]::new($false); "
        "[System.Console]::Out.Write((ConvertTo-Json @($results) -Depth 4 -Compress))"
    )


def _recent_script(limit: int) -> str:
    return (
        "$ErrorActionPreference = 'Stop'; "
        f"$outlook = New-Object -ComObject {_OUTLOOK_PROGID}; "
        "$ns = $outlook.GetNamespace('MAPI'); "
        f"$inbox = $ns.GetDefaultFolder({_OL_FOLDER_INBOX}); "
        "$items = $inbox.Items; "
        "$items.Sort('[ReceivedTime]', $true); "
        "$results = New-Object System.Collections.ArrayList; "
        "$count = 0; "
        "foreach ($item in $items) { "
        f"  if ($count -ge {int(limit)}) {{ break }} "
        "  try { "
        f"    if ($item.Class -ne {_OL_MAIL_CLASS}) {{ continue }} "
        "    $rcv = ''; try { $rcv = $item.ReceivedTime.ToString('o') } catch {} "
        "    $snip = ''; "
        "    try { if ($item.Body) { $snip = $item.Body.Substring(0, [Math]::Min(200, $item.Body.Length)) } } catch {} "
        "    $msgId = ''; "
        f"    try {{ $msgId = $item.PropertyAccessor.GetProperty('{_PR_INTERNET_MESSAGE_ID}') }} catch {{}} "
        "    $null = $results.Add([PSCustomObject]@{ "
        "      entry_id = $item.EntryID; "
        "      store_id = $inbox.StoreID; "
        "      subject = $item.Subject; "
        "      sender = $item.SenderName; "
        "      received = $rcv; "
        "      message_id = $msgId; "
        "      categories = $item.Categories; "
        "      folder = $inbox.Name; "
        "      snippet = $snip }); "
        "    $count++; "
        "  } catch {} "
        "} "
        "[System.Console]::OutputEncoding = [System.Text.UTF8Encoding]::new($false); "
        "[System.Console]::Out.Write((ConvertTo-Json @($results) -Depth 4 -Compress))"
    )


def _get_email_script(entry_id: str, store_id: str) -> str:
    eid = _ps_escape(entry_id)
    if store_id.strip():
        get_item = f"$ns.GetItemFromID('{eid}', '{_ps_escape(store_id)}')"
    else:
        get_item = f"$ns.GetItemFromID('{eid}')"
    return (
        "$ErrorActionPreference = 'Stop'; "
        f"$outlook = New-Object -ComObject {_OUTLOOK_PROGID}; "
        "$ns = $outlook.GetNamespace('MAPI'); "
        f"$item = {get_item}; "
        "$msgId = ''; "
        f"try {{ $msgId = $item.PropertyAccessor.GetProperty('{_PR_INTERNET_MESSAGE_ID}') }} catch {{}} "
        "$rcv = ''; try { $rcv = $item.ReceivedTime.ToString('o') } catch {} "
        "$obj = [PSCustomObject]@{ "
        "  entry_id = $item.EntryID; "
        "  subject = $item.Subject; "
        "  sender = $item.SenderName; "
        "  sender_email = $item.SenderEmailAddress; "
        "  to = $item.To; "
        "  cc = $item.CC; "
        "  received = $rcv; "
        "  html_body = $item.HTMLBody; "
        "  plain_body = $item.Body; "
        "  message_id = $msgId; "
        "  categories = $item.Categories }; "
        "[System.Console]::OutputEncoding = [System.Text.UTF8Encoding]::new($false); "
        "[System.Console]::Out.Write((ConvertTo-Json $obj -Depth 4 -Compress))"
    )


# ── Classic-profile pre-flight (registry, read-only, no COM) ─────────


def evaluate_classic_profiles(profiles: dict[str, int]) -> tuple[bool, str]:
    """Pure verdict from a ``{profile_name: account_count}`` map. No I/O.

    Returns ``(has_usable_profile, human_detail)``. A profile is "usable" iff
    it carries ≥1 configured account — an existing-but-empty profile is the
    exact state that pops Classic Outlook's "Add Account" wizard.
    """
    if not profiles:
        return (False, "no Classic Outlook MAPI profiles are configured")
    with_accounts = {name: n for name, n in profiles.items() if n > 0}
    if not with_accounts:
        names = ", ".join(sorted(profiles)) or "(none)"
        return (
            False,
            f"Classic Outlook profile(s) exist but have 0 accounts: {names}",
        )
    detail = ", ".join(f"{name} ({n})" for name, n in sorted(with_accounts.items()))
    return (True, f"Classic Outlook profile(s) with accounts: {detail}")


def _read_classic_profiles() -> dict[str, int]:
    """Read ``{profile_name: account_count}`` from the Windows registry.

    Read-only, never instantiates COM, never raises — returns ``{}`` on any
    failure (non-Windows, ``winreg`` unavailable, missing keys). Merges across
    Office versions, keeping the max account count seen per profile name.
    """
    if sys.platform != "win32":
        return {}
    try:
        import winreg  # noqa: PLC0415 — Windows-only stdlib, imported lazily
    except ImportError:
        return {}

    counts: dict[str, int] = {}
    for outlook_key in _OFFICE_OUTLOOK_KEYS:
        try:
            profiles_key = winreg.OpenKey(
                winreg.HKEY_CURRENT_USER, outlook_key + r"\Profiles"
            )
        except OSError:
            continue
        try:
            i = 0
            while True:
                try:
                    prof_name = winreg.EnumKey(profiles_key, i)
                except OSError:
                    break
                i += 1
                acct_path = (
                    f"{outlook_key}\\Profiles\\{prof_name}\\{_MAPI_ACCOUNT_GUID}"
                )
                n = 0
                try:
                    acct_key = winreg.OpenKey(winreg.HKEY_CURRENT_USER, acct_path)
                    try:
                        n = winreg.QueryInfoKey(acct_key)[0]  # subkey count = accounts
                    finally:
                        acct_key.Close()
                except OSError:
                    n = 0
                counts[prof_name] = max(counts.get(prof_name, 0), n)
        finally:
            profiles_key.Close()
    return counts


# ── PowerShell bridge ────────────────────────────────────────────────


def _run_powershell(script: str, *, timeout: int) -> str:
    """Run a PowerShell script and return its stdout as UTF-8 text.

    Raises OutlookCOMError on non-zero exit, timeout, or missing PowerShell.
    ``-NoProfile`` skips the user's PS profile for speed + determinism;
    ``-ExecutionPolicy Bypass`` handles locked-down default policies.
    """
    try:
        result = subprocess.run(
            [
                "powershell", "-NoProfile", "-NonInteractive",
                "-ExecutionPolicy", "Bypass",
                "-Command", script,
            ],
            capture_output=True,
            timeout=timeout,
            # CREATE_NO_WINDOW prevents a console window flashing per call.
            creationflags=0x08000000 if sys.platform == "win32" else 0,
        )
    except subprocess.TimeoutExpired as exc:
        raise OutlookCOMError(f"PowerShell call timed out after {timeout}s") from exc
    except FileNotFoundError as exc:
        raise OutlookCOMError(
            "powershell.exe not found on PATH. PowerShell ships with Windows; "
            "a missing install is unusual."
        ) from exc

    stdout = result.stdout.decode("utf-8", errors="replace")
    stderr = result.stderr.decode("utf-8", errors="replace")

    if result.returncode != 0:
        err = stderr.strip() or "(no stderr)"
        raise OutlookCOMError(f"PowerShell exited {result.returncode}: {err}")
    if not stdout.strip() and stderr.strip():
        raise OutlookCOMError(f"PowerShell returned no output; stderr: {stderr.strip()}")
    return stdout


# ── pure parsers (unit-testable without COM) ─────────────────────────


def _coerce_rows(raw: str) -> list[dict]:
    """Parse PowerShell ConvertTo-Json output into a list of dicts.

    Tolerates Windows PowerShell 5.1's quirk of unwrapping a single-element
    array to a scalar object, and an empty result rendering as ``""`` / null.
    """
    text = (raw or "").strip()
    if not text:
        return []
    try:
        data = json.loads(text)
    except json.JSONDecodeError:
        return []
    if data is None:
        return []
    if isinstance(data, dict):
        # Could be {"items": [...]} OR a single unwrapped row.
        if "items" in data and isinstance(data["items"], list):
            return [r for r in data["items"] if isinstance(r, dict)]
        return [data]
    if isinstance(data, list):
        return [r for r in data if isinstance(r, dict)]
    return []


def parse_categorized_list(raw: str) -> list[EmailRef]:
    """Parse the categorized/recent enumeration JSON into ``EmailRef``s.

    Pure function — testable with fixture JSON.
    """
    refs: list[EmailRef] = []
    for row in _coerce_rows(raw):
        entry_id = str(row.get("entry_id") or "").strip()
        if not entry_id:
            continue
        refs.append(
            EmailRef(
                entry_id=entry_id,
                store_id=str(row.get("store_id") or ""),
                subject=str(row.get("subject") or ""),
                sender=str(row.get("sender") or ""),
                received=str(row.get("received") or ""),
                message_id=str(row.get("message_id") or ""),
                categories=str(row.get("categories") or ""),
                folder=str(row.get("folder") or ""),
                snippet=str(row.get("snippet") or ""),
            )
        )
    return refs


def parse_email(raw: str) -> dict | None:
    """Parse the single-email JSON into a dict for ``convert_email``.

    Returns None when the output has no parseable object.
    """
    rows = _coerce_rows(raw)
    if not rows:
        return None
    row = rows[0]
    return {
        "entry_id": str(row.get("entry_id") or ""),
        "subject": str(row.get("subject") or ""),
        "sender": str(row.get("sender") or ""),
        "sender_email": str(row.get("sender_email") or ""),
        "to": str(row.get("to") or ""),
        "cc": str(row.get("cc") or ""),
        "received": str(row.get("received") or ""),
        "html_body": str(row.get("html_body") or ""),
        "plain_body": str(row.get("plain_body") or ""),
        "message_id": str(row.get("message_id") or ""),
        "categories": str(row.get("categories") or ""),
    }
