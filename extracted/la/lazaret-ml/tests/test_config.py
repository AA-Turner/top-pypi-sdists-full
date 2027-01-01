from pathlib import Path

import pytest

from lazaret_ml.config import (
    SECRET_NAMES,
    ConfigError,
    load_config,
    load_secrets,
    load_settings,
)

EXAMPLE = Path(__file__).resolve().parent.parent / "lazaret.example.yaml"

VALID = """
storage:
  trusted_bucket: s3://bucket/models/
  quarantine_bucket: s3://bucket/quarantine/
  region: us-west-2
policy:
  allowed_formats: [safetensors]
  allowed_licenses: [mit]
"""


def write(tmp_path: Path, text: str) -> Path:
    path = tmp_path / "lazaret.yaml"
    path.write_text(text, encoding="utf-8")
    return path


def test_example_config_loads() -> None:
    config = load_config(EXAMPLE)
    assert config.storage.require_object_lock is True
    assert config.approvals.required == 1


def test_defaults(tmp_path: Path) -> None:
    config = load_config(write(tmp_path, VALID))
    assert config.approvals.required == 1
    assert config.review_model is None
    assert config.runs_dir == Path("runs")
    assert config.storage.require_object_lock is True


def test_missing_file(tmp_path: Path) -> None:
    with pytest.raises(ConfigError, match="not found"):
        load_config(tmp_path / "nope.yaml")


def test_bad_yaml_gives_position_not_content(tmp_path: Path) -> None:
    path = write(tmp_path, "storage: [unclosed\nsecretish: x")
    with pytest.raises(ConfigError, match="not valid YAML") as info:
        load_config(path)
    assert "unclosed" not in str(info.value)


def test_top_level_must_be_mapping(tmp_path: Path) -> None:
    with pytest.raises(ConfigError, match="mapping"):
        load_config(write(tmp_path, "- a\n- b\n"))


def test_unknown_key_rejected(tmp_path: Path) -> None:
    with pytest.raises(ConfigError, match="not permitted"):
        load_config(write(tmp_path, VALID + "surprise: 1\n"))


def test_unsupported_format_rejected(tmp_path: Path) -> None:
    text = VALID.replace("[safetensors]", "[safetensors, keras]")
    with pytest.raises(ConfigError, match="allowed_formats"):
        load_config(write(tmp_path, text))


def test_buckets_must_be_s3(tmp_path: Path) -> None:
    text = VALID.replace("s3://bucket/models/", "/local/models/")
    with pytest.raises(ConfigError, match="s3://"):
        load_config(write(tmp_path, text))


@pytest.mark.parametrize(
    ("trusted", "quarantine"),
    [
        ("s3://bucket/models/", "s3://bucket/models/"),
        ("s3://bucket/models", "s3://bucket/models/quarantine/"),
        ("s3://bucket/", "s3://bucket/quarantine/"),
    ],
)
def test_buckets_must_not_overlap(tmp_path: Path, trusted: str, quarantine: str) -> None:
    text = VALID.replace("s3://bucket/models/", trusted).replace(
        "s3://bucket/quarantine/", quarantine
    )
    with pytest.raises(ConfigError, match="overlap"):
        load_config(write(tmp_path, text))


def test_more_approvals_than_approvers(tmp_path: Path) -> None:
    text = VALID + "approvals:\n  required: 2\n  approvers: [a@example.com]\n"
    with pytest.raises(ConfigError, match="2 approvals required"):
        load_config(write(tmp_path, text))


@pytest.mark.parametrize("key", ["hf_token", "api_key", "AWS_SECRET_ACCESS_KEY", "password"])
def test_secret_keys_rejected(tmp_path: Path, key: str) -> None:
    with pytest.raises(ConfigError, match="looks like a secret"):
        load_config(write(tmp_path, VALID + f"{key}: x\n"))


def test_nested_secret_key_rejected(tmp_path: Path) -> None:
    text = VALID.replace("region: us-west-2", "region: us-west-2\n  access_key: x")
    with pytest.raises(ConfigError, match=r"storage\.access_key"):
        load_config(write(tmp_path, text))


