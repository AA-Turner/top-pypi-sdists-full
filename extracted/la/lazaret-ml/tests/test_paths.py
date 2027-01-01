"""Links anywhere below the quarantine folder are refused, not only a linked file."""

from pathlib import Path

import pytest

from lazaret_ml.paths import linked_part
from lazaret_ml.runs import PinnedFile, Status
from lazaret_ml.steps.download import _check_hashes
from lazaret_ml.trust.bucket import BucketError, copy_file


def link(target: Path, at: Path) -> None:
    try:
        at.symlink_to(target, target_is_directory=target.is_dir())
    except OSError:  # Windows without the symlink privilege
        pytest.skip("cannot create links here")


@pytest.fixture
def quarantine(tmp_path: Path) -> Path:
    outside = tmp_path / "outside"
    outside.mkdir()
    (outside / "weights.bin").write_bytes(b"not the scanned file")
    base = tmp_path / "quarantine"
    (base / "plain").mkdir(parents=True)
    (base / "plain" / "weights.bin").write_bytes(b"scanned")
    link(outside, base / "linked")
    return base


def test_a_linked_folder_is_found(quarantine: Path) -> None:
    assert linked_part(quarantine, "linked/weights.bin") == "linked"
    assert linked_part(quarantine, "plain/weights.bin") is None


def test_a_linked_file_is_found(quarantine: Path) -> None:
    link(quarantine / "plain" / "weights.bin", quarantine / "plain" / "other.bin")
    assert linked_part(quarantine, "plain/other.bin") == "plain/other.bin"


def test_copy_refuses_a_file_inside_a_linked_folder(quarantine: Path, tmp_path: Path) -> None:
    with pytest.raises(BucketError, match="linked is a link"):
        copy_file(quarantine, "linked/weights.bin", tmp_path / "out" / "weights.bin")
    assert not (tmp_path / "out" / "weights.bin").exists()


def test_copy_copies_a_plain_file(quarantine: Path, tmp_path: Path) -> None:
    digest = copy_file(quarantine, "plain/weights.bin", tmp_path / "out" / "weights.bin")
    assert (tmp_path / "out" / "weights.bin").read_bytes() == b"scanned"
    assert len(digest) == 64


def test_hash_check_refuses_a_file_inside_a_linked_folder(quarantine: Path) -> None:
    pinned = PinnedFile(path="linked/weights.bin", size=20, blob_id="x", kind="pickle")
    outcome = _check_hashes([pinned], quarantine)
    assert outcome.status is Status.FAILED
    assert outcome.detail == "linked/weights.bin: linked is a link"
