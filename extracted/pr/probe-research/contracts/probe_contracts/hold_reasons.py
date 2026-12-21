"""Why a code snapshot held a file back, in plain words ("looks like a GitHub token, line 3"), never the value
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
    "probe-node-credential": "a Probe node key",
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

#: The most line numbers named; more end in ", ...".
LINES_SHOWN = 5


def describe_hold(skip: dict[str, Any]) -> str:
    """One `skipped` entry's reason in words: its rules and lines, an unfinished scan, or its name."""
    found_in = skip.get("found_in")
    if found_in == "scan_time":
        return "the key scan ran out of time on it"
    if found_in != "content":
        return "its name marks a key file"
    rules = [str(rule) for rule in skip.get("rules") or ()]
    words = list(dict.fromkeys(RULE_WORDS.get(rule, f"a key ({rule})") for rule in rules)) or ["a key"]
    # One past the cap tells "more" apart, and keeps a long list from costing a str() per number.
    lines = list(islice((str(n) for n in skip.get("lines") or () if isinstance(n, int)), LINES_SHOWN + 1))
    shown = ", ".join(lines[:LINES_SHOWN]) + (", ..." if len(lines) > LINES_SHOWN else "")
    where = f", line{'s' if len(lines) > 1 else ''} {shown}" if lines else ""
    return f"looks like {' or '.join(words)}{where}"
