"""Shared committee-extraction task for the optimize e2e + stress tests.

A small, self-contained port of the optimizer-research committee task (the same
one `deploy/test-optimizer.py` runs at full scale). The dataset is a vendored
subset under ``tests/e2e/data/`` — *not* a dependency on ``notebooks/`` — so this
module is safe to import anywhere.

Why these model choices: the lift test needs a **weak student** with a low
baseline and real headroom, so a single optimization generation shows
measurable lift on a CI smoke test. Inference is on **AWS Bedrock**
(IAM/bearer-token auth, no embedded provider key): gemma-3-4b is that weak
student (baselines ~0.35 on the committee valset, GEPA lifts it to ~0.90 —
nova-micro and llama-3.1-8b baseline too high on this task to show lift), a tiny
Nova for the completion-only demo/stress tests, and llama-3.3-70b for gepa
reflection. (The e2e lane never dials these — its deterministic fake ignores the
model; only the stress twins make real calls.)

This module imports ``dspy`` (a hard e2e dependency, like the other e2e
modules) but has no *other* import-time side effects — it does not import
``tests.e2e.conftest`` and does not configure dspy on import, so importing it
never leaks the conftest's exporter monkey-patch.
"""

from __future__ import annotations

import gzip
import json
import os
import pathlib
import re
from typing import Any

import dspy

_DATA_DIR = pathlib.Path(__file__).resolve().parent / "data"

# --- models (AWS Bedrock, us-region inference profiles) ----------------------
# Bedrock authenticates with a single bearer token (a Bedrock API key), which
# litellm reads straight from api_key for a bedrock/ model — no api_base, no
# per-provider key. The former OpenRouter/Groq llama-3.2 1B/3B students are
# Legacy/EOL on Bedrock, so the slots use active substitutes. The lift-asserting
# gepa test needs a genuinely weak student: gemma-3-4b baselines ~0.35 and lifts
# to ~0.90, where nova-micro (~0.92) and llama-3.1-8b baseline too high to lift.
#
# Each is overridable by env, and the defaults below are what the nightly lane runs. The
# override exists because these ids are Bedrock-specific — the wasm worker reaches
# Bedrock's OpenAI-compatible surface, where they are `404 model_not_found` (they live on
# the native Converse surface litellm translates to), so a run against that worker, or
# against any other provider, has to be able to say so without editing this file.
#
# The DEPLOYED_ variables, because that is what every model here is for: this module's
# programs are built to be deployed and executed by a worker, so the worker's provider
# constraint is theirs. The un-prefixed `PLATFORM_*_MODEL` names configure LMs that a test
# process calls directly, and reading those here is what made a wasm-worker run also rewire
# tests that never touch a worker. `_provider` (which this module cannot import — it
# predates the stress suite's resolver and is shared with a lane that has no wasm worker)
# carries the full note.
# The task's own choice per role, BEFORE any environment override — the ids this file
# documents above. They are named separately from the resolved constants below because a
# caller running the program IN-PROCESS needs the default WITHOUT the deployed-side
# override: it resolves its own side through `tests/real_models/_provider.py` and passes one of
# these as the fallback. Reading a resolved constant as that fallback is the bug this
# split exists to prevent — the deployed override would come through the back door and
# aim an in-process litellm call at a worker's provider surface.
TINY_STUDENT_DEFAULT = "bedrock/us.amazon.nova-micro-v1:0"  # tiny/cheap; no lift assertion
STUDENT_DEFAULT = "bedrock/google.gemma-3-4b-it"  # weak-with-headroom; gepa student
REFLECTION_DEFAULT = "bedrock/us.meta.llama3-3-70b-instruct-v1:0"  # gepa reflection

