from cosmosforge.core.k8s.jobs import reviewer_images


def test_tbs_overrides_only_the_agent_image():
    config = {"rubric_images": {
        "agent": "rubric:v1", "tbs_agent": "tbs:v1",
        "verifier": "guarded:v1", "guarded": ["guarded:v1"], "harnesses": ["codex"],
    }}
    assert reviewer_images(config) == config["rubric_images"]
    assert reviewer_images(config, tbs=True) == {**config["rubric_images"], "agent": "tbs:v1"}
    assert config["rubric_images"]["agent"] == "rubric:v1"


def test_tbs_keeps_the_review_image_when_no_override_is_configured():
    config = {"rubric_images": {"agent": "rubric:v1"}}
    assert reviewer_images(config, tbs=True) == config["rubric_images"]
