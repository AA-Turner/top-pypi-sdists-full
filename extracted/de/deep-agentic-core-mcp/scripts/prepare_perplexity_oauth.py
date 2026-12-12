"""Prepare private Perplexity OAuth credentials without modifying a deployment.

The output directory must be new and outside this repository. Only the digest
registration belongs in the server environment; client secrets stay private.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import secrets
from pathlib import Path

CLIENT_ID = "deepagentlabs-perplexity"
CALLBACKS = [
    "https://www.perplexity.ai/rest/connections/oauth_callback",
    "https://enterprise.perplexity.ai/rest/connections/oauth_callback",
]


def prepare(output: Path) -> None:
    output = output.resolve()
    if output.is_relative_to(Path(__file__).resolve().parents[1]):
        raise ValueError("Credential output must be outside the source repository")
    output.mkdir(mode=0o700, parents=True, exist_ok=False)
    secret = secrets.token_urlsafe(48)
    documents = {
        "client.json": {"client_id": CLIENT_ID, "client_secret": secret},
        "registration.json": {
            CLIENT_ID: {
                "name": "Perplexity",
                "redirect_uris": CALLBACKS,
                "client_secret_sha256": hashlib.sha256(secret.encode()).hexdigest(),
            }
        },
    }
    for name, document in documents.items():
        fd = os.open(output / name, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(fd, "w") as stream:
            stream.write(json.dumps(document, indent=2) + "\n")
    print("Prepared private client.json and hash-only registration.json.")
    print("Merge registration.json into DEEP_AGENTIC_CORE_MCP_OAUTH_ADDITIONAL_CLIENTS.")
    print("Configure the client ID and secret in Perplexity's secure OAuth settings.")
    print("No deployment or Perplexity account has been changed.")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    try:
        prepare(args.output)
    except (ValueError, FileExistsError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
