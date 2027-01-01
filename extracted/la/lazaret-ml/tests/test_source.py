import pytest

from lazaret_ml.hub.source import ModelRef, SourceError, parse_model_ref


@pytest.mark.parametrize(
    ("ref", "expected"),
    [
        ("https://huggingface.co/org/model", ModelRef("org/model", "main")),
        ("https://huggingface.co/org/model/", ModelRef("org/model", "main")),
        ("https://hf.co/org/model", ModelRef("org/model", "main")),
        ("https://www.huggingface.co/Org-1/m.v2_x", ModelRef("Org-1/m.v2_x", "main")),
        ("https://huggingface.co/org/model/tree/dev", ModelRef("org/model", "dev")),
        ("https://huggingface.co/org/model/tree/refs/pr/3", ModelRef("org/model", "refs/pr/3")),
        ("org/model", ModelRef("org/model", "main")),
        ("  org/model  ", ModelRef("org/model", "main")),
    ],
)
def test_parse(ref: str, expected: ModelRef) -> None:
    assert parse_model_ref(ref) == expected


def test_revision_argument() -> None:
    commit = "a" * 40
    assert parse_model_ref("org/model", commit).revision == commit


def test_matching_revisions_accepted() -> None:
    assert parse_model_ref("https://hf.co/org/model/tree/v1", "v1").revision == "v1"


def test_conflicting_revisions_rejected() -> None:
    with pytest.raises(SourceError, match="does not match"):
        parse_model_ref("https://hf.co/org/model/tree/v1", "v2")


def test_url_property() -> None:
    assert parse_model_ref("org/model").url == "https://huggingface.co/org/model"


@pytest.mark.parametrize(
    "ref",
    [
        "http://huggingface.co/org/model",
        "https://evil.example/org/model",
        "https://huggingface.co.evil.example/org/model",
        "https://huggingface.co:8443/org/model",
        "https://user:pass@huggingface.co/org/model",
        "https://huggingface.co/datasets/org/data",
        "https://huggingface.co/spaces/org/app",
        "https://huggingface.co/org",
        "https://huggingface.co/org/model/blob/main/config.json",
        "https://huggingface.co/org/model/tree",
        "org",
        "org/model/extra",
        "../model",
        "org/..",
        "org/-model",
        "org/model-",
        "",
    ],
)
def test_rejected(ref: str) -> None:
    with pytest.raises(SourceError):
        parse_model_ref(ref)


@pytest.mark.parametrize("revision", ["../main", "-rf", "a b", "x" * 300])
def test_bad_revision(revision: str) -> None:
    with pytest.raises(SourceError, match="revision"):
        parse_model_ref("org/model", revision)
