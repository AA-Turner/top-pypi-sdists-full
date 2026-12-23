"""Manual public-API latency fixture; use a freshly built python-release wheel.

The separate Rust server generates identical payloads/pacing for both bindings.
No timing thresholds run in CI and no production getter deadline is changed.
"""

import argparse
import asyncio
import hashlib
import json
import math
import platform
import time
import urllib.request
from pathlib import Path

import statsig_python_core
from statsig_python_core import (
    DynamicConfigEvaluationOptions,
    Statsig,
    StatsigOptions,
    StatsigUser,
)


def blob_requests(origin):
    with urllib.request.urlopen(f"{origin}/__requests", timeout=30) as response:
        return json.load(response)


def distribution(values):
    values = sorted(values)
    if not values:
        return None
    return {
        "p50": values[math.ceil(len(values) * 0.50) - 1],
        "p95": values[math.ceil(len(values) * 0.95) - 1],
        "max": values[-1],
    }


async def sample(row, expected):
    origin = row["origin"]
    before = blob_requests(origin)
    sdk = Statsig("secret-lazy-python-latency", StatsigOptions(
        specs_url=f"{origin}/v2/download_config_specs",
        id_lists_url=f"{origin}/v1/get_id_lists",
        log_event_url=f"{origin}/v1/log_event",
        enable_lazy_load_dc_to_lazy_load=True,
        disable_all_logging=True,
        disable_remote_telemetry=True,
        disable_country_lookup=True,
        disable_disk_access=True,
        prefer_http2=False,
    ))
    try:
        assert sdk.initialize().wait(30), "initialization timed out"
        assert blob_requests(origin) == before, "initialization downloaded the lazy value"
        user = StatsigUser("latency-fixture")
        options = DynamicConfigEvaluationOptions(disable_exposure_logging=True)
        failure = None
        cold_ms = None
        warm_ms = None
        valid = False

        # Time through await completion, including native -> Python conversion,
        # GIL acquisition and asyncio delivery. Setup and equality checks are excluded.
        started = time.perf_counter_ns()
        try:
            result = await asyncio.wait_for(
                sdk.get_dynamic_config_async(user, "lazy_config", options), 30
            )
            cold_ms = (time.perf_counter_ns() - started) / 1_000_000
            valid = "Unavailable" not in result.details.reason and result.value == expected
            if valid:
                warm_started = time.perf_counter_ns()
                warm = await asyncio.wait_for(
                    sdk.get_dynamic_config_async(user, "lazy_config", options), 30
                )
                warm_ms = (time.perf_counter_ns() - warm_started) / 1_000_000
                assert "Unavailable" not in warm.details.reason
                assert warm.value == expected
            else:
                failure = f"invalid result: {result.details.reason}"
        except TimeoutError:
            if cold_ms is None:
                cold_ms = (time.perf_counter_ns() - started) / 1_000_000
            failure = "30s benchmark watchdog"
            valid = False
        return {
            "cold_ms": cold_ms, "warm_ms": warm_ms, "valid": valid,
            "failure": failure, "blob_requests": blob_requests(origin) - before,
        }
    finally:
        assert sdk.shutdown().wait(30), "shutdown timed out"


async def benchmark(args):
    manifest = json.loads(args.manifest.read_text())
    rows = []
    for fixture in manifest["rows"]:
        body = Path(fixture["expected_json"]).read_bytes()
        assert len(body) == fixture["decoded_bytes"]
        assert hashlib.sha256(body).hexdigest() == fixture["sha256"]
        expected = json.loads(body)
        warmup = await sample(fixture, expected)
        assert warmup["valid"] and warmup["blob_requests"] == 1, warmup
        samples = [await sample(fixture, expected) for _ in range(args.iterations)]
        within = sum(s["valid"] and s["cold_ms"] <= manifest["budget_ms"] for s in samples)
        row = {key: fixture[key] for key in (
            "shape", "compression", "decoded_bytes", "wire_bytes", "sha256", "link"
        )}
        row.update(
            iterations=args.iterations,
            valid_results=sum(s["valid"] for s in samples),
            valid_within_100ms=within,
            within_budget_percent=within * 100 / args.iterations,
            cold_ms=distribution([s["cold_ms"] for s in samples if s["valid"]]),
            warm_ms=distribution([s["warm_ms"] for s in samples if s["warm_ms"] is not None]),
            samples=samples,
        )
        rows.append(row)
        print("LAZY_DC_LATENCY_RESULT=" + json.dumps(row), flush=True)
        # Save progress after every cell so failures leave inspectable evidence.
        args.output.write_text(json.dumps({
            "schema_version": 1, "language": "python", "runtime": platform.python_version(),
            "sdk_module": statsig_python_core.__file__, "budget_ms": manifest["budget_ms"],
            "description": "Public Python async getter through full dict/list conversion and asyncio delivery. Fresh SDK per cold sample; immediate warm read; default mutable values, no EvaluationCache or field projection. Separate Rust loopback server; no external DNS/TLS or production deadline change.",
            "rows": rows,
        }, indent=2) + "\n")
    assert all(
        sample["valid"] and sample["blob_requests"] == 1
        for row in rows for sample in row["samples"]
    ), "every cold/warm pair must return the exact fixture with one blob GET"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--iterations", type=int, default=20)
    args = parser.parse_args()
    if args.iterations < 1:
        parser.error("iterations must be positive")
    asyncio.run(benchmark(args))
