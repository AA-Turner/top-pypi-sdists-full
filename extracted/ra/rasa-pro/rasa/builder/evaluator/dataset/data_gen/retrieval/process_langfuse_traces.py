r"""CLI to build a JSONL dataset from Langfuse traces.

Usage:
    python -m rasa.builder.evaluator.scripts.process_langfuse_traces \
        --trace-name <name> \
        --kind classification \
        --output-dir <dir> \
        --output-filename <file.jsonl>
"""

import argparse
import json
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Callable, Iterator, Optional

import structlog
from pydantic import BaseModel

from rasa.builder.evaluator.artifacts import JSONLArtifact
from rasa.builder.evaluator.results_export import ResultsExporter
from rasa.builder.evaluator.tasks.base import AvailableTasks

structlogger = structlog.get_logger()


class TraceQuery(BaseModel):
    query: str
    source: str = "production"
    category: Optional[str] = "general"


class LangfuseTrace(BaseModel):
    """A Langfuse trace's ID and observations, as the observations API returns them."""

    id: str
    observations: list[Any]


def fetch_traces(
    *,
    trace_name: str,
    kind: AvailableTasks,
) -> list[LangfuseTrace]:
    """Fetch Langfuse traces by name with an annotation score match.

    Returns traces named ``trace_name`` that have at least one score with
    ``name == "eval"`` and a value of ``kind`` within the last 3 days, each
    with its observations.
    """
    from rasa.builder.telemetry.langfuse_integration.langfuse_compat import langfuse

    client = langfuse.get_client()
    end_date = datetime.now(timezone.utc)
    start_date = end_date - timedelta(days=3)

    scores = _all_pages(
        lambda cursor: client.api.scores_v3.get_many_v3(
            name="eval",
            fields="subject",
            from_timestamp=start_date,
            to_timestamp=end_date,
            limit=100,
            cursor=cursor,
        )
    )
    matching_trace_ids: set[str] = set()
    for score in scores:
        trace_id = _scored_trace_id(score)
        if trace_id and score.value == kind.value:
            matching_trace_ids.add(trace_id)

    structlogger.info(
        "fetch_traces.scores_matched",
        trace_id_count=len(matching_trace_ids),
    )

    traces: list[LangfuseTrace] = []
    for trace_id in matching_trace_ids:
        try:
            observations = _fetch_observations(client, trace_id)
        except Exception as e:
            structlogger.warning(
                "fetch_traces.trace_get_failed",
                trace_id=trace_id,
                error=str(e),
            )
            continue
        if observations and observations[0].trace_name == trace_name:
            traces.append(LangfuseTrace(id=trace_id, observations=observations))

    structlogger.info(
        "fetch_traces.done",
        trace_name=trace_name,
        matched=len(traces),
    )
    return traces


def _all_pages(fetch_page: Callable[[Optional[str]], Any]) -> Iterator[Any]:
    """Yield every item of a cursor-paginated Langfuse API listing."""
    cursor = None
    while True:
        page = fetch_page(cursor)
        yield from page.data
        cursor = page.meta.cursor
        if not cursor:
            return


def _scored_trace_id(score: Any) -> Optional[str]:
    """Return the ID of the trace a score is attached to, directly or not."""
    subject = score.subject
    if subject is None:
        return None
    if subject.kind == "trace":
        return subject.id
    # Observation scores name their trace; session and experiment scores have none.
    return getattr(subject, "trace_id", None)


def _fetch_observations(client: Any, trace_id: str) -> list[Any]:
    """Return a trace's observations with their input, output and trace name."""
    return list(
        _all_pages(
            lambda cursor: client.api.observations.get_many(
                trace_id=trace_id,
                fields="core,basic,io,trace_context",
                limit=1000,
                cursor=cursor,
            )
        )
    )


def _find_observation(trace: LangfuseTrace, name: str) -> Any:
    for obs in trace.observations:
        if obs.name == name:
            return obs
    raise ValueError(f"Observation '{name}' not found in trace {trace.id}")


def _observation_input(observation: Any) -> Any:
    """Return an observation's input, parsed from the JSON string the API sends."""
    if isinstance(observation.input, str):
        return json.loads(observation.input)
    return observation.input


def _process_classifier_trace(trace: LangfuseTrace) -> TraceQuery:
    obs = _find_observation(trace, "MessageClassifier.classify")
    return TraceQuery(query=_observation_input(obs)["user_message"])


def process_trace(trace: LangfuseTrace, kind: AvailableTasks) -> TraceQuery:
    """Route a trace to the processor matching ``kind``."""
    if kind == AvailableTasks.CLASSIFICATION:
        return _process_classifier_trace(trace)
    raise ValueError(f"Unsupported trace kind: {kind}")


def build_dataset_from_traces(
    *,
    trace_name: str,
    kind: AvailableTasks,
    output_dir: Path,
    output_filename: str,
) -> None:
    """Fetch matching traces, process them, and write a JSONL dataset."""
    traces = fetch_traces(
        trace_name=trace_name,
        kind=kind,
    )
    records: list[TraceQuery] = []
    for trace in traces:
        try:
            records.append(process_trace(trace, kind))
        except (ValueError, KeyError) as e:
            structlogger.warning(
                "build_dataset_from_traces.skip_trace",
                trace_id=trace.id,
                error=str(e),
            )

    artifact = JSONLArtifact(filename=output_filename, records=records)
    ResultsExporter(output_dir=output_dir).export([artifact])

    structlogger.info(
        "build_dataset_from_traces.done",
        trace_name=trace_name,
        kind=kind,
        record_count=len(records),
        output=str(output_dir / output_filename),
    )


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--trace-name", required=True)
    # Retrieval is rejected up front: nothing here parses the native doc-search
    # span yet, so every retrieval trace would be skipped.
    parser.add_argument(
        "--kind",
        required=True,
        choices=[AvailableTasks.CLASSIFICATION.value],
    )
    parser.add_argument("--output-dir", required=True, type=Path)
    parser.add_argument("--output-filename", required=True)
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    build_dataset_from_traces(
        trace_name=args.trace_name,
        kind=AvailableTasks(args.kind),
        output_dir=args.output_dir,
        output_filename=args.output_filename,
    )


if __name__ == "__main__":
    main()
