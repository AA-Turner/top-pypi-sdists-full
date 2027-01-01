"""The notice the funded-depth probe sends for empty, unmeasured and unfunded entries."""
from __future__ import annotations

from krepis.router_probes.funded_depth import notice

FUNDING = "fund the provider today, or rule on dropping the group"


def group(name: str, *verdicts: str) -> dict[str, object]:
    """One account_groups result entry with the given member verdicts."""
    return {
        "group": name,
        "declared_members": len(verdicts),
        "servable_members": [],
        "servable_providers": [],
        "non_serving": [{"model": f"{name}-{i}", "verdict": verdict} for i, verdict in enumerate(verdicts)],
    }


def test_empty_and_unknown_groups_are_both_named_and_stay_critical() -> None:
    n = notice([], ["alpha"], ["beta"], [group("alpha", "unfunded")])
    assert n.severity == "CRITICAL"
    assert "group(s) alpha can serve NOTHING" in n.issue
    assert "group(s) beta could not be measured" in n.issue


def test_empty_and_unknown_with_unfunded_entry_names_all_three() -> None:
    n = notice(["m1"], ["alpha"], ["beta"], [group("alpha", "unfunded")])
    assert n.severity == "CRITICAL"
    assert "group(s) alpha can serve NOTHING" in n.issue
    assert "group(s) beta could not be measured" in n.issue
    assert "1 entry is out of credit (m1)" in n.issue


def test_only_empty_group_keeps_todays_outage_text() -> None:
    n = notice([], ["alpha"], [], [group("alpha", "unfunded")])
    assert n.issue == "router: group(s) alpha can serve NOTHING"
    assert n.action == FUNDING
    assert n.impact == "every call routed to alpha fails now"


def test_only_unknown_group_keeps_todays_unknown_text() -> None:
    n = notice([], [], ["beta"], [])
    assert n.issue == "router: group(s) beta could not be measured"
    assert n.impact == "nobody knows whether those groups can serve"
    assert n.auto_fix == "the next run asks again"


def test_only_unfunded_entries_keeps_todays_credit_text() -> None:
    n = notice(["m1"], [], [], [])
    assert n.issue == "router: 1 entry is out of credit (m1)"
    assert n.impact == "calls still serve from the group's other providers"


def test_one_entry_out_of_credit_says_entry_is() -> None:
    assert "1 entry is out of credit (m1)" in notice(["m1"], [], [], []).issue


def test_two_entries_out_of_credit_say_entries_are() -> None:
    assert "2 entries are out of credit (m1, m2)" in notice(["m2", "m1"], [], [], []).issue


def test_outage_text_keeps_the_entries_out_of_credit() -> None:
    n = notice(["m1"], ["alpha"], [], [group("alpha", "unfunded")])
    assert "group(s) alpha can serve NOTHING" in n.issue
    assert "1 entry is out of credit (m1)" in n.issue


def test_unknown_text_keeps_the_entries_out_of_credit() -> None:
    n = notice(["m1"], [], ["beta"], [])
    assert "group(s) beta could not be measured" in n.issue
    assert "1 entry is out of credit (m1)" in n.issue


def test_funding_action_when_every_member_of_empty_group_is_unfunded() -> None:
    n = notice([], ["alpha"], [], [group("alpha", "unfunded", "unfunded")])
    assert n.action == FUNDING


def test_empty_group_with_another_cause_does_not_speak_of_funding() -> None:
    n = notice([], ["alpha"], [], [group("alpha", "unfunded", "error")])
    assert n.action != FUNDING
    assert "error" in n.action


def test_second_group_outside_empty_does_not_change_the_funding_action() -> None:
    n = notice([], ["alpha"], [], [group("alpha", "unfunded"), group("beta", "error")])
    assert n.action == FUNDING


def test_second_empty_group_with_another_cause_does_not_speak_of_funding() -> None:
    n = notice([], ["alpha", "beta"], [], [group("alpha", "unfunded"), group("beta", "error")])
    assert n.action != FUNDING
