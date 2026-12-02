import pytest
from pydantic import ValidationError

from mistralai.evaluations.models import Dataset


@pytest.mark.parametrize(
    ("dataset", "expected_id", "expected_slug"),
    [
        (Dataset(id="018f879d-20cd-7e9f-a1bc-2f4f08b6f170"), "018f879d-20cd-7e9f-a1bc-2f4f08b6f170", None),
        (Dataset(slug="customer-support-golden-set"), None, "customer-support-golden-set"),
    ],
)
def test_dataset_accepts_exactly_one_identifier(
    dataset: Dataset,
    expected_id: str | None,
    expected_slug: str | None,
) -> None:
    assert dataset.id == expected_id
    assert dataset.slug == expected_slug


@pytest.mark.parametrize(
    "identifiers",
    [
        {},
        {"id": "018f879d-20cd-7e9f-a1bc-2f4f08b6f170", "slug": "customer-support-golden-set"},
    ],
)
def test_dataset_rejects_zero_or_multiple_identifiers(identifiers: dict[str, str]) -> None:
    with pytest.raises(ValidationError, match="Exactly one of 'id' or 'slug' must be provided"):
        Dataset(**identifiers)


def test_dataset_rejects_slug_as_id() -> None:
    with pytest.raises(ValidationError, match="'id' must be a valid UUID; use 'slug' for dataset slugs"):
        Dataset(id="customer-support-golden-set")
