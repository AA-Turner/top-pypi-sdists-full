import argparse
import datetime as dt
import json
import os
import time
from decimal import Decimal
from random import SystemRandom

import requests
from uncountable.serialization import serialize_for_api
from uncountable.types import dataset_measurements_t, identifier_t
from uncountable.types.api.time_series import ingest_dataset_measurements as api

API_ID_ENV_VAR = "UNC_API_ID"
API_SECRET_KEY_ENV_VAR = "UNC_API_SECRET_KEY"
MEASUREMENTS_PER_SECOND = 500
ONE_SECOND = dt.timedelta(seconds=1)
VALUE_QUANTUM = Decimal("0.0001")
RNG = SystemRandom()


def _random_value(*, min_value: Decimal, max_value: Decimal) -> Decimal:
    span = max_value - min_value
    sampled = (min_value + span * Decimal(str(RNG.random()))).quantize(VALUE_QUANTUM)
    return max(min_value, min(max_value, sampled))


def _window_sizes(*, num_measurements: int) -> list[int]:
    full_windows, remainder = divmod(num_measurements, MEASUREMENTS_PER_SECOND)
    window_sizes = [MEASUREMENTS_PER_SECOND] * full_windows
    if remainder:
        window_sizes.append(remainder)
    return window_sizes


def _build_measurements(
    *,
    anchor: dt.datetime,
    window_index: int,
    measurement_count: int,
    min_value: Decimal,
    max_value: Decimal,
) -> list[dataset_measurements_t.Measurement]:
    window_start = anchor + window_index * ONE_SECOND
    step = ONE_SECOND / measurement_count
    return [
        dataset_measurements_t.Measurement(
            observation_timestamp=window_start + index * step,
            value=dataset_measurements_t.NumericMeasurementValue(
                value=_random_value(min_value=min_value, max_value=max_value)
            ),
        )
        for index in range(measurement_count)
    ]


def _sleep_until(instant: dt.datetime) -> None:
    remaining_seconds = (instant - dt.datetime.now(dt.UTC)).total_seconds()
    if remaining_seconds > 0:
        time.sleep(remaining_seconds)


def _post_measurements(
    *,
    session: requests.Session,
    url: str,
    dataset_id: int,
    measurements: list[dataset_measurements_t.Measurement],
) -> None:
    arguments = api.Arguments(
        dataset_key=identifier_t.IdentifierKeyId(id=dataset_id),
        measurements=measurements,
    )
    body = {"data": json.dumps(serialize_for_api(arguments))}
    response = session.post(url, data=body)
    response.raise_for_status()


def _stream(
    *,
    session: requests.Session,
    url: str,
    dataset_id: int,
    num_measurements: int,
    min_value: Decimal,
    max_value: Decimal,
) -> None:
    anchor = dt.datetime.now(dt.UTC)
    window_sizes = _window_sizes(num_measurements=num_measurements)
    print(
        f"streaming {num_measurements} measurement(s) to dataset {dataset_id} "
        f"at {MEASUREMENTS_PER_SECOND}/second across {len(window_sizes)} second(s)",
        flush=True,
    )
    streamed = 0
    for window_index, measurement_count in enumerate(window_sizes):
        measurements = _build_measurements(
            anchor=anchor,
            window_index=window_index,
            measurement_count=measurement_count,
            min_value=min_value,
            max_value=max_value,
        )
        _sleep_until(anchor + (window_index + 1) * ONE_SECOND)
        _post_measurements(
            session=session,
            url=url,
            dataset_id=dataset_id,
            measurements=measurements,
        )
        streamed += measurement_count
        percent_complete = 100 * streamed / num_measurements
        print(
            f"streamed {streamed}/{num_measurements} measurement(s) "
            f"({percent_complete:.1f}%)",
            flush=True,
        )
    print(f"done: streamed {streamed} measurement(s)", flush=True)


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description=(
            "Stream random measurements to a monitor (timeseries) dataset via the "
            "dataset stream API."
        ),
        allow_abbrev=False,
    )
    parser.add_argument(
        "--base-url",
        required=True,
        help="Base URL of the Uncountable server, e.g. http://localhost:5000",
    )
    parser.add_argument(
        "--dataset-id",
        type=int,
        required=True,
        help="Object id of the monitor dataset to receive measurements",
    )
    parser.add_argument(
        "--num-measurements",
        type=int,
        required=True,
        help="Total number of measurements to stream",
    )
    parser.add_argument(
        "--min-value",
        type=Decimal,
        required=True,
        help="Minimum random measurement value",
    )
    parser.add_argument(
        "--max-value",
        type=Decimal,
        required=True,
        help="Maximum random measurement value",
    )
    args = parser.parse_args()
    if args.num_measurements <= 0:
        parser.error("--num-measurements must be positive")
    if args.max_value < args.min_value:
        parser.error("--max-value must be greater than or equal to --min-value")
    return args


def main() -> None:
    args = _parse_args()

    api_id = os.environ.get(API_ID_ENV_VAR)
    api_secret_key = os.environ.get(API_SECRET_KEY_ENV_VAR)
    if not api_id or not api_secret_key:
        missing = [
            name
            for name, value in (
                (API_ID_ENV_VAR, api_id),
                (API_SECRET_KEY_ENV_VAR, api_secret_key),
            )
            if not value
        ]
        raise SystemExit(
            f"missing required environment variable(s): {', '.join(missing)}"
        )

    session = requests.Session()
    session.auth = (api_id, api_secret_key)
    _stream(
        session=session,
        url=f"{args.base_url.rstrip('/')}/{api.ENDPOINT_PATH}",
        dataset_id=args.dataset_id,
        num_measurements=args.num_measurements,
        min_value=args.min_value,
        max_value=args.max_value,
    )


main()
