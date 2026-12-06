import subprocess
import sys
from unittest import TestCase
from typing import Dict, List, Optional
from unittest.mock import patch

from airflow_mcd.callbacks.client import (
    AirflowEnv,
    DagResult,
    DagTaskInstanceResult,
    DagTaskResult,
    DatasetTriggerEvent,
    SlaMissesResult,
    TaskSlaMiss,
)

_ENV = {"env_name": "env", "env_id": "id", "version": "2.9", "base_url": "http://x"}


def _task(task_id: str = "t1", inlets: Optional[List[Dict]] = None) -> DagTaskInstanceResult:
    return DagTaskInstanceResult(
        task_id=task_id,
        state="success",
        log_url="http://log",
        prev_attempted_tries=1,
        duration=1.5,
        execution_date="2024-01-01T00:00:00",
        start_date="2024-01-01T00:00:01",
        end_date="2024-01-01T00:00:02",
        next_retry_datetime=None,
        max_tries=3,
        try_number=1,
        exception_message=None,
        inlets=inlets,
        outlets=None,
        original_dates=None,
    )


def _task_dict(task_id: str = "t1", inlets: Optional[List[Dict]] = None) -> dict:
    return {
        "task_id": task_id,
        "state": "success",
        "log_url": "http://log",
        "prev_attempted_tries": 1,
        "duration": 1.5,
        "execution_date": "2024-01-01T00:00:00",
        "start_date": "2024-01-01T00:00:01",
        "end_date": "2024-01-01T00:00:02",
        "next_retry_datetime": None,
        "max_tries": 3,
        "try_number": 1,
        "exception_message": None,
        "inlets": inlets,
        "outlets": None,
        "original_dates": None,
    }


@patch.dict("os.environ", {}, clear=True)
class ClientSerializationTests(TestCase):
    def test_client_imports_without_dataclasses_json(self):
        # airflow-mcd must not need dataclasses-json: it requires marshmallow<4, which
        # Airflow 3.3+ constraints rule out, and pycarlo 0.16.0+ no longer installs it.
        code = (
            "import sys; sys.modules['dataclasses_json'] = None; "
            "import airflow_mcd.callbacks.client, airflow_mcd.callbacks.mcd_callbacks"
        )
        result = subprocess.run(
            [sys.executable, "-c", code], capture_output=True, text=True
        )
        self.assertEqual(result.returncode, 0, result.stderr[-2000:])

    def test_dag_result_to_dict(self):
        result = DagResult(
            dag_id="dag",
            run_id="run",
            success=True,
            tasks=[_task("t1", inlets=[{"uri": "s3://a", "parts": ("x", "y")}])],
            state="success",
            execution_date="2024-01-01",
            start_date="2024-01-01",
            end_date="2024-01-02",
            reason=None,
            tags=["a", "b"],
            task_dependencies={"t1": ["t2"]},
            dataset_trigger_events=[DatasetTriggerEvent(uri="s3://b", source_dag_id="up")],
        )
        result.env = AirflowEnv(**_ENV)

        self.assertEqual(
            result.to_dict(),
            {
                "dag_id": "dag",
                "env": _ENV,
                "run_id": "run",
                "success": True,
                "tasks": [_task_dict("t1", inlets=[{"uri": "s3://a", "parts": ["x", "y"]}])],
                "state": "success",
                "execution_date": "2024-01-01",
                "start_date": "2024-01-01",
                "end_date": "2024-01-02",
                "reason": None,
                "event_type": "dag",
                "original_dates": None,
                "tags": ["a", "b"],
                "task_dependencies": {"t1": ["t2"]},
                "triggered_dags": None,
                "dataset_schedule_uris": None,
                "dataset_outlet_uris": None,
                "dataset_trigger_events": [
                    {"uri": "s3://b", "source_dag_id": "up", "source_task_id": None}
                ],
            },
        )

    def test_task_and_item_to_dict(self):
        task = _task("t1")
        self.assertEqual(task.to_dict(), _task_dict("t1"))
        self.assertEqual(
            DatasetTriggerEvent(uri="s3://b").to_dict(),
            {"uri": "s3://b", "source_dag_id": None, "source_task_id": None},
        )

        task_result = DagTaskResult(dag_id="dag", run_id="run", success=False, task=task)
        task_result.env = AirflowEnv(**_ENV)
        self.assertEqual(
            task_result.to_dict(),
            {
                "dag_id": "dag",
                "env": _ENV,
                "run_id": "run",
                "success": False,
                "task": _task_dict("t1"),
                "event_type": "task",
                "tags": None,
            },
        )

    def test_sla_misses_to_dict(self):
        result = SlaMissesResult(
            dag_id="dag",
            sla_misses=[TaskSlaMiss(task_id="t1", execution_date="d", timestamp="ts")],
        )
        result.env = AirflowEnv(**_ENV)
        self.assertEqual(
            result.to_dict(),
            {
                "dag_id": "dag",
                "env": _ENV,
                "sla_misses": [{"task_id": "t1", "execution_date": "d", "timestamp": "ts"}],
                "event_type": "sla_miss",
            },
        )
