import json
import os
import subprocess
import sys

from cosmosforge.core.rollouts import model_lookup


def test_shared_harbor_metadata_and_cost(monkeypatch):
    monkeypatch.setenv("LITELLM_LOCAL_MODEL_COST_MAP", "True")
    monkeypatch.delenv(model_lookup._SOCKET, raising=False)
    script = """
import json, logging, sys
from types import SimpleNamespace
from cosmosforge.core.rollouts.model_lookup import install
from harbor.cli.main import app
from harbor.trial.single_step import SingleStepTrial
from harbor.agents import agent_auth_resolution as auth, base, factory
from harbor.agents.installed import codex, claude_code
from harbor.models.trial.config import AgentConfig
install()
for name in ("claude-code", "codex", "pi"):
    factory.AgentFactory.run_preflight(
        AgentConfig(name=name, model_name="deepseek-flash"), skip_credential_checks=True)
agent = SimpleNamespace(model_name="gpt-4o-mini", logger=logging.getLogger())
models = [m.parse_model_name("deepseek-flash") for m in (base, factory, codex, auth)]
models.append(auth.parse_model_name("openai/gpt-4o-mini"))
models.append(auth.parse_model_name("raw", skip_model_parsing=True))
cost = codex.Codex._compute_cost_from_pricing
metrics = SimpleNamespace(prompt_tokens=500, completion_tokens=100, cached_tokens=20, extra={}, cost_usd=None)
steps = [SimpleNamespace(model_name=agent.model_name, metrics=metrics)]
total = claude_code.ClaudeCode._estimate_step_costs(agent, steps)
result = [models, auth._is_litellm_provider("openai"), cost(agent, 500, 100, 20, 0),
          cost(agent, 500, 100, 0, 0, "deepseek-flash"), total, vars(metrics)]
print(json.dumps([result, 'litellm' in sys.modules, open('/proc/self/status').read().split('RssAnon:')[1].split()[0]]))
"""

    def run():
        output = subprocess.check_output([sys.executable, "-c", script], text=True, timeout=60)
        return json.loads(output.splitlines()[-1])

    with model_lookup.serve():
        path = os.environ[model_lookup._SOCKET]
        shared, loaded, small = run()
        assert not loaded
    monkeypatch.setenv(model_lookup._SOCKET, path)
    fallback, loaded, large = run()
    assert loaded and fallback == shared and shared[2] > 0 and shared[4] > 0
    print("Runner RssAnon KiB (shared / fallback)", small, large)
