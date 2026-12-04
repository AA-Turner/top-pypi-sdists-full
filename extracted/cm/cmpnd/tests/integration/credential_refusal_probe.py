"""Deploy through whatever ``cmpnd`` is installed, naming a provider the organization
does not have, and check that the client shows serve's refusal.

A standalone script, not a pytest module, because it runs under an interpreter that
has a *published* wheel installed and nothing of this checkout on its path:
``compat_sweep.py`` executes it once per published client, inside that client's
throwaway venv. ``test_credential_refusal.py`` runs the same file against HEAD.

**Why this exists.** The sweep's other probes drive only success paths. Serve answers
a deploy whose provider the organization does not have with ``422 no_credential``,
and that answer is in the API error envelope:
``{"error": "<message>", "error_code": "no_credential"}``. A published client that
read the answer another way would hide the message that says how to fix the deploy.
This probe is the one place a published client meets that refusal.

**What it proves.** The installed SDK sends the deploy, serve refuses it before it
creates a deployment, and the error the client raises has the status and serve's
message, which names the provider the deploy asked for.

The program is the deploy smoketest's (``cli_deploy_smoketest.py``), inline, so the
probe needs only its own file. It names its provider with ``credential_name=``, which
sends the name to serve as it stands. The CLI's ``--provider`` looks the name up on
the client first and would never reach serve's refusal.

Every API it touches exists unchanged from cmpnd 0.122.3 (the compatibility floor)
through HEAD: ``authored.prepare_stdin``, ``configuration.Config`` and
``deployment.deploy_bundle`` with ``program_name``, ``config`` and
``credential_name``. Keep it that way: an API this script needs is an API the floor
cannot rise past without a matching edit here.

Needs a serve stack with a credential service, as the review app and the hosted-worker
stack have. Reads ``CMPND_ENDPOINT`` / ``CMPND_API_KEY`` from the environment, the same
two the deploy probe uses.

    CMPND_ENDPOINT=... CMPND_API_KEY=... python credential_refusal_probe.py
"""

from __future__ import annotations

import os
import sys
import uuid

# The deploy smoketest's program, so the deploy differs from the deploy probe's only
# in the provider it names.
PROGRAM = """\
import os

import dspy

model = os.environ.get("CMPND_SMOKE_LM_MODEL", "openai/stub")
api_base = os.environ.get("CMPND_SMOKE_LM_API_BASE", "http://localhost:9292/v1")
api_key = os.environ.get("CMPND_SMOKE_LM_API_KEY")

lm = dspy.LM(model, api_key=api_key, api_base=api_base, temperature=0.0, max_tokens=64)
dspy.configure(lm=lm)
program = dspy.Predict("question -> answer")
"""

# The program the refused deploy names. The refusal creates no deployment, and a rerun
# against the same stack reuses the program.
PROGRAM_NAME = "compat-credential-refusal"

# The status serve answers a provider the organization does not have.
STATUS_NO_CREDENTIAL = "422"


def fail(message: str) -> int:
    """Report a probe failure the CI log renders as an annotation."""
    print(f"::error::credential-refusal probe: {message}", file=sys.stderr)
    return 1


def main() -> int:
    endpoint = os.environ.get("CMPND_ENDPOINT") or "http://localhost:3000"
    api_key = os.environ.get("CMPND_API_KEY")
    if not api_key:
        return fail("CMPND_API_KEY is unset — nothing to authenticate as")

    import cmpnd
    from cmpnd import authored, configuration, deployment

    installed = getattr(cmpnd, "__version__", "unknown")
    print(f"probing cmpnd {installed} against {endpoint}")

    prepared = authored.prepare_stdin(PROGRAM, api_key=api_key, endpoint=endpoint)
    provider = f"compat-probe-missing-{uuid.uuid4().hex[:12]}"
    try:
        deployed = deployment.deploy_bundle(
            prepared.bundle,
            prepared.facts,
            program_name=PROGRAM_NAME,
            config=configuration.Config(api_key=api_key, endpoint=endpoint),
            credential_name=provider,
        )
    except RuntimeError as exc:
        shown = str(exc)
    else:
        return fail(
            f"serve accepted deployment {getattr(deployed, 'deployment_id', deployed)} naming provider "
            f"{provider}, which the organization does not have"
        )

    print(f"the client raised: {shown}")
    if STATUS_NO_CREDENTIAL not in shown:
        return fail(f"the error does not name HTTP {STATUS_NO_CREDENTIAL}: {shown}")
    if provider not in shown:
        return fail(f"the error does not show serve's message, which names provider {provider}: {shown}")

    print(f"cmpnd {installed} shows serve's no_credential refusal")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
