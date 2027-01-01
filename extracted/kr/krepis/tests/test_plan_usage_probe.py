"""An idle plan whose use the router cannot tell must not look healthy."""
from __future__ import annotations

import json
from pathlib import Path
from unittest.mock import Mock

import pytest
import requests
from nousergon_lib import fleet_check_result
from requests.structures import CaseInsensitiveDict

from krepis import alert_tiers, alerts, secrets
from krepis.router_host.settings import CLAUDE_PLAN, CHATGPT_PLAN, PLANS, PLAN_USAGE_HEADER
from krepis.router_probes import plan_usage
from krepis.router_probes.funded_depth import CONFIRM_AFTER_S

from .test_host_jobs import document, write

OFFER = b'{"data":[{"id":"example"}]}'


def header(*, claude: object = True, chatgpt: object = False) -> str:
    return json.dumps({CLAUDE_PLAN: {"open": claude}, CHATGPT_PLAN: {"open": chatgpt, "resets_at": "2030-01-14T04:00:00Z"}})


def answer(usage: str | None = header(), *, body: bytes = OFFER, status: int = 200) -> requests.Response:
    response = requests.Response()
    response.status_code = status
    response._content = body
    response.headers = CaseInsensitiveDict({PLAN_USAGE_HEADER.title(): usage} if usage is not None else {})
    return response