@pytest.mark.parametrize(
    "value",
    ["hf_" + "a" * 34, "AKIA" + "A" * 16],
)
def test_secret_values_rejected_without_echo(tmp_path: Path, value: str) -> None:
    with pytest.raises(ConfigError, match="looks like a secret") as info:
        load_config(write(tmp_path, VALID + f"review_model: {value}\n"))
    assert value not in str(info.value)


def test_secrets_from_environment(tmp_path: Path) -> None:
    secrets = load_secrets({"HF_TOKEN": "hf_env", "UNRELATED": "x"}, env_file=None)
    assert secrets.get("HF_TOKEN") == "hf_env"
    assert secrets.get("UNRELATED") is None
    assert secrets.status() == {name: name == "HF_TOKEN" for name in SECRET_NAMES}


def test_environment_wins_over_env_file(tmp_path: Path) -> None:
    env_file = tmp_path / ".env"
    env_file.write_text("HF_TOKEN=from_file\nREVIEW_MODEL_API_KEY=key_file\n", encoding="utf-8")
    secrets = load_secrets({"HF_TOKEN": "from_env"}, env_file=env_file)
    assert secrets.get("HF_TOKEN") == "from_env"
    assert secrets.get("REVIEW_MODEL_API_KEY") == "key_file"


def test_empty_secret_is_unset(tmp_path: Path) -> None:
    env_file = tmp_path / ".env"
    env_file.write_text("REVIEW_MODEL_API_KEY=\n", encoding="utf-8")
    secrets = load_secrets({}, env_file=env_file)
    assert not secrets.is_set("REVIEW_MODEL_API_KEY")


def test_env_file_does_not_touch_os_environ(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.delenv("REVIEW_MODEL_API_KEY", raising=False)
    env_file = tmp_path / ".env"
    env_file.write_text("REVIEW_MODEL_API_KEY=key_file\n", encoding="utf-8")
    load_secrets(None, env_file=env_file)
    import os

    assert "REVIEW_MODEL_API_KEY" not in os.environ


def test_secrets_repr_hides_values() -> None:
    secrets = load_secrets({"HF_TOKEN": "hf_supersecretvalue"}, env_file=None)
    assert "hf_supersecretvalue" not in repr(secrets)
    assert "HF_TOKEN" in repr(secrets)


def test_load_settings(tmp_path: Path) -> None:
    path = write(tmp_path, VALID)
    settings = load_settings(path, env_file=None, environ={"HF_TOKEN": "hf_x"})
    assert settings.config_path == path
    assert settings.secrets.is_set("HF_TOKEN")
    assert "hf_x" not in repr(settings)


def test_scan_and_sandbox_defaults(tmp_path: Path) -> None:
    config = load_config(write(tmp_path, VALID))
    assert config.scan.left_out_files is True
    assert config.scan.left_out_max_gb == 20
    assert config.sandbox.image is None
    assert config.sandbox.memory_gb == 4
    assert config.sandbox.timeout_minutes == 120


@pytest.mark.parametrize(
    "extra",
    [
        "scan:\n  left_out_max_gb: -1\n",
        "sandbox:\n  memory_gb: 0\n",
        "sandbox:\n  runtime: runc\n",
    ],
)
def test_bad_scan_or_sandbox_settings(tmp_path: Path, extra: str) -> None:
    with pytest.raises(ConfigError):
        load_config(write(tmp_path, VALID + extra))


def test_sandbox_dns(tmp_path: Path) -> None:
    config = load_config(write(tmp_path, VALID + "sandbox:\n  dns: [1.1.1.1, '2606:4700::1111']\n"))
    assert [str(s) for s in config.sandbox.dns or []] == ["1.1.1.1", "2606:4700::1111"]
    with pytest.raises(ConfigError):
        load_config(write(tmp_path, VALID + "sandbox:\n  dns: [not-an-ip]\n"))
