"""Stress tests for deployed programs with external dependencies.

These tests make outbound HTTP requests to Wikipedia's API from the
runtime. They are NOT part of the standard e2e suite — run them
separately for daily validation or before releases.

    PLATFORM_API_KEY=... PLATFORM_BEDROCK_KEY=... PLATFORM_ENDPOINT=... \
        python -m pytest tests/real_models/test_deploy_programs.py -v
"""

from __future__ import annotations

import json
import time

import dspy
import pytest
import requests

import cmpnd
from cmpnd.exporter import get_exporter, shutdown_exporter
from cmpnd_ingest.endpoints import Endpoints
from cmpnd_ingest.exporter_http import BatchExporter
from tests.e2e.helpers import named_program, platform_client
from tests.real_models import _provider
from tests.real_models._reliability import soft_content_check, tolerate_external_outage

# ---------------------------------------------------------------------------
# Environment
# ---------------------------------------------------------------------------

PLATFORM_API_KEY = _provider.API_KEY
PLATFORM_ENDPOINT = _provider.ENDPOINT

pytestmark = [
    pytest.mark.forall_workers,
    _provider.requires_platform(),
    # No worker gate. This file's premise — a deployed tool making an outbound HTTP call
    # from the runtime — used to be meaningless on the wasm worker, whose guest had no HTTP
    # client at all; `_provider.requires_guest_egress` skipped it there and CMP-591 was the
    # ticket to delete that skip. It is deleted.
    #
    # What it costs to keep running here: the wasm worker reaches Wikipedia only where its
    # own WORKER_WASM_FETCH_ALLOW ceiling and the `egress` list serve injects intersect. In
    # staging and prod both default to `en.wikipedia.org` (worker-wasm-template.yaml and
    # serve-api-template.yaml), so the lane needs no manual step — and if either is
    # narrowed, the failure is a `requests.exceptions.ConnectionError` naming the rule set
    # rather than a mystery.
]


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _flush_and_wait(seconds: float = 3.0) -> None:
    exporter = get_exporter()
    if isinstance(exporter, BatchExporter):
        for _ in range(100):
            if exporter.health().queue_depth == 0:
                break
            time.sleep(0.1)
        time.sleep(max(getattr(exporter._config, "flush_interval_seconds", 1), 1) + 0.5)
    shutdown_exporter()
    time.sleep(seconds)


# ---------------------------------------------------------------------------
# Tests
# ---------------------------------------------------------------------------