class Probe:
    def __init__(self, config: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        self.config = config
        self.steps: list[object] = []
        self.publish = Mock(return_value="check-uri")
        self.alert = Mock(return_value=alerts.PublishResult(telegram=alerts.ChannelResult(ok=True), tier="page"))
        self.responses: list[requests.Response | Exception] = []
        self.secret = Mock(return_value="sk-LEAKED")
        monkeypatch.setattr(secrets, "get_secret", self.secret)
        monkeypatch.setattr(alerts, "publish", self.alert)
        monkeypatch.setattr(alert_tiers, "resolve_tier", lambda *_: alert_tiers.TierDecision(tier="page", reason="test"))
        monkeypatch.setattr(fleet_check_result, "emit", self.publish)
        monkeypatch.setattr(plan_usage.time, "sleep", self.steps.append)

        def send(session: requests.Session, request: requests.PreparedRequest, **kwargs: object) -> requests.Response:
            settings = document()["router_probes"]
            assert (request.method, request.url) == ("GET", f"{settings['router_url']}/v1/models")
            assert request.headers["Authorization"] == "Bearer sk-LEAKED"
            assert not session.trust_env and kwargs["allow_redirects"] is False
            self.steps.append("read")
            response = self.responses.pop(0)
            if isinstance(response, Exception):
                raise response
            return response

        monkeypatch.setattr(requests.Session, "send", send)

    def run(self, *responses: requests.Response | Exception, dry_run: bool = False) -> int:
        self.responses = list(responses)
        code = plan_usage.main(["--config", str(self.config), *(["--dry-run"] if dry_run else [])])
        assert not self.responses
        assert self.steps == (["read"] if len(responses) == 1 else ["read", CONFIRM_AFTER_S, "read"])
        self.secret.assert_called_with(document()["router_probes"]["router_credential_secret"], required=True)
        return code

    def check(self, status: str, findings: set[str], *, unmeasured: set[str] | None = None) -> None:
        self.publish.assert_called_once()
        (check,), _ = self.publish.call_args
        assert check["check_id"] == plan_usage.CHECK_ID
        assert check["status"] == status
        assert check["cadence_minutes"] == 60
        assert {finding["key"] for finding in check["findings"]} == findings
        coverage = check["coverage"]
        assert coverage["owed"] == len(PLANS) and coverage["ok"] == len(PLANS.keys() - findings)
        assert set(coverage["unmeasured"]) == (unmeasured or set())
        assert "LEAKED" not in repr(check)

    def told(self, plans: set[str]) -> None:
        self.alert.assert_called_once()
        (message,), options = self.alert.call_args
        assert {plan for plan in PLANS if plan in message} == plans
        assert options["identity_key"].endswith(":" + ",".join(sorted(plans)))
        assert "no new work starts" in options["impact"]
        assert all(word in options["action"] for word in ("plan_usage", "journal", "limits file", "meter", "record"))
        assert "LEAKED" not in repr(self.alert.call_args)


@pytest.fixture
def probe(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Probe:
    return Probe(write(tmp_path, document()), monkeypatch)


def test_a_closed_plan_with_known_use_is_not_an_outage(probe: Probe) -> None:
    usage = json.dumps({**json.loads(header()), "another-plan": {"open": None}})
    assert probe.run(answer(usage)) == 0
    probe.check("ok", set())
    probe.alert.assert_not_called()


@pytest.mark.parametrize(("usage", "unknown"), [
    (header(claude=None), {CLAUDE_PLAN}),
    (json.dumps({CHATGPT_PLAN: {"open": True}}), {CLAUDE_PLAN}),
    (header(claude="true"), {CLAUDE_PLAN}),
    (header(claude=1, chatgpt=None), set(PLANS)),
    (json.dumps({CLAUDE_PLAN: True, CHATGPT_PLAN: {}}), set(PLANS)),
    ("[]", set(PLANS)),
], ids=["null", "missing-plan", "string", "integer-and-null", "missing-open", "not-an-object"])
def test_persistent_unknown_use_alerts_once_for_only_the_affected_plans(probe: Probe, usage: str, unknown: set[str]) -> None:
    assert probe.run(answer(usage), answer(usage)) == 3
    probe.check("error", unknown)
    probe.told(unknown)


def test_a_plan_that_recovers_on_confirmation_does_not_alert(probe: Probe) -> None:
    assert probe.run(answer(header(chatgpt=None)), answer()) == 0
    probe.check("ok", set())
    probe.alert.assert_not_called()


@pytest.mark.parametrize("first", [answer(header(claude=None)), answer(status=503)], ids=["different-plan-unknown", "unreadable"])
def test_only_plans_unknown_on_confirmation_alert(probe: Probe, first: requests.Response) -> None:
    assert probe.run(first, answer(header(chatgpt=None))) == 3
    probe.check("error", {CHATGPT_PLAN})
    probe.told({CHATGPT_PLAN})


@pytest.mark.parametrize("bad", [
    answer(None),
    answer("{LEAKED"),
    answer(header().replace('"open": true', '"open": null, "open": true')),
    answer(header().replace('"open": true', '"open": NaN')),
    answer(body=b'{"data":[]}'),
    answer(body=b'{"data":[{"id":"good"},{}]}'),
    answer(body=b'{"data": ["LEAKED"'),
    answer(status=201),
    answer(status=302),
    answer(status=503),
    requests.Timeout("sk-LEAKED"),
], ids=["missing-header", "invalid-json", "repeated-key", "nan", "empty-list", "missing-id", "partial-list",
        "not-200", "redirect", "edge-unavailable", "timeout"])
def test_an_unreadable_response_cannot_leave_any_plan_measured(probe: Probe, bad: requests.Response | Exception,
                                                               capsys: pytest.CaptureFixture[str]) -> None:
    assert probe.run(answer(header(claude=None)), bad) == 2
    probe.check("error", set(PLANS), unmeasured=set(PLANS))
    probe.alert.assert_not_called()  # the failed job tells it
    assert "LEAKED" not in capsys.readouterr().err


def test_a_failed_first_read_does_not_hide_a_good_second_read(probe: Probe) -> None:
    assert probe.run(answer(status=503), answer()) == 0
    probe.check("ok", set())
    probe.alert.assert_not_called()


def test_two_failed_reads_fail_the_job_and_publish_unmeasured_plans(probe: Probe) -> None:
    assert probe.run(requests.Timeout("sk-LEAKED"), answer(status=503)) == 2
    probe.check("error", set(PLANS), unmeasured=set(PLANS))
    probe.alert.assert_not_called()


def test_dry_run_neither_stores_a_check_nor_sends_an_alert(probe: Probe) -> None:
    unknown = answer(header(claude=None))
    assert probe.run(unknown, unknown, dry_run=True) == 3
    probe.publish.assert_not_called()
    probe.alert.assert_not_called()


def test_a_check_the_store_did_not_confirm_fails_the_job(probe: Probe) -> None:
    probe.publish.return_value = None
    assert probe.run(answer()) == 2
    probe.publish.assert_called_once()


def test_an_alert_no_channel_accepted_fails_the_job(probe: Probe) -> None:
    probe.alert.return_value = alerts.PublishResult(tier="page")
    unknown = answer(header(claude=None))
    assert probe.run(unknown, unknown) == 2
    probe.told({CLAUDE_PLAN})
    probe.publish.assert_called_once()
    (check,), _ = probe.publish.call_args
    assert check["status"] == "error" and "delivery of alert" in check["coverage"]["unmeasured"]
