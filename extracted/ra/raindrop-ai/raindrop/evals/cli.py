"""raindrop-evals: JSON output and the same exit semantics as the JS CLI."""

from __future__ import annotations

import argparse
import asyncio
import importlib.util
import sys
import json
import os
import re
from pathlib import Path
from urllib.parse import urlsplit
from typing import Any

from .client import EvalClient, credential_endpoint
from .datasets import publish_eval_suite, read_evaluator
from .models import AgentEndpoint, Destination, EvalSuite, SuiteRunVerdict
from .runner import run_eval_suite

ENDPOINT_VARIABLE_PREFIX = "EVAL_ENDPOINT_"


def endpoint_query_url(value: str) -> str:
    """The Query API that `endpoint save` may send an auth header to.

    Raindrop's own hosts, or a loopback stack for local development.
    """
    url = credential_endpoint(value)
    parts = urlsplit(url)
    host = parts.hostname or ""
    if host not in ("localhost", "127.0.0.1", "::1") and not (
        parts.scheme == "https" and host.endswith(".raindrop.ai")
    ):
        raise ValueError(
            "endpoint save only sends the auth header to https://*.raindrop.ai "
            "or a loopback Query API"
        )
    return url


def _bare_token(value: str) -> str:
    """The token inside a header value: no surrounding whitespace, no "Bearer " prefix."""
    return re.sub(r"^Bearer\s+", "", value.strip(), flags=re.IGNORECASE).strip()


def endpoint_header_from_env(args: argparse.Namespace) -> dict[str, str] | None:
    """Read the endpoint's auth header from an environment variable named on the command line.

    The value is never typed, passed as an argument, or printed; errors name the variable only.
    """
    if args.bearer_env and (args.header_name or args.header_value_env):
        raise ValueError(
            "Use --bearer-env, or --header-name with --header-value-env, not both"
        )
    if bool(args.header_name) != bool(args.header_value_env):
        raise ValueError("--header-name and --header-value-env go together")
    variable = args.bearer_env or args.header_value_env
    if not variable:
        return None
    # Whoever runs the command picks the variable by name, so only names set aside for
    # endpoint tokens are read; any other secret in the environment stays where it is.
    if not variable.startswith(ENDPOINT_VARIABLE_PREFIX):
        raise ValueError(
            "--bearer-env and --header-value-env only read variables named "
            f"{ENDPOINT_VARIABLE_PREFIX}*, such as EVAL_ENDPOINT_TOKEN"
        )
    value = os.getenv(variable, "")
    if not value.strip():
        raise ValueError(f"Environment variable {variable} is not set")
    # The endpoint's token is its own secret: the Query key must never be sent to an agent endpoint.
    query_key = _bare_token(os.getenv("RAINDROP_QUERY_API_KEY", ""))
    if _bare_token(value) == query_key:
        raise ValueError(
            f"Environment variable {variable} holds the Raindrop Query key; "
            "use the endpoint's own token"
        )
    if args.bearer_env:
        return {"Authorization": f"Bearer {value}"}
    return {args.header_name: value}


async def _save_endpoint(
    client: EvalClient, args: argparse.Namespace
) -> dict[str, Any]:
    if args.file != "save":
        raise ValueError("Invalid command. Use --help.")
    if not args.name or not args.url:
        raise ValueError("endpoint save requires --name and --url")
    # Checked before the header's variable is read, so a refused host never causes a token read.
    endpoint_query_url(client.query_url)
    headers = endpoint_header_from_env(args)
    body: dict[str, Any] = {"name": args.name, "url": args.url}
    if args.id:
        body["id"] = args.id
    if headers:
        body["headers"] = headers
    secrets = [
        secret
        for value in (headers or {}).values()
        for token in (value, value.strip(), value.removeprefix("Bearer ").strip())
        if token
        # An error body is JSON text, where a quote or backslash in the value appears escaped.
        for secret in (token, json.dumps(token)[1:-1])
    ]

    def redact(text: str) -> str:
        for secret in secrets:
            text = text.replace(secret, "[redacted]")
        return text

    # Nothing the API or the endpoint echoes may carry the header value, or the bare token
    # inside a "Bearer <token>" value, to a terminal or a log.
    try:
        response = await client.request("PUT", "/v1/eval-endpoints", body=body)
    except Exception as error:
        raise RuntimeError(redact(str(error))) from None
    discovery_error = response.get("discoveryError")
    return {
        "id": response["id"],
        "name": response["name"],
        "url": response["url"],
        "hasCredentials": response["hasCredentials"],
        "agents": [
            {
                key: redact(agent[key]) if isinstance(agent.get(key), str) else None
                for key in ("slug", "name", "description")
            }
            for agent in response["agents"]
        ],
        "discoveryError": redact(discovery_error) if discovery_error else None,
    }


