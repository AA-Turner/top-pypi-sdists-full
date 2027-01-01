import pytest

from segmentstream import RUNTIME_REQUIREMENTS_METADATA_KEY, runtime_requirements
from segmentstream._runtime_requirements import requirements_from_metadata


def test_runtime_requirements_are_normalized_for_manifest_inspection() -> None:
    metadata = runtime_requirements(
        connections=("google_ads", "google_analytics"),
        secrets=("google-client-secret", "google-client-id"),
    )

    assert requirements_from_metadata(metadata) == {
        "connections": ["google_ads", "google_analytics"],
        "secrets": ["google-client-id", "google-client-secret"],
    }


def test_runtime_requirements_reject_metadata_not_created_by_the_helper() -> None:
    with pytest.raises(ValueError, match="runtime_requirements"):
        requirements_from_metadata(
            {
                RUNTIME_REQUIREMENTS_METADATA_KEY: {
                    "connections": [],
                    "unexpected": [],
                }
            }
        )


def test_runtime_requirements_reject_duplicates_and_too_many_capabilities() -> None:
    with pytest.raises(ValueError, match="unique"):
        runtime_requirements(connections=("google_ads", "google_ads"))
    with pytest.raises(ValueError, match="at most 64"):
        runtime_requirements(secrets=tuple(f"secret-{index}" for index in range(65)))
    assert (
        len(
            runtime_requirements(connections=tuple(f"connection_{index}" for index in range(64)))[
                RUNTIME_REQUIREMENTS_METADATA_KEY
            ].value["connections"]
        )
        == 64
    )
