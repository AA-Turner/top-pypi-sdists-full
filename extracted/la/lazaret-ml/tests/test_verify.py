"""`lazaret verify`: promote to a file:// bucket, then check and tamper with it."""

import io
import json
import os
from pathlib import Path
from typing import Any

import pytest
from typer.testing import CliRunner

from lazaret_ml.cli import app
from lazaret_ml.config import Secrets
from lazaret_ml.runs import Status
from lazaret_ml.steps.promote import sign
from lazaret_ml.trust.verify import (
    CHECKS,
    FileReader,
    S3Reader,
    Signer,
    Verification,
    VerifyError,
    check_signature,
    parse_location,
    verify_promoted,
)
from test_promote import config_for, key, passed_run, promote, target

__all__ = ["key"]  # the fixture, used by name


@pytest.fixture
def promoted(tmp_path: Path, key: Path) -> Path:
    run = promote(tmp_path, passed_run(tmp_path), config_for(tmp_path, key))
    assert run.promoted is not None
    return target(tmp_path)


def location(folder: Path) -> str:
    return folder.resolve().as_uri() + "/"


def run_verify(folder: Path, out: Path, signer: Signer | None) -> Verification:
    return verify_promoted(location(folder), FileReader(folder), signer, out)


def checks(result: Verification) -> dict[str, tuple[Status, str]]:
    return {c.name: (c.status, c.detail) for c in result.checks}


def public(key: Path) -> Signer:
    return Signer(public_key=key.parent / "public.pem")


def writable(path: Path) -> Path:
    os.chmod(path, 0o644)
    return path


def test_a_promoted_model_verifies(tmp_path: Path, key: Path, promoted: Path) -> None:
    result = run_verify(promoted, tmp_path / "out", public(key))
    assert result.verified, checks(result)
    assert [c.name for c in result.checks] == list(CHECKS)
    assert result.repo_id == "org/model"
    assert (tmp_path / "out" / "model" / "model.safetensors").is_file()
    assert result.run_id is not None


@pytest.mark.parametrize("change", [{"components": ["component"]}, {"metadata": {"component": []}}])
def test_manifest_rejects_invalid_structure(
    tmp_path: Path, key: Path, promoted: Path, change: dict[str, object]
) -> None:
    manifest = writable(promoted / "model" / "lazaret.cdx.json")
    bom = json.loads(manifest.read_text(encoding="utf-8"))
    manifest.write_text(json.dumps({**bom, **change}), encoding="utf-8")
    result = run_verify(promoted, tmp_path / "out", public(key))
    assert checks(result)["manifest"][0] is Status.FAILED
    reply = cli(
        location(promoted),
        "--public-key",
        str(key.parent / "public.pem"),
        "--to",
        str(tmp_path / "cli-out"),
        "--json",
    )
    assert reply.exit_code == 1
    assert reply.exception is None or isinstance(reply.exception, SystemExit)
    reported = json.loads(reply.stdout)
    assert any(
        item["name"] == "manifest" and item["status"] == "failed" for item in reported["checks"]
    )


def test_wrong_key_fails_the_signature(tmp_path: Path, key: Path, promoted: Path) -> None:
    from cryptography.hazmat.primitives import serialization
    from cryptography.hazmat.primitives.asymmetric import ec

    other = tmp_path / "other.pem"
    other.write_bytes(
        ec.generate_private_key(ec.SECP256R1())
        .public_key()
        .public_bytes(serialization.Encoding.PEM, serialization.PublicFormat.SubjectPublicKeyInfo)
    )
    result = run_verify(promoted, tmp_path / "out", Signer(public_key=other))
    assert not result.verified
    status, detail = checks(result)["signature"]
    assert status is Status.FAILED
    assert "does not verify against the key other.pem" in detail


def test_no_signer_is_a_setup_failure(tmp_path: Path, promoted: Path) -> None:
    result = run_verify(promoted, tmp_path / "out", None)
    status, detail = checks(result)["signature"]
    assert status is Status.FAILED
    assert detail.startswith("setup: no public key or Sigstore identity")


def test_unfinished_promotion_fails(tmp_path: Path, key: Path, promoted: Path) -> None:
    writable(promoted / "promoted.json").unlink()
    result = run_verify(promoted, tmp_path / "out", public(key))
    found = checks(result)
    assert found["marker"] == (
        Status.FAILED,
        "no promoted.json: the promotion never finished, do not use this folder",
    )
    assert found["objects"] == (Status.FAILED, "not run: no usable marker")


def test_changed_weights_fail(tmp_path: Path, key: Path, promoted: Path) -> None:
    writable(promoted / "model" / "model.safetensors").write_bytes(b"other weights")
    found = checks(run_verify(promoted, tmp_path / "out", public(key)))
    assert found["objects"] == (
        Status.FAILED,
        "hash differs from the marker: model/model.safetensors",
    )
    assert found["signature"][0] is Status.FAILED
    assert found["manifest"] == (
        Status.FAILED,
        "hash differs from the manifest: model.safetensors",
    )


