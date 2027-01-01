"""Each test is named for the wrong answer it prevents. All names are invented."""

from __future__ import annotations

import pytest
from pydantic import ValidationError

from nousergon_lib import security_findings as sf


@pytest.mark.parametrize("check_id", ["", "security/findings"])
def test_security_findings_refuses_an_empty_or_slashed_check_id(check_id: str) -> None:
    with pytest.raises(ValidationError):
        sf.Config(check_id=check_id, bucket="example-bucket", cadence_minutes=10080,
                  grace_minutes=360, organization="example-org", region="us-east-1", hosts=["i-0"])
