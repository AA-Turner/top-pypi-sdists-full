"""Why a code snapshot or an output sweep held a file back, in plain words ("looks like a GitHub token, line 3"), never the value
(plan §12 D4, D14 rev 2). One list for the server's `files_withheld` alert and the SDK's `probe run check` /
`probe run allow-file` (`probe.generated.hold_reasons`). Stdlib only."""

from __future__ import annotations

from itertools import islice
from typing import Any

#: A rule's name in words. A rule missing here reads "looks like a key (<rule>)".
RULE_WORDS = {
    "anchored-secret": "a value under a key-like name",
    "paired-secret": "the secret half of a vendor key",
    "encoded-secret": "an encoded key",
    "env-default": "a default for a key-named variable",
    "cli-default": "a default for a key-named option",
    "env-pair": "a key-named variable set to a value",
    "dockerfile-env": "a key-named variable set in a Dockerfile",
    "netrc-password": "a .netrc password",
    "xml-password": "a password in XML",
    "docker-auth": "a Docker login",
    "credential-uri": "a password inside a URL",
    "bearer-token": "an Authorization bearer token",
    "basic-auth": "an Authorization password",
    "jwt": "a signed web token (JWT)",
    "aws-access-key-id": "an AWS key",
    "anthropic-api-key": "an Anthropic key",
    "probe-token": "a Probe key",
    "probe-ingest-token": "a Probe ingest key",
    "probe-run-token": "a Probe run token",
    "probe-machine-credential": "a Probe machine key",
    "openai-api-key": "an OpenAI key",
    "openai-api-key-classic": "an OpenAI key",
    "github-token": "a GitHub token",
    "github-fine-grained-pat": "a GitHub token",
    "huggingface-token": "a Hugging Face token",
    "capy-api-key": "a Capy key",
    "slack-token": "a Slack token",
    "slack-webhook": "a Slack webhook",
    "gcp-api-key": "a Google API key",
    "stripe-live-key": "a Stripe key",
    "gitlab-pat": "a GitLab token",
    "npm-token": "an npm token",
    "wandb-key": "a W&B key",
    "private-key-block": "a private key",
    "cookie-jar": "saved browser cookies",
    "credential-name-in-archive": "a key file inside an archive",
    "inspection-failed": "a file the scan could not read",
    "unreadable-archive": "an archive the scan could not open",
}

#: Every word that names what held a file: a rule, or what a hold with no rule is called (agent
#: `held_files.get_rule_names`). The server records no other word a client sends.
HOLD_RULES = frozenset(RULE_WORDS) | {"field-name", "name", "path", "scan-time", "opaque-policy"}
#: What it records in place of one.
UNKNOWN_RULE = "other"

#: The most line numbers named; more end in ", ...".
LINES_SHOWN = 5
#: The most files inside an archive named, as many as a record holds; more are counted.
MEMBERS_SHOWN = 10


def quote_name(name: str) -> str:
    """A file's name as a message shows it: in quotes it cannot close, on one line. Whoever wrote the file chose the
    name, so an agent must see where it ends and never read it as Probe's own words."""
    shown = "".join(char if char.isprintable() else char.encode("unicode_escape").decode() for char in name)
    return '"' + shown.replace('"', "") + '"'


def describe_hold(skip: dict[str, Any]) -> str:
    """One held file's reason in words: its rules and lines (an archive's: the files inside it), an unfinished scan,
    its path, the opt-in policy, or its name."""
    found_in = skip.get("found_in")
    rules = [str(rule) for rule in skip.get("rules") or ()]
    if found_in == "scan_time":
        return "the key scan ran out of time on it"
    if found_in == "policy":
        return f"is held by PROBE_ARTIFACT_OPAQUE_POLICY=block{f' ({rules[0]})' if rules else ''}"
    if found_in not in ("content", "path"):
        return "its name marks a key file"
    words = list(dict.fromkeys(RULE_WORDS.get(rule, f"a key ({rule})") for rule in rules)) or ["a key"]
    if found_in == "path":
        return f"its path looks like it holds {' or '.join(words)}"
    where = describe_where(skip)
    # A broken archive's own rule says it already.
    unread = "; not all of it was read" if skip.get("members_unread") and "unreadable-archive" not in rules else ""
    return f"looks like {' or '.join(words)}{f', {where}' if where else ''}{unread}"


def describe_where(skip: dict[str, Any]) -> str:
    """Where a held file's hits are: an archive's files inside it, else its lines; or nothing."""
    return _describe_members(skip) or _describe_lines(skip.get("lines"))


def _describe_lines(numbers: Any) -> str:
    """`line 3`, `lines 3, 9, ...`, or nothing."""
    # One past the cap tells "more" apart, and keeps a long list from costing a str() per number.
    lines = list(islice((str(n) for n in numbers or () if isinstance(n, int)), LINES_SHOWN + 1))
    shown = ", ".join(lines[:LINES_SHOWN]) + (", ..." if len(lines) > LINES_SHOWN else "")
    return f"line{'s' if len(lines) > 1 else ''} {shown}" if lines else ""


def _describe_members(skip: dict[str, Any]) -> str:
    """`in "src/a.py" line 3; "conf/.env"; and 2 more`: the files inside a held archive, or nothing."""
    members = skip.get("members")
    named = [
        f"{quote_name(member['path'])} {_describe_lines(member.get('lines'))}".rstrip()
        for member in (members[:MEMBERS_SHOWN] if isinstance(members, list) else ())
        if isinstance(member, dict) and isinstance(member.get("path"), str)
    ]
    if not named:
        return ""
    more = skip.get("members_more")
    if isinstance(more, int) and more > 0:
        named.append(f"and {more} more")
    return f"in {'; '.join(named)}"
