from pathlib import Path

SCRIPT = Path(__file__).parents[1] / "scripts" / "release-real-models.sh"


def test_release_real_models_runner_keeps_selection_and_retry_policy_together():
    source = SCRIPT.read_text()

    assert "tests/real_models/" in source
    assert "--ignore=tests/real_models/test_trace_search.py" in source
    assert '-m "(forall_workers or worker_independent) and not agent"' in source
    assert "tests/e2e/" not in source
    assert "--reruns 2" in source
    assert "--reruns-delay 120" in source
    assert '--only-rerun "RetryableProviderError"' in source


def test_the_agent_selection_names_its_agent_and_runs_only_agent_tests():
    source = SCRIPT.read_text()

    assert "PLATFORM_SKILL_AGENT=claude-code" in source
    assert '-m "agent"' in source


def test_the_bedrock_mint_is_required_unless_asked_to_be_optional():
    source = (Path(__file__).parents[1] / "scripts" / "export-bedrock-token.sh").read_text()

    assert "mint_bedrock_token.py --verify" in source
    assert "::add-mask::" in source
    assert "--optional" in source