# The DEPLOYED-side resolution of each role: what a program this module builds is given
# when a WORKER will run it. Every caller of these deploys.
STUDENT_1B = os.getenv("PLATFORM_DEPLOYED_STRESS_MODEL") or TINY_STUDENT_DEFAULT
STUDENT_3B = os.getenv("PLATFORM_DEPLOYED_STUDENT_MODEL") or STUDENT_DEFAULT
REFLECTION_MODEL = os.getenv("PLATFORM_DEPLOYED_REFLECTION_MODEL") or REFLECTION_DEFAULT


class ExtractCommittee(dspy.Signature):
    """Identify the specific campaign committee responsible for sending a
    political fundraising email."""

    email_body: str = dspy.InputField()
    committee: str = dspy.OutputField()


def bedrock_key() -> str | None:
    """The Bedrock API key (bearer token) used for every model — student and
    reflection alike. litellm reads it straight from ``api_key`` for a
    ``bedrock/`` model. CMPND_E2E_BEDROCK_KEY in e2e (unused — the fake ignores
    it); PLATFORM_BEDROCK_KEY (or the standard AWS_BEARER_TOKEN_BEDROCK) in stress.

    PLATFORM_LM_KEY wins when set, for the same reason the model ids are overridable: a
    run pointed at another provider needs that provider's key. `seal_provider_credential`
    seals it for a deployed program, and an in-process caller passes it to
    ``dspy.LM(api_key=…)``."""
    return (
        os.getenv("CMPND_E2E_BEDROCK_KEY")
        or os.getenv("PLATFORM_LM_KEY")
        or os.getenv("PLATFORM_BEDROCK_KEY")
        or os.getenv("AWS_BEARER_TOKEN_BEDROCK")
    )


def lm_api_base() -> str | None:
    """The base URL the provider credential is sealed at, when one applies.

    Unset by default, which suits a lane whose worker resolves a ``bedrock/`` model's
    endpoint itself. It matters on the **wasm worker**, whose broker refuses to infer a
    destination from a model name: a run there spends the credential sealed at this base
    (`seal_provider_credential`), and without one it fails on the broker's own
    "no api_base" refusal.

    ``PLATFORM_DEPLOYED_LM_API_BASE``, matching the model ids above: this base is where a
    program the WORKER runs is sent, so it must not also redirect a test's own litellm calls.
    """
    return os.getenv("PLATFORM_DEPLOYED_LM_API_BASE") or None


def seal_provider_credential() -> bool:
    """Seal the org's credential for every model this task deploys; return whether one is sealed.

    A deploy carries no key, so this is where a run puts the provider key on
    file. It seals ``bedrock_key()`` under the provider prefix of each model above, at
    ``lm_api_base()``, through ``POST /api/v1/org/credentials``, and makes it the org's
    default, as the API key ``cmpnd.configure`` was given. That key must belong to an org
    owner or carry ``credentials:write``. Every binding of a run that names no credential
    spends the default, the GEPA reflector included.

    Returns False when no provider key is configured, so a test can skip cleanly. A
    refused seal raises with serve's reason.
    """
    key = bedrock_key()
    if not key:
        return False

    from cmpnd import configuration
    from tests.e2e.helpers import seal_lm_credential

    config = configuration.require_config()
    for model in (STUDENT_1B, STUDENT_3B, REFLECTION_MODEL):
        seal_lm_credential(
            endpoint=config.endpoint,
            platform_key=config.api_key,
            model=model,
            api_key=key,
            api_base=lm_api_base(),
        )
    return True


def _load_ndjson(name: str) -> list[dict[str, Any]]:
    # Committed gzipped to keep the repo lean; decompress in memory.
    text = gzip.decompress((_DATA_DIR / name).read_bytes()).decode("utf-8")
    return [json.loads(line) for line in text.splitlines() if line.strip()]


def load_examples() -> tuple[list[Any], list[Any]]:
    """Return ``(trainset, valset)`` as lists of dspy.Example (email_body → committee)."""

    def to_examples(rows: list[dict[str, Any]]) -> list[Any]:
        return [
            dspy.Example(email_body=r["email_body"], committee=r["committee"]).with_inputs("email_body") for r in rows
        ]

    return to_examples(_load_ndjson("committee_train.ndjson.gz")), to_examples(_load_ndjson("committee_val.ndjson.gz"))


