from cosmosforge.server.local.activity import review_activity
from cosmosforge.server.local.build_progress import read_build


def test_buildkit_rate_uses_samples_from_same_layer(tmp_path):
    dockerfile = tmp_path / "Dockerfile"
    dockerfile.write_text("# comment\n\nFROM python:3.13-slim\n")
    log = tmp_path / "build.log"
    log.write_text(
        "#3 [1/2] FROM docker.io/library/python:3.13-slim@sha256:abc\n"
        "#3 sha256:abc 2.00MB / 12.00MB 1.0s\n"
        "#3 sha256:def 3.00MB / 10.00MB 2.0s\n"
        "#3 sha256:abc 6.00MB / 12.00MB 3.0s\n"
    )
    progress = read_build(log, dockerfile)
    assert progress["dockerfile_line"] == 3
    assert progress["download_bytes_per_second"] == 2_000_000
    assert progress["downloaded_bytes"] == 6_000_000
    assert progress["total_bytes"] == 12_000_000


def test_latest_retry_ignores_earlier_download_and_matches_multiline_run(tmp_path):
    check = "oracle-nop"
    (tmp_path / "review-progress.json").write_text('{"current":["oracle-nop"],"attempt":2}')
    old = tmp_path / check / "build-mirrors.log"
    old.parent.mkdir()
    old.write_text("#3 [1/2] RUN pip install old\n#3 1.0 download 55.0 MB/s\n")
    assert review_activity(tmp_path)["stage"] == "waiting_for_output"
    new = tmp_path / "retries" / check / "attempt-2" / check / "build-mirrors.log"
    new.parent.mkdir(parents=True)
    new.write_text("#3 [1/2] RUN pip install other\n#3 1.0 download 1.2 MB/s\n")
    new.with_suffix(".Dockerfile").write_text("FROM python:3.13-slim\n\nRUN pip \\\n install other\n")
    result = review_activity(tmp_path)
    assert result["attempt"] == 2
    assert result["dockerfile_line"] == 3
    assert result["download_bytes_per_second"] == 1_200_000
    with new.open("a") as stream:
        stream.write("#3 DONE 1.0s\n")
    assert "download_bytes_per_second" not in review_activity(tmp_path)