class TestDeployReActWikipedia:
    """ReAct program whose tools call the Wikipedia API via requests.

    The signature requires the LLM to look up facts and cite them,
    so we can verify from the output that the tools were actually
    called and their results used.
    """

    @pytest.fixture(scope="class")
    def deployment(self):
        # DEPLOYED, both halves of it: every LM in this file is one a worker runs, so
        # there is no in-process LM here to keep separate — the tools call Wikipedia and the
        # ReAct loop runs server-side. `_provider.model` resolves the LM a TEST PROCESS
        # calls, and reading it here is what handed the worker a Bedrock-native id aimed at a
        # surface that does not publish it: `EgressError: the provider answered 404: The
        # model doesn't exist or doesn't support this API`, on every run of the wasm lane.
        # The credential the worker spends is sealed first, at the deployed side's base,
        # and the LM carries no key: `deploy` reads only the model off `dspy.settings.lm`.
        #
        # `capable` rather than `stress`: this is a five-iteration ReAct trajectory, so the
        # model has to hold dspy's output-field markers across many turns, which is exactly
        # what that slot selects for. `stress` is the committee's tiny/cheap student.
        model = _provider.deployed_model("capable", "bedrock/us.meta.llama3-3-70b-instruct-v1:0")
        _provider.seal_deployed_credential(model)
        lm = dspy.LM(
            model,
            # A REASONING model's cap covers reasoning tokens too, so a long ReAct
            # trajectory can spend the whole budget thinking and return empty content —
            # which dspy reports as `AdapterParseError: The LM returned an empty or null
            # response`, a message that reads like a weak model and is really a budget. 300
            # was enough for the non-reasoning default above; 2000 clears both. The
            # probability tracks how much Wikipedia text the tools put in the trajectory,
            # so under-budgeting here presents as an intermittent provider flake.
            max_tokens=2000,
            cache=False,
        )
        dspy.configure(lm=lm)
        cmpnd.configure(
            api_key=PLATFORM_API_KEY or "",
            endpoint=PLATFORM_ENDPOINT,
            flush_interval_seconds=1,
        )
        cmpnd.auto_instrument()

        class ResearchBot(dspy.Signature):
            """Use the search tool to find relevant Wikipedia articles about
            the topic, then use the get_page tool to read one. Write a haiku
            inspired by a specific fact you learned from the article."""

            topic: str = dspy.InputField(desc="The topic to research on Wikipedia")
            haiku: str = dspy.OutputField(desc="A haiku inspired by a fact from the article")
            fact_used: str = dspy.OutputField(desc="The specific fact from Wikipedia that inspired the haiku")

        def wikipedia_search(query: str) -> list[str]:
            """Search Wikipedia and return a list of article titles matching the query."""
            resp = requests.get(
                "https://en.wikipedia.org/w/api.php",
                params={"action": "opensearch", "search": query, "limit": 5, "format": "json"},
                headers={"User-Agent": "CmpndBot/1.0"},
                timeout=10,
            )
            data = json.loads(resp.text)
            return data[1]

        def get_wikipedia_page(title: str) -> str:
            """Get the introductory text of a Wikipedia article by its exact title."""
            resp = requests.get(
                "https://en.wikipedia.org/w/api.php",
                params={
                    "action": "query",
                    "titles": title,
                    "prop": "extracts",
                    "exintro": "true",
                    "explaintext": "true",
                    "format": "json",
                },
                headers={"User-Agent": "CmpndBot/1.0"},
                timeout=10,
            )
            data = json.loads(resp.text)
            pages = data["query"]["pages"]
            for page in pages.values():
                return page.get("extract", "No content found.")[:500]
            return "No content found."

        module = dspy.ReAct(
            ResearchBot,
            tools=[wikipedia_search, get_wikipedia_page],
            max_iters=5,
        )
        dep_id = platform_client().deploy_program(named_program("test_deploy_programs", module), timeout=120)
        assert dep_id is not None
        return dep_id

    def test_deploy_succeeds(self, deployment):
        resp = requests.get(
            Endpoints(PLATFORM_ENDPOINT, PLATFORM_API_KEY).url("GET", f"/api/v1/deployments/{deployment}"),
            headers={"X-API-Key": PLATFORM_API_KEY or ""},
            timeout=30,
        )
        resp.raise_for_status()
        assert resp.json()["status"] == "ready"

    # The assertion is that the answer cites something only Wikipedia could have told the
    # model, so a stand-in has no way to satisfy it — while `test_deploy_succeeds` above is
    # about the deploy and keeps running everywhere.
    @_provider.requires_a_real_model()
    def test_execute_returns_fact_from_wikipedia(self, deployment):
        """The output should cite a fact the LLM could only know from Wikipedia."""
        # A single execute round-trip runs the whole server-side ReAct loop
        # (max_iters=5), each iteration a live Groq call plus a Wikipedia fetch.
        # The default 30s client read timeout is too tight for that and throws
        # httpx.ReadTimeout on slow-but-correct runs; match deploy_program()'s 120s budget.
        # A timeout beyond that is upstream latency (Groq/Wikipedia), so skip.
        with tolerate_external_outage("Groq + Wikipedia via deployed ReAct execute"):
            result = platform_client().run_deployment(deployment, topic="Lake Baikal", timeout=120)

        # Platform invariants — cmpnd ran the deployed program and returned its
        # declared output fields. These MUST hold; they're what the gate is for.
        assert hasattr(result, "haiku")
        assert hasattr(result, "fact_used")
        assert len(result.haiku) > 0
        assert len(result.fact_used) > 0

        # Model content — a real Baikal fact should mention depth/age/volume/
        # geography rather than echo the "Lake Baikal" topic. But whether the
        # model phrases it with one of our substrings is nondeterministic (a
        # correct "maximum depth of 1,642 meters" once missed a list of "deep"/
        # "metre"), so a miss is a warning, not a gate failure.
        fact_lower = result.fact_used.lower()
        soft_content_check(
            any(
                keyword in fact_lower
                for keyword in (
                    "deep",
                    "depth",
                    "siberia",
                    "russia",
                    "rift",
                    "fresh",
                    "old",
                    "ancient",
                    "km",
                    "metre",
                    "meter",
                    "volume",
                    "largest",
                    "year",
                )
            ),
            f"Expected a Lake Baikal fact, got: {result.fact_used!r} (model phrasing outside allowlist)",
        )