def test_a_rewritten_marker_does_not_hide_a_change(
    tmp_path: Path, key: Path, promoted: Path
) -> None:
    import hashlib

    data = b"other weights"
    writable(promoted / "model" / "model.safetensors").write_bytes(data)
    marker = writable(promoted / "promoted.json")
    content = json.loads(marker.read_text())
    content["objects"]["model/model.safetensors"] = hashlib.sha256(data).hexdigest()
    marker.write_text(json.dumps(content))
    found = checks(run_verify(promoted, tmp_path / "out", public(key)))
    assert found["objects"][0] is Status.PASSED
    assert found["signature"][0] is Status.FAILED
    assert found["manifest"][0] is Status.FAILED


def test_an_added_file_fails(tmp_path: Path, key: Path, promoted: Path) -> None:
    (promoted / "model" / "extra.py").write_text("print('hi')\n")
    found = checks(run_verify(promoted, tmp_path / "out", public(key)))
    assert found["objects"] == (Status.FAILED, "not listed in the marker: model/extra.py")
    assert found["signature"][0] is Status.FAILED
    assert found["manifest"] == (Status.FAILED, "not in the manifest: extra.py")
    assert found["provenance"] == (Status.FAILED, "not a subject: extra.py")


def test_a_testing_mode_manifest_fails(tmp_path: Path, key: Path, promoted: Path) -> None:
    manifest = writable(promoted / "model" / "lazaret.cdx.json")
    manifest.write_text(manifest.read_text().replace('"normal"', '"testing"'))
    found = checks(run_verify(promoted, tmp_path / "out", public(key)))
    status, detail = found["manifest"]
    assert status is Status.FAILED
    assert "run mode is testing, not normal" in detail
    assert found["signature"][0] is Status.FAILED  # and the signature covers the manifest


@pytest.mark.parametrize(
    ("change", "message"),
    [
        ("drop", "step:gpu-test is not in the manifest"),
        ("skipped", "step:gpu-test is skipped"),
        ("pending", "step:gpu-test is pending"),
    ],
)
def test_every_step_must_be_in_the_manifest_and_done(
    tmp_path: Path, key: Path, promoted: Path, change: str, message: str
) -> None:
    manifest = writable(promoted / "model" / "lazaret.cdx.json")
    bom = json.loads(manifest.read_text())
    props = bom["properties"]
    index = next(i for i, p in enumerate(props) if p["name"] == "lazaret:step:gpu-test")
    if change == "drop":
        del props[index]
    else:
        props[index]["value"] = change
    manifest.write_text(json.dumps(bom))
    status, detail = checks(run_verify(promoted, tmp_path / "out", public(key)))["manifest"]
    assert status is Status.FAILED
    assert message in detail


def test_a_promoted_model_shows_its_provenance(tmp_path: Path, key: Path, promoted: Path) -> None:
    status, detail = checks(run_verify(promoted, tmp_path / "out", public(key)))["provenance"]
    assert status is Status.PASSED
    assert detail.startswith("SLSA v1 from org/model@")


def test_missing_provenance_fails(tmp_path: Path, key: Path, promoted: Path) -> None:
    writable(promoted / "model" / "lazaret.intoto.json").unlink()
    found = checks(run_verify(promoted, tmp_path / "out", public(key)))
    status, detail = found["provenance"]
    assert status is Status.FAILED
    assert detail.startswith("no model/lazaret.intoto.json")
    assert found["signature"][0] is Status.FAILED


def test_rewritten_provenance_fails(tmp_path: Path, key: Path, promoted: Path) -> None:
    path = writable(promoted / "model" / "lazaret.intoto.json")
    path.write_text(path.read_text().replace('"normal"', '"testing"'))
    found = checks(run_verify(promoted, tmp_path / "out", public(key)))
    assert "run mode is testing, not normal" in found["provenance"][1]
    assert found["signature"][0] is Status.FAILED  # and the signature covers it


def test_git_files_are_covered_by_the_signature(tmp_path: Path, key: Path) -> None:
    folder = tmp_path / "m"
    folder.mkdir()
    (folder / "a.bin").write_bytes(b"x")
    (folder / ".gitattributes").write_text("*.bin filter=lfs\n")
    config = config_for(tmp_path, key)
    sign(folder, tmp_path / "m.sig", config.signing, Secrets())
    assert check_signature(folder, tmp_path / "m.sig", public(key)).startswith("verifies")
    (folder / ".gitattributes").write_text("*.bin filter=other\n")
    with pytest.raises(VerifyError, match="does not verify"):
        check_signature(folder, tmp_path / "m.sig", public(key))


class FakeReader:
    def __init__(self, names: list[str]) -> None:
        self.names = names

    def keys(self) -> list[str]:
        return self.names

    def fetch(self, key: str, target: Path) -> str:
        raise AssertionError("must not fetch")


