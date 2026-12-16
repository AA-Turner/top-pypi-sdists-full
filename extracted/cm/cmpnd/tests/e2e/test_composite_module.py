"""E2E test: custom dspy.Module with multiple Predict children gets program identity."""

from __future__ import annotations

import json

import dspy
import pytest

from tests.e2e.conftest import ServerClient, TraceCapture, flush_and_wait, generated_program_id

pytestmark = pytest.mark.e2e


class TestCompositeModuleIdentity:
    def test_custom_module_trace_names_its_program(self, server_client: ServerClient, trace_capture: TraceCapture):
        """A custom Module with Predict children produces a trace that names its program."""

        class ArticleWriter(dspy.Module):
            def __init__(self):
                super().__init__()
                self.bodyWriter = dspy.Predict("headline:str -> article:str")
                self.detailWriter = dspy.Predict("headline:str, article:str -> shortSummary:str")

            def forward(self, headline: str):
                article = self.bodyWriter(headline=headline)
                summary = self.detailWriter(headline=headline, article=article.article)
                return dspy.Prediction(
                    article=article.article,
                    shortSummary=summary.shortSummary,
                    headline=headline,
                )

        writer = ArticleWriter()
        writer(headline="Giant Squid Discovered in Lake Michigan")

        flush_and_wait()

        trace_id = trace_capture.last_trace_id
        assert trace_id is not None

        # Serve folds a trace's labels and its start from separate streams, so the
        # module class can show before the program does. Wait for both.
        expected_program = generated_program_id(writer)
        data = server_client.get_trace(
            trace_id,
            ready=lambda detail: (
                detail["trace"].get("program_id") == expected_program
                and detail["trace"].get("labels", {}).get("dspy.module_class") == "ArticleWriter"
            ),
        )
        trace = data["trace"]

        assert trace["program_id"] == expected_program, "Custom module should name its program"
        assert trace["labels"]["dspy.module_class"] == "ArticleWriter"

    def test_custom_module_has_component_signatures(self, server_client: ServerClient, trace_capture: TraceCapture):
        """The trace should include component_signatures with children field info."""

        class StoryGenerator(dspy.Module):
            def __init__(self):
                super().__init__()
                self.outline = dspy.Predict("topic:str -> outline:str")
                self.writer = dspy.Predict("topic:str, outline:str -> story:str")

            def forward(self, topic: str):
                outline = self.outline(topic=topic)
                story = self.writer(topic=topic, outline=outline.outline)
                return dspy.Prediction(story=story.story)

        gen = StoryGenerator()
        gen(topic="A day in the life of a deep sea anglerfish")

        flush_and_wait()

        trace_id = trace_capture.last_trace_id
        assert trace_id is not None

        data = server_client.get_trace(
            trace_id,
            ready=lambda detail: bool(detail["trace"].get("component_signatures")),
        )
        trace = data["trace"]

        # component_signatures may come as JSON string or parsed
        components = trace.get("component_signatures")
        if isinstance(components, str):
            components = json.loads(components) if components else []

        assert len(components) == 2, f"Expected 2 components, got {components}"
        names = [c["name"] for c in components]
        assert "outline" in names
        assert "writer" in names

        # Check that fields are present
        for comp in components:
            assert len(comp["inputs"]) > 0, f"{comp['name']} should have inputs"
            assert len(comp["outputs"]) > 0, f"{comp['name']} should have outputs"
