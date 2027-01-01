import datetime as dtm

import pytest

from tests import errors


@pytest.fixture
def derived_error():
    ts = dtm.datetime.now(dtm.UTC)
    return errors.DerivedError(
        name="John",
        surname="Brown",
        note="...",
        age=42,
        updated_at=ts,
        full_name="secret",
        box=dict(),
    )