def build_program(model: str, *, lm_kwargs: dict[str, Any] | None = None) -> dspy.Module:
    """Configure dspy with the student LM and return the program.

    Puts the student model into ``dspy.settings``, where ``Client.deploy_program()`` reads it.
    Returns a ``dspy.Predict(ExtractCommittee)``.

    With no ``lm_kwargs`` the LM carries no key and no ``api_base``, which is what every
    caller that deploys wants: the run spends the credential `seal_provider_credential`
    sealed, at its base.

    **A caller that runs this program IN-PROCESS must pass its own**, because litellm in
    this process needs the key, and on a lane where the two sides differ the model id and
    the base do too. That conflation shipped once already — an in-process ``dspy.LM``
    given a deployed-side id and base failed on output-field parsing and read as a weak
    model. This parameter is where the caller says which side it is on;
    `tests/real_models/_provider.py`'s ``lm_kwargs()`` / ``model()`` are the in-process answers.
    """
    lm = dspy.LM(model, temperature=0.0, max_tokens=400, cache=False, **(lm_kwargs or {}))
    dspy.configure(lm=lm)
    return dspy.Predict(ExtractCommittee)


# --- metrics (module-level, self-contained so packaging recovers the source) -
#
# Both metrics import `string`/`dspy` *inside* the function and define their
# normalizer inline, so cmpnd.packaging recovers a fully self-contained
# metric.py (imports limited to stdlib + dspy) — no module-level helper leaks
# that the deploy-side compiler couldn't see.


def committee_feedback_metric(gold, pred, trace=None, pred_name=None, pred_trace=None):
    """gepa 5-arg feedback metric: strict exact-match (1.0/0.0) + prose feedback."""
    import string

    import dspy

    aliases = {
        "NRSC": "NATIONAL REPUBLICAN SENATORIAL COMMITTEE",
        "NRCC": "NATIONAL REPUBLICAN CONGRESSIONAL COMMITTEE",
        "DSCC": "DEMOCRATIC SENATORIAL CAMPAIGN COMMITTEE",
        "DCCC": "DEMOCRATIC CONGRESSIONAL CAMPAIGN COMMITTEE",
        "DNC": "DEMOCRATIC NATIONAL COMMITTEE",
    }
    invalid = {"", "none", "na", "n/a", "unknown", "not found", "cannot determine"}

    def norm(value):
        if value is None:
            return None
        s = value.strip()
        if s.lower() in invalid:
            return None
        cleaned = " ".join(s.upper().translate(str.maketrans("", "", string.punctuation)).split())
        return aliases.get(cleaned, cleaned) if cleaned else None

    gold_name = (getattr(gold, "committee", "") or "").strip()
    pred_value = (getattr(pred, "committee", "") or "").strip()
    g, p = norm(gold_name), norm(pred_value)
    if g is not None and g == p:
        return dspy.Prediction(score=1.0, feedback="Correct - matched %r." % gold_name)
    if not pred_value:
        fb = "No committee extracted; expected %r." % gold_name
    else:
        fb = (
            "Wrong: predicted %r, expected %r. Return ONLY the committee name from the "
            "'Paid for by' disclaimer - drop the preface, leading 'The', any address/URL." % (pred_value, gold_name)
        )
    return dspy.Prediction(score=0.0, feedback=fb)


