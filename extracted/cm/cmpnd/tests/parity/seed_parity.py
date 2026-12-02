"""Seed a single API key that authenticates against the cmpnd-serve dev
backend — for the cmpnd-serve API conformance tests in this directory.

cmpnd-serve stores SHA-256(raw_token) in api_keys.key_hash. This script:

  1. Generates a fresh `cmpnd_<48 hex>` raw token.
  2. UPSERTs an organization + user + api_key row in cmpnd_serve_test.
  3. Prints the raw token to stdout.

Run once:

    python -m tests.parity.seed_parity > /tmp/parity-key
    export CMPND_API_KEY=$(cat /tmp/parity-key)

The writes are idempotent — re-running just refreshes the credential.

Raw keys + hashes are *generated* by this script, not extracted from
existing rows; it only ever writes to the dev DB it's pointed at.

Historical note: this script once seeded two backends (Rails +
cmpnd-serve) with the same raw token so one key authenticated against
both, back when the suite was a cross-backend parity harness. Rails is
retired (last preserved at the `rails-final` git tag); only the
cmpnd-serve seeding path remains.
"""

from __future__ import annotations

import hashlib
import os
import secrets
import subprocess
import sys
import uuid

CMPND_SERVE_PG = os.environ.get(
    "PARITY_CMPND_SERVE_PG_URL",
    "postgres://cmpnd:cmpnd_dev@localhost:5432/cmpnd_serve_test",
)

ORG_ID = os.environ.get("PARITY_ORG_ID", "00000000-0000-0000-0000-000000000001")
USER_ID = os.environ.get("PARITY_USER_ID", "00000000-0000-0000-0000-000000000002")


def _psql(url: str, sql: str) -> str:
    """Run sql via psql; return stdout. Errors abort the script."""
    proc = subprocess.run(
        ["psql", url, "-v", "ON_ERROR_STOP=1", "-At", "-c", sql],
        capture_output=True,
        text=True,
        check=False,
    )
    if proc.returncode != 0:
        sys.stderr.write(f"psql failed against {url}\n")
        sys.stderr.write(f"sql: {sql}\n")
        sys.stderr.write(proc.stderr)
        raise SystemExit(2)
    return proc.stdout


def _seed_cmpnd_serve(raw: str, key_hash: str, key_prefix: str, last_four: str) -> None:
    sql = f"""
INSERT INTO organizations (id, name)
VALUES ('{ORG_ID}', 'parity-test-org')
ON CONFLICT (id) DO NOTHING;

INSERT INTO users (id, org_id, email, name, role, is_approved, is_admin)
VALUES ('{USER_ID}', '{ORG_ID}', 'parity@cmpnd.test', 'Parity', 'owner', true, true)
ON CONFLICT (id) DO NOTHING;

INSERT INTO api_keys (id, org_id, user_id, name, key_hash, key_prefix,
                      last_four, scopes, is_active)
VALUES ('{uuid.uuid4()}', '{ORG_ID}', '{USER_ID}', 'parity-key',
        '{key_hash}', '{key_prefix}', '{last_four}',
        ARRAY['traces:read','traces:write',
              'evals:read','evals:write',
              'optimizations:read','optimizations:write',
              'datasets:read','datasets:write',
              'deployments:read','deployments:write','deployments:execute'],
        true)
ON CONFLICT (key_hash) DO NOTHING;
"""
    _psql(CMPND_SERVE_PG, sql)


def main() -> int:
    raw = "cmpnd_" + secrets.token_hex(24)  # 48 hex chars
    key_hash = hashlib.sha256(raw.encode()).hexdigest()
    key_prefix = raw[:8]
    last_four = raw[-4:]

    sys.stderr.write(f"seeding parity api_key in:\n  {CMPND_SERVE_PG}\n")
    _seed_cmpnd_serve(raw, key_hash, key_prefix, last_four)
    sys.stderr.write("seeded.\n\n")
    print(raw)
    return 0


if __name__ == "__main__":
    sys.exit(main())
