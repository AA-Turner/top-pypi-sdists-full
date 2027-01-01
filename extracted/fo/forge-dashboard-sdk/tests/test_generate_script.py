"""hack/generate.sh inlines property refs and fails when the generator drops a schema."""

import os
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent

SPEC = """openapi: 3.0.3
components:
  schemas:
    A:
      properties:
        x: {type: string}
    B:
      properties:
        p: {$ref: "#/components/schemas/A/properties/x"}
"""


def fake_generator(tmp_path: Path, output: str, status: int = 0) -> Path:
    script = tmp_path / "fake-generator"
    script.write_text(f'#!/usr/bin/env bash\necho "args: $*"\ncp "$3" "$FAKE_SEEN"\necho \'{output}\'\nexit {status}\n')
    script.chmod(0o755)
    return script


def generate(env: dict[str, str]) -> subprocess.CompletedProcess[str]:
    return subprocess.run(  # noqa: S603
        ["bash", str(ROOT / "hack" / "generate.sh")],  # noqa: S607
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )


def run(tmp_path: Path, generator: Path) -> subprocess.CompletedProcess[str]:
    spec = tmp_path / "openapi.yaml"
    spec.write_text(SPEC)
    env = {
        **os.environ,
        "SPEC": str(spec),
        "OUTPUT_DIR": str(tmp_path / "out"),
        "PYTHON": sys.executable,
        "GENERATOR": str(generator),
        "FAKE_SEEN": str(tmp_path / "seen.yaml"),
    }
    return generate(env)


def test_generator_reads_the_inlined_spec(tmp_path: Path) -> None:
    result = run(tmp_path, fake_generator(tmp_path, "Generating"))
    assert result.returncode == 0, result.stderr
    seen = (tmp_path / "seen.yaml").read_text()
    assert "/properties/" not in seen
    assert "type: string" in seen
    assert f"--output-path {tmp_path / 'out'}" in result.stdout
    assert "--overwrite" in result.stdout


def test_fails_when_the_generator_drops_a_schema(tmp_path: Path) -> None:
    result = run(tmp_path, fake_generator(tmp_path, "Unable to process schema /components/schemas/BoardFacts:"))
    assert result.returncode == 1
    assert "Unable to process schema" in result.stdout
    assert "dropped a schema" in result.stderr


def test_other_warnings_do_not_fail_the_run(tmp_path: Path) -> None:
    result = run(tmp_path, fake_generator(tmp_path, "WARNING parsing GET /api/v1/images within dashboard."))
    assert result.returncode == 0


def test_a_generator_failure_fails_the_run(tmp_path: Path) -> None:
    result = run(tmp_path, fake_generator(tmp_path, "boom", status=3))
    assert result.returncode == 3


def test_a_bad_ref_fails_before_the_generator_runs(tmp_path: Path) -> None:
    spec = tmp_path / "bad.yaml"
    spec.write_text('components: {schemas: {A: {properties: {x: {$ref: "#/components/schemas/A/properties/no"}}}}}')
    env = {**os.environ, "SPEC": str(spec), "PYTHON": sys.executable, "GENERATOR": "false"}
    result = generate(env)
    assert result.returncode == 1
    assert "inline_refs:" in result.stderr


@pytest.mark.parametrize("name", ["generate.sh"])
def test_script_is_executable(name: str) -> None:
    assert os.access(ROOT / "hack" / name, os.X_OK)
