import elementary_runtime


def test_package_version_is_non_empty_string() -> None:
    assert isinstance(elementary_runtime.__version__, str)
    assert elementary_runtime.__version__
