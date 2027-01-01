import re
from importlib.metadata import metadata


def test_package_imports() -> None:
    import lazaret_ml

    assert lazaret_ml.__all__ == ["__version__"]


def test_version_is_pep440() -> None:
    import lazaret_ml

    assert re.fullmatch(r"\d+(\.\d+)*(\.dev\d+)?", lazaret_ml.__version__)


def test_distribution_name() -> None:
    # Published as lazaret-ml because `lazaret` on PyPI is an unrelated package.
    assert metadata("lazaret-ml")["Name"] == "lazaret-ml"
