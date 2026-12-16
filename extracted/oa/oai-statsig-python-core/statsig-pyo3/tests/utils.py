import os
import time

from statsig_python_core import FeatureGateEvaluationOptions, StatsigUser


def get_test_data_resource(filename: str) -> str:
    root = os.path.dirname(os.path.abspath(__file__))
    with open(
        os.path.join(root, "../../statsig-rust/tests/data", filename), "r"
    ) as file:
        file_content = file.read()

    return file_content


def get_test_data_resource_bytes(filename: str) -> bytes:
    root = os.path.dirname(os.path.abspath(__file__))
    with open(
        os.path.join(root, "../../statsig-rust/tests/data", filename), "rb"
    ) as file:
        file_content = file.read()

    return file_content


def wait_for_specs_revision(sdk, gate_name, revision, timeout):
    user = StatsigUser("refresh-probe")
    options = FeatureGateEvaluationOptions(disable_exposure_logging=True)
    deadline = time.monotonic() + timeout
    while sdk.get_feature_gate(user, gate_name, options).details.lcut != revision:
        if time.monotonic() >= deadline:
            raise AssertionError(f"Timed out waiting for specs revision {revision}")
        time.sleep(0.05)