@pytest.mark.parametrize("name", ["../x", "a//b", "/abs", "a\\b", "model/./x"])
def test_unsafe_names_are_not_fetched(tmp_path: Path, name: str) -> None:
    result = verify_promoted(
        "s3://b/org/model/" + "a" * 40 + "/", FakeReader([name]), None, tmp_path
    )
    found = checks(result)
    assert found["fetch"][0] is Status.FAILED
    assert "unsafe object names" in found["fetch"][1]
    assert all(found[name] == (Status.FAILED, "not run: not fetched") for name in CHECKS[1:])
    assert list(tmp_path.iterdir()) == []


def test_location_must_end_in_a_commit() -> None:
    assert parse_location("s3://b/models/org/model/" + "a" * 40 + "/") == ("org/model", "a" * 40)
    for bad in (
        "s3://b/models/org/model/",
        "https://x/org/model/" + "a" * 40,
        "s3://b/" + "a" * 40,
    ):
        with pytest.raises(VerifyError):
            parse_location(bad)


class FakeS3:
    def __init__(self, objects: dict[str, bytes]) -> None:
        self.objects = objects

    def list_objects_v2(self, **kw: Any) -> dict[str, Any]:
        keys = sorted(k for k in self.objects if k.startswith(kw["Prefix"]))
        start = int(kw.get("ContinuationToken", 0))
        page = keys[start : start + 2]
        more = start + 2 < len(keys)
        return {
            "Contents": [{"Key": k} for k in page],
            "IsTruncated": more,
            "NextContinuationToken": str(start + 2),
        }

    def get_object(self, **kw: Any) -> dict[str, Any]:
        return {"Body": io.BytesIO(self.objects[kw["Key"]])}


def test_s3_reader_lists_every_page_and_fetches(tmp_path: Path) -> None:
    client = FakeS3({f"p/{n}": n.encode() for n in ("a", "b", "c", "model/d")} | {"q/x": b""})
    reader = S3Reader(client, "b", "p/")
    assert reader.keys() == ["a", "b", "c", "model/d"]
    reader.fetch("model/d", tmp_path / "model" / "d")
    assert (tmp_path / "model" / "d").read_bytes() == b"model/d"


def cli(*args: str) -> Any:
    missing = "--config", "missing.yaml", "--env-file", "missing.env"
    return CliRunner().invoke(app, [*missing, "verify", *args])


def test_cli_verifies_and_keeps_the_copy(tmp_path: Path, key: Path, promoted: Path) -> None:
    out = tmp_path / "copy"
    result = cli(
        location(promoted),
        "--public-key",
        str(key.parent / "public.pem"),
        "--to",
        str(out),
        "--json",
    )
    assert result.exit_code == 0, result.output
    data = json.loads(result.stdout)
    assert data["verified"] is True
    assert data["repo_id"] == "org/model"
    assert (out / "model" / "model.safetensors").is_file()


def test_cli_fails_and_leaves_no_copy(tmp_path: Path, key: Path, promoted: Path) -> None:
    writable(promoted / "model" / "model.safetensors").write_bytes(b"other weights")
    out = tmp_path / "copy"
    result = cli(
        location(promoted), "--public-key", str(key.parent / "public.pem"), "--to", str(out)
    )
    assert result.exit_code == 1
    assert "Not verified: do not use this model" in result.stdout
    assert not out.exists()


def test_cli_needs_a_signer(tmp_path: Path, promoted: Path) -> None:
    result = cli(location(promoted), "--json")
    assert result.exit_code == 1
    data = json.loads(result.stdout)
    signature = next(c for c in data["checks"] if c["name"] == "signature")
    assert signature["detail"].startswith("setup:")
    both = cli(
        location(promoted), "--public-key", "k.pem", "--identity", "a@b.c", "--oidc-issuer", "x"
    )
    assert both.exit_code == 2


@pytest.mark.parametrize(
    ("url", "expected"),
    [
        ("file:///srv/models/a%20b/%23x", "/srv/models/a b/#x"),
        ("file:///srv/models/plain", "/srv/models/plain"),
        ("file://localhost/srv/m", "/srv/m"),
        ("file:///C:/Users/me/a%20b", "C:/Users/me/a b"),
        ("file://C:/Users/me/a b", "C:/Users/me/a b"),
    ],
)
def test_file_urls_are_decoded(url: str, expected: str) -> None:
    from lazaret_ml.trust.bucket import file_path

    assert file_path(url) == Path(expected)


@pytest.mark.parametrize("url", ["file:///srv/m#1", "file:///srv/m?x=1", "s3://b/x"])
def test_file_urls_that_would_be_cut_short_are_refused(url: str) -> None:
    from lazaret_ml.trust.bucket import file_path

    with pytest.raises(ValueError):
        file_path(url)


def test_a_bucket_url_reads_back_to_the_same_folder(tmp_path: Path) -> None:
    from lazaret_ml.trust.bucket import FileBucket, file_path

    root = tmp_path / "model staging #1"
    bucket = FileBucket(root)
    url = bucket.url("org/model/c/file name.json")
    assert "%20" in url and "%23" in url
    assert file_path(url) == root.resolve() / "org/model/c/file name.json"
