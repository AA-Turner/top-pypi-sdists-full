import asyncio
import shlex
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock

from cosmosforge.core.agents.codex import StdinCodex
from harbor.agents.installed.codex import Codex


def test_large_prompt_uses_stdin_without_changing_contents(monkeypatch):
    prompt = ('quotes \' " $(touch /tmp/unwanted)\n中文\n' * 10000)
    saved = {}

    async def upload(local, remote):
        saved[remote] = Path(local).read_text()

    parent = AsyncMock(return_value='ok')
    monkeypatch.setattr(Codex, 'exec_as_agent', parent)
    agent = object.__new__(StdinCodex)
    environment = SimpleNamespace(upload_file=upload)
    command = 'CODEX_API_KEY= codex exec --json -- ' + shlex.quote(prompt) + ' 2>&1 </dev/null | tee /logs/codex.txt'
    assert asyncio.run(agent.exec_as_agent(environment, command, env={'KEY': 'local'})) == 'ok'
    sent = parent.call_args.kwargs['command']
    assert len(sent) < 250
    assert list(saved.values()) == [prompt]
    assert ' -- - 2>&1 <' in sent
    assert parent.call_args.kwargs['env'] == {'KEY': 'local'}


def test_setup_commands_unchanged(monkeypatch):
    parent = AsyncMock()
    monkeypatch.setattr(Codex, 'exec_as_agent', parent)
    agent = object.__new__(StdinCodex)
    asyncio.run(agent.exec_as_agent(None, 'mkdir -p /logs/agent'))
    assert parent.call_args.kwargs['command'] == 'mkdir -p /logs/agent'


def test_harbor_selects_stdin_adapter():
    from harbor.agents.factory import AgentFactory
    from harbor.models.trial.config import AgentConfig
    from cosmosforge.core.k8s.jobs import agent
    spec = agent({'harness': 'codex', 'model': 'deepseek-flash', 'kwargs': {}, 'env': {}})
    assert AgentFactory.get_agent_class_from_config(AgentConfig(**spec)) is StdinCodex
