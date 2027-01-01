import asyncio
import json

import httpx
import pytest
from fastapi.testclient import TestClient

from cosmosforge.core.providers.anthropic.messages import messages_to_chat, chat_to_events
from cosmosforge.core.providers.qwen import qwen_app, QWEN_MODEL, QWEN_UPSTREAM_MODEL
from cosmosforge.core.environment.harbor_settings import rollout_settings, validate_harness


def test_tool_history_and_choice():
    value = messages_to_chat({'max_tokens': 100, 'system': [{'type': 'text', 'text': 'system'}],
        'messages': [
            {'role': 'assistant', 'content': [{'type': 'tool_use', 'id': 'call_1', 'name': 'Bash', 'input': {'command': 'pwd'}}]},
            {'role': 'user', 'content': [{'type': 'tool_result', 'tool_use_id': 'call_1', 'content': '/app'}]}],
        'tools': [{'name': 'Bash', 'input_schema': {'type': 'object'}}],
        'tool_choice': {'type': 'tool', 'name': 'Bash', 'disable_parallel_tool_use': True}})
    assert value['messages'][1]['tool_calls'][0]['id'] == 'call_1'
    assert json.loads(value['messages'][1]['tool_calls'][0]['function']['arguments']) == {'command': 'pwd'}
    assert value['messages'][2] == {'role': 'tool', 'tool_call_id': 'call_1', 'content': '/app'}
    assert value['tool_choice']['function']['name'] == 'Bash'
    assert value['parallel_tool_calls'] is False


def test_auth_model_rewrite_and_nonstream_response():
    sent = []
    async def send(client, url, **kwargs):
        sent.append((url, kwargs))
        return httpx.Response(200, json={'id': 'chat-1', 'choices': [{'message': {
            'content': None, 'tool_calls': [{'id': 'call-1', 'function': {'name': 'Bash', 'arguments': '{"command":"pwd"}'}}]},
            'finish_reason': 'tool_calls'}], 'usage': {'prompt_tokens': 20, 'completion_tokens': 8,
                                                       'prompt_tokens_details': {'cached_tokens': 12}}})
    app = qwen_app('upstream-secret', client_key='local-token', upstream_base='https://qwen.test/v1', ca_pem=None, send=send, anthropic=True)
    with TestClient(app) as c:
        payload = {'model': QWEN_MODEL, 'max_tokens': 100, 'messages': [{'role': 'user', 'content': 'hello'}]}
        assert c.post('/v1/messages', json=payload).status_code == 401
        r = c.post('/v1/messages', json=payload, headers={'x-api-key': 'local-token'})
    assert r.status_code == 200
    assert r.json()['content'][0]['input'] == {'command': 'pwd'}
    assert r.json()['stop_reason'] == 'tool_use'
    assert r.json()['usage']['input_tokens'] == 8
    assert r.json()['usage']['cache_read_input_tokens'] == 12
    assert sent[0][1]['payload']['model'] == QWEN_UPSTREAM_MODEL
    assert sent[0][1]['payload']['chat_template_kwargs'] == {'enable_thinking': False}
    assert sent[0][1]['headers']['Authorization'] == 'Bearer upstream-secret'


def events(chunks, *, record_usage=None):
    class Response:
        async def aiter_lines(self):
            for chunk in chunks:
                yield 'data: ' + json.dumps(chunk)
            yield 'data: [DONE]'
    async def run():
        return [json.loads(e.split('data: ', 1)[1]) async for e in
                chat_to_events(Response(), QWEN_MODEL, record_usage=record_usage)]
    return asyncio.run(run())


def test_fragmented_tools_and_usage():
    recorded = []
    result = events([
        {'choices': [{'delta': {'tool_calls': [{'index': 0, 'id': 'call-1', 'function': {'name': 'Bash', 'arguments': '{"com'}}]}}]},
        {'choices': [{'delta': {'tool_calls': [{'index': 0, 'function': {'arguments': 'mand":"pwd"}'}}]}}]},
        {'choices': [{'delta': {}, 'finish_reason': 'tool_calls'}]},
        {'choices': [], 'usage': {'prompt_tokens': 20, 'completion_tokens': 8}}],
        record_usage=recorded.append)
    assert result[1]['content_block']['name'] == 'Bash'
    assert ''.join(e['delta']['partial_json'] for e in result if e['type'] == 'content_block_delta') == '{"command":"pwd"}'
    assert result[-2]['delta']['stop_reason'] == 'tool_use'
    assert result[-2]['usage']['output_tokens'] == 8
    assert result[-1]['type'] == 'message_stop'
    assert recorded == [{'prompt_tokens': 20, 'completion_tokens': 8}]


def test_truncated_stream_is_not_success():
    result = events([{'choices': [{'delta': {'content': 'partial'}}]}])
    assert result[-1]['type'] == 'error'
    assert not any(e['type'] == 'message_stop' for e in result)


def test_claude_qwen_settings_need_no_kimi_credential(tmp_path, monkeypatch):
    monkeypatch.delenv('METTO_KIMI_API_KEY', raising=False)
    monkeypatch.delenv('BINGXING_KIMI_API_KEY', raising=False)
    assert validate_harness('claude-code', QWEN_MODEL) == QWEN_MODEL
    settings = rollout_settings(tmp_path, 'claude-code', QWEN_MODEL, 'http://bridge', client_key='local-token')
    assert settings['env']['ANTHROPIC_API_KEY'] == 'local-token'
    assert settings['env']['ANTHROPIC_BASE_URL'] == 'http://bridge'
    assert settings['env']['CLAUDE_CODE_AUTO_COMPACT_WINDOW'] == '900000'
    assert settings['env']['CLAUDE_CODE_MAX_OUTPUT_TOKENS'] == '32000'
    with pytest.raises(ValueError, match='pi or claude-code'):
        validate_harness('codex', QWEN_MODEL)


def test_k8s_standalone_bridge_and_settings(tmp_path, monkeypatch):
    from cosmosforge.core.k8s.model import model_settings, start_bridge
    monkeypatch.setenv('QWEN_API_KEY', 'upstream-test-key')
    monkeypatch.setenv('COSMOSFORGE_QWEN_BASE_URL', 'https://qwen.test/v1')
    monkeypatch.delenv('COSMOSFORGE_QWEN_CA_FILE', raising=False)
    spec, config = model_settings({'model_bridge': {'image': 'bridge'}}, tmp_path, 'claude-code', QWEN_MODEL)
    assert spec['env']['ANTHROPIC_BASE_URL'] == 'http://127.0.0.1:18081'
    assert spec['env']['CLAUDE_CODE_AUTO_COMPACT_WINDOW'] == '900000'
    assert spec['env']['CLAUDE_CODE_MAX_OUTPUT_TOKENS'] == '32000'
    uploads = []
    async def call(args, **kwargs):
        if 'data' in kwargs:
            uploads.append(json.loads(kwargs['data']))
        return 0, b'', b''
    asyncio.run(start_bridge(call, 'pod', config))
    envelope = uploads[0]
    namespace = {'__name__': 'standalone_test'}
    exec(compile(envelope['script'], 'bridge.py', 'exec'), namespace)
    app = namespace['qwen_app']('key', client_key='client', upstream_base='https://qwen.test/v1',
                                 ca_pem=None, send=None, anthropic=True)
    assert '/v1/messages' in [route.path for route in app.routes]
    assert envelope['settings']['harness'] == 'claude-code'