def print_verdict(verdict: SuiteRunVerdict) -> None:
    """A short human-readable verdict on stderr; stdout stays the JSON result."""
    compared = verdict.compared_to
    against = (
        f" against run {compared.run_id}"
        + (f" on {compared.branch}" if compared.branch else "")
        + (f" at {compared.commit_sha[:12]}" if compared.commit_sha else "")
        if compared
        else ""
    )
    lines = [f"Verdict: {verdict.status}{against}"]
    for check in verdict.checks:
        figure = "" if check.value is None else f" {check.value:g}"
        limit = "" if check.limit is None else f" (limit {check.limit:g})"
        note = f": {check.note}" if check.note else ""
        lines.append(
            f"  {check.result:<7} {check.evaluator or 'agent'} {check.check}"
            f"{figure}{limit}{note}"
        )
    print("\n".join(lines), file=sys.stderr)


async def _main(args: argparse.Namespace) -> int:
    client = EvalClient(
        project_id=args.project,
        query_url=args.query_url
        or os.getenv("RAINDROP_QUERY_URL", "https://query.raindrop.ai"),
    )
    if args.command == "endpoint":
        result = await _save_endpoint(client, args)
    elif args.command == "read":
        result = (await read_evaluator(client, args.file)).wire()
    else:
        path = Path(args.file).resolve()
        spec = importlib.util.spec_from_file_location("raindrop_eval_suite", path)
        if spec is None or spec.loader is None:
            raise ValueError("Expected a Python suite module")
        module = importlib.util.module_from_spec(spec)
        sys.modules[spec.name] = module
        # Match Python script imports, including imports made later by run callbacks.
        if str(path.parent) not in sys.path:
            sys.path.insert(0, str(path.parent))
        spec.loader.exec_module(module)
        suite = module.suite
        if not isinstance(suite, EvalSuite):
            raise ValueError("Module must export suite = define_eval_suite(...)")
        if args.command == "publish":
            published = await publish_eval_suite(
                client,
                suite,
            )
            result = {
                "name": published.name,
                "dataset": str(published.dataset),
                "datasetVersionId": str(published.dataset_version_id),
                "evaluators": [
                    {"slug": entry.evaluator.slug, "output": entry.evaluator.output}
                    for entry in published.evaluators
                ],
            }
        else:
            if bool(args.endpoint_id) != bool(args.agent):
                raise ValueError("--endpoint-id and --agent go together")
            run = await run_eval_suite(
                client,
                suite,
                run_id=args.run_id,
                repetitions=args.repetitions,
                destination=Destination(replay_ingest_url=args.replay_ingest_url),
                baseline=args.baseline or os.getenv("RAINDROP_BASELINE") or None,
                agent_endpoint=(
                    AgentEndpoint(endpoint_id=args.endpoint_id, agent=args.agent)
                    if args.endpoint_id
                    else None
                ),
            )
            print(json.dumps(run.wire(), ensure_ascii=False))
            if run.verdict is not None:
                print_verdict(run.verdict)
                return 0 if run.verdict.status == "passed" else 1
            return 0 if run.passed else 1
    print(json.dumps(result, ensure_ascii=False))
    return 0


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Run local agents and evaluators; save results in Raindrop.",
        epilog="run exits 0 when the run passes and 1 when it fails. When an evaluator "
        "sets criteria, Raindrop decides pass or fail and the checks are printed to "
        "stderr. Setup and API errors exit 2.",
    )
    parser.add_argument("command", choices=("publish", "run", "read", "endpoint"))
    parser.add_argument(
        "file",
        help="Suite Python file, evaluator slug, or `save` after `endpoint`",
    )
    parser.add_argument(
        "--project", default=os.getenv("RAINDROP_PROJECT_ID", "default")
    )
    parser.add_argument("--query-url")
    parser.add_argument("--replay-ingest-url")
    parser.add_argument("--run-id")
    parser.add_argument(
        "--repetitions",
        type=int,
        help="Run every row n times (1 to 20); cannot be combined with --run-id",
    )
    parser.add_argument(
        "--baseline",
        help="run: branch or commit SHA whose newest completed run the criteria compare "
        "to (default: $RAINDROP_BASELINE, else the suite's baseline)",
    )
    parser.add_argument(
        "--endpoint-id",
        help="run: saved agent endpoint that Raindrop calls for every row; needs --agent",
    )
    parser.add_argument(
        "--agent", help="run: agent slug on the --endpoint-id endpoint"
    )
    parser.add_argument("--id", help="endpoint save: update this saved endpoint")
    parser.add_argument("--name", help="endpoint save: endpoint name")
    parser.add_argument("--url", help="endpoint save: public HTTPS URL")
    parser.add_argument(
        "--bearer-env",
        help="endpoint save: environment variable (named EVAL_ENDPOINT_*) holding the "
        "endpoint's token, sent as Authorization: Bearer <value>; the value is never printed",
    )
    parser.add_argument("--header-name", help="endpoint save: auth header name")
    parser.add_argument(
        "--header-value-env",
        help="endpoint save: environment variable (named EVAL_ENDPOINT_*) holding the "
        "--header-name value",
    )
    parser.add_argument("--json", action="store_true", help="Output is always JSON")
    try:
        code = asyncio.run(_main(parser.parse_args()))
    except Exception as error:
        print(json.dumps({"error": str(error)}), file=sys.stderr)
        code = 2
    raise SystemExit(code)