def committee_scalar_metric(gold, pred, trace=None):
    """Demo-optimizer scalar metric: strict exact-match (1.0/0.0)."""
    import string

    aliases = {
        "NRSC": "NATIONAL REPUBLICAN SENATORIAL COMMITTEE",
        "NRCC": "NATIONAL REPUBLICAN CONGRESSIONAL COMMITTEE",
        "DSCC": "DEMOCRATIC SENATORIAL CAMPAIGN COMMITTEE",
        "DCCC": "DEMOCRATIC CONGRESSIONAL CAMPAIGN COMMITTEE",
        "DNC": "DEMOCRATIC NATIONAL COMMITTEE",
    }
    invalid = {"", "none", "na", "n/a", "unknown", "not found", "cannot determine"}

    def norm(value):
        if value is None:
            return None
        s = value.strip()
        if s.lower() in invalid:
            return None
        cleaned = " ".join(s.upper().translate(str.maketrans("", "", string.punctuation)).split())
        return aliases.get(cleaned, cleaned) if cleaned else None

    g = norm((getattr(gold, "committee", "") or "").strip())
    p = norm((getattr(pred, "committee", "") or "").strip())
    return 1.0 if g is not None and g == p else 0.0


# --- modular metrics (CMP-321 regression) ------------------------------------
#
# The deliberate INVERSE of the self-contained metrics above: the normalizer and
# its lookup tables / threshold / compiled regex live at MODULE scope — the
# normal way a metric is written. cmpnd.packaging must serialize these constants
# into metric.py and the deploy loader must run the helper + constants in scope,
# or the platform scores 0 while the local (self-contained) baseline is > 0.
# Scoring mirrors committee_scalar_metric exactly so the two are comparable.
_MODULAR_ALIASES = {
    "NRSC": "NATIONAL REPUBLICAN SENATORIAL COMMITTEE",
    "NRCC": "NATIONAL REPUBLICAN CONGRESSIONAL COMMITTEE",
    "DSCC": "DEMOCRATIC SENATORIAL CAMPAIGN COMMITTEE",
    "DCCC": "DEMOCRATIC CONGRESSIONAL CAMPAIGN COMMITTEE",
    "DNC": "DEMOCRATIC NATIONAL COMMITTEE",
}
_MODULAR_INVALID = {"", "none", "na", "n/a", "unknown", "not found", "cannot determine"}
_MODULAR_PUNCT_RE = re.compile(r"[^\w\s]")
_MODULAR_MATCH_FLOOR = 1.0  # strict: only an exact normalized match counts


def _modular_norm(value):
    """Module-level normalizer reaching module-level constants — the dependency
    shape that used to be dropped at package time."""
    if value is None:
        return None
    s = value.strip()
    if s.lower() in _MODULAR_INVALID:
        return None
    cleaned = " ".join(_MODULAR_PUNCT_RE.sub("", s.upper()).split())
    return _MODULAR_ALIASES.get(cleaned, cleaned) if cleaned else None


def committee_scalar_metric_modular(gold, pred, trace=None):
    """Scalar twin of committee_scalar_metric, but constants live at module scope."""
    g = _modular_norm(getattr(gold, "committee", "") or "")
    p = _modular_norm(getattr(pred, "committee", "") or "")
    return 1.0 if (g is not None and g == p and _MODULAR_MATCH_FLOOR <= 1.0) else 0.0


def committee_feedback_metric_modular(gold, pred, trace=None, pred_name=None, pred_trace=None):
    """gepa 5-arg feedback twin; reuses the module-level scalar + constants."""
    import dspy

    if committee_scalar_metric_modular(gold, pred, trace) >= 1.0:
        return dspy.Prediction(score=1.0, feedback="Correct.")
    return dspy.Prediction(
        score=0.0,
        feedback="Wrong - return ONLY the committee name from the 'Paid for by' disclaimer.",
    )


def score_baseline(deployed, valset) -> float:
    """Strict exact-match accuracy of a deployment over the valset through deployment runs."""
    from tests.e2e.helpers import platform_client

    client = platform_client()
    correct = 0
    for ex in valset:
        pred = client.run_deployment(deployed, email_body=ex.email_body)
        correct += 1 if committee_scalar_metric(ex, pred) >= 1.0 else 0
    return correct / len(valset) if valset else 0.0
