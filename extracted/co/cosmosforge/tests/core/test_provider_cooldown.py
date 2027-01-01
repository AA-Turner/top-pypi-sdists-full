from types import SimpleNamespace

from cosmosforge.core.providers import cooldown


def test_ratelimit_cooldown_applies_only_to_matching_model(tmp_path, monkeypatch):
    monkeypatch.setenv("COSMOSFORGE_ROOT", str(tmp_path))
    monkeypatch.setattr(cooldown.time, "time", lambda: 100)
    monkeypatch.setattr(cooldown.random, "uniform", lambda *_: 1)
    slept = []
    monkeypatch.setattr(cooldown.time, "sleep", slept.append)
    limited = SimpleNamespace(status="error", details=["ApiRateLimitError status 429 Retry-After: 55"])
    cooldown.observe("DeepSeek-V4.1-Flash-1214", limited)
    cooldown.wait("DeepSeek-V4.1-Flash-1017")
    cooldown.wait("DeepSeek-V4.1-Flash-1214")
    assert slept == [56]
