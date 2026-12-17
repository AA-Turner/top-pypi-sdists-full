import asyncio
import os
import sys

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

import superdoc.presets.core as core_module  # noqa: E402
import superdoc.tools_api as tools_api  # noqa: E402
from superdoc import SuperDocError, create_agent_toolkit, define_action, register_preset, unregister_preset  # noqa: E402

PROVIDERS = ('openai', 'anthropic', 'vercel', 'generic')
UNADVERTISED_CANDIDATES = (
    'superdoc_execute_code',
    'agent_apply',
    'agent_verify',
    'agent_operation',
    'superdoc_api_call',
    'not_a_tool',
)


def _cli_available() -> bool:
    if os.environ.get('SUPERDOC_CLI_BIN'):
        return True
    try:
        from superdoc.embedded_cli import resolve_embedded_cli_path

        resolve_embedded_cli_path()
        return True
    except Exception:  # noqa: BLE001 — no binary on this platform/CI stage
        return False


requires_host = pytest.mark.skipif(not _cli_available(), reason='SuperDoc CLI binary unavailable')


def _tool(provider, name):
    if provider == 'openai':
        return {'type': 'function', 'function': {'name': name, 'parameters': {'type': 'object'}}}
    return {'name': name, 'parameters': {'type': 'object'}}


def _names(tools):
    return [(tool.get('function') or tool)['name'] for tool in tools]


class _RecordingPreset:
    def __init__(self, preset_id, base_tools, supports_execute_code=True):
        self.id = preset_id
        self.description = 'fake'
        self.supports_cache_control = True
        self.base_tools = base_tools
        self.supports_execute_code = supports_execute_code
        self.dispatched = []
        self.tool_kwargs = []

    def get_tools(self, provider, *, cache=False, **kwargs):
        self.tool_kwargs.append(kwargs)
        names = list(self.base_tools)
        if kwargs.get('allow_execute_code') and self.supports_execute_code:
            names.append('superdoc_execute_code')
        return {'tools': [_tool(provider, name) for name in names], 'cacheStrategy': 'disabled'}

    def get_catalog(self):
        return {'tools': []}

    def get_system_prompt(self, **_kwargs):
        return 'PROMPT'

    def get_mcp_prompt(self):
        return 'MCP'

    def dispatch(self, document_handle, tool_name, args=None, invoke_options=None, **_policy):
        self.dispatched.append((tool_name, args))
        return {'ran': tool_name}

    async def dispatch_async(self, document_handle, tool_name, args=None, invoke_options=None, **_policy):
        return self.dispatch(document_handle, tool_name, args, invoke_options)


FAKE_PRESETS = {
    'core': ('superdoc_inspect', 'superdoc_perform_action'),
    'full': ('superdoc_inspect', 'superdoc_perform_action', 'superdoc_api_search', 'superdoc_api_call'),
    'legacy': ('superdoc_search', 'superdoc_edit'),
}


def _install(monkeypatch, preset):
    monkeypatch.setattr(tools_api, 'get_preset', lambda preset_id=None: preset)


def _assert_refused(error, tool_name, preset_id, advertised):
    assert error.code == 'TOOL_DISPATCH_NOT_FOUND'
    assert error.details == {
        'toolName': tool_name,
        'preset': preset_id,
        'availableTools': advertised,
        'reason': 'not-advertised',
    }


@pytest.mark.parametrize('provider', PROVIDERS)
@pytest.mark.parametrize('preset_id', sorted(FAKE_PRESETS))
def test_toolkit_refuses_every_unadvertised_tool(monkeypatch, preset_id, provider):
    preset = _RecordingPreset(preset_id, FAKE_PRESETS[preset_id])
    _install(monkeypatch, preset)
    kit = create_agent_toolkit({'provider': provider, 'preset': preset_id})
    advertised = _names(kit['tools'])
    for tool_name in UNADVERTISED_CANDIDATES:
        if tool_name in advertised:
            continue
        with pytest.raises(SuperDocError) as sync_error:
            kit['dispatch'](object(), tool_name, {'code': 'return 1'})
        _assert_refused(sync_error.value, tool_name, preset_id, advertised)
        with pytest.raises(SuperDocError) as async_error:
            asyncio.run(kit['dispatch_async'](object(), tool_name, {'code': 'return 1'}))
        _assert_refused(async_error.value, tool_name, preset_id, advertised)
    assert preset.dispatched == []
    assert kit['dispatch'](object(), advertised[0], {}) == {'ran': advertised[0]}


def test_real_legacy_toolkit_refuses_unadvertised_tools():
    kit = create_agent_toolkit({'provider': 'generic', 'preset': 'legacy'})
    advertised = _names(kit['tools'])
    assert 'superdoc_execute_code' not in advertised
    for tool_name in ('superdoc_execute_code', 'agent_apply'):
        with pytest.raises(SuperDocError) as error:
            kit['dispatch'](object(), tool_name, {})
        _assert_refused(error.value, tool_name, 'legacy', advertised)


@pytest.fixture
def fake_base():
    base = _RecordingPreset('toolkit-surface-fake-base', FAKE_PRESETS['core'])
    register_preset(base)
    yield base
    unregister_preset(base.id)


def _note_action():
    return define_action(
        name='demo.note',
        description='Add a note paragraph.',
        steps=[{'action': 'insert_paragraphs', 'args': {'texts': ['note']}}],
    )


def test_custom_actions_toolkit_refuses_unadvertised_tools(fake_base):
    kit = create_agent_toolkit({'provider': 'openai', 'base': fake_base.id, 'customActions': [_note_action()]})
    advertised = _names(kit['tools'])
    for tool_name in UNADVERTISED_CANDIDATES:
        with pytest.raises(SuperDocError) as error:
            kit['dispatch'](object(), tool_name, {'code': 'return 1'})
        _assert_refused(error.value, tool_name, 'custom_superdoc_preset', advertised)
    assert fake_base.dispatched == []


def test_custom_actions_toolkit_keeps_execute_code_behind_the_opt_in(fake_base):
    kit = create_agent_toolkit({
        'provider': 'openai', 'base': fake_base.id, 'customActions': [_note_action()], 'allowExecuteCode': True,
    })
    assert 'superdoc_execute_code' in _names(kit['tools'])
    assert fake_base.tool_kwargs[-1] == {'allow_execute_code': True}
    assert kit['dispatch'](object(), 'superdoc_execute_code', {'code': 'return 1'}) == {
        'ran': 'superdoc_execute_code',
    }


@pytest.mark.parametrize('key', ['allowExecuteCode', 'allow_execute_code'])
def test_allow_execute_code_advertises_and_dispatches(monkeypatch, key):
    preset = _RecordingPreset('core', FAKE_PRESETS['core'])
    _install(monkeypatch, preset)
    kit = create_agent_toolkit({'provider': 'anthropic', 'preset': 'core', key: True})
    assert preset.tool_kwargs == [{'allow_execute_code': True}]
    assert _names(kit['tools'])[-1] == 'superdoc_execute_code'
    assert kit['dispatch'](object(), 'superdoc_execute_code', {'code': 'return 1'}) == {
        'ran': 'superdoc_execute_code',
    }
    assert asyncio.run(kit['dispatch_async'](object(), 'superdoc_execute_code', {'code': 'return 1'})) == {
        'ran': 'superdoc_execute_code',
    }


@pytest.mark.parametrize('value', [None, False, 'true', 1])
def test_only_true_opts_in(monkeypatch, value):
    preset = _RecordingPreset('core', FAKE_PRESETS['core'])
    _install(monkeypatch, preset)
    kit = create_agent_toolkit({'provider': 'openai', 'preset': 'core', 'allowExecuteCode': value})
    assert preset.tool_kwargs == [{}]
    assert 'superdoc_execute_code' not in _names(kit['tools'])
    with pytest.raises(SuperDocError) as error:
        kit['dispatch'](object(), 'superdoc_execute_code', {'code': 'return 1'})
    assert error.value.details['reason'] == 'not-advertised'
    assert preset.dispatched == []


def test_opt_in_fails_when_the_preset_cannot_advertise_the_tool(monkeypatch):
    _install(monkeypatch, _RecordingPreset('legacy', FAKE_PRESETS['legacy'], supports_execute_code=False))
    with pytest.raises(SuperDocError) as error:
        create_agent_toolkit({'provider': 'openai', 'preset': 'legacy', 'allowExecuteCode': True})
    assert error.value.code == 'INVALID_ARGUMENT'
    assert error.value.details == {'allowExecuteCode': True, 'preset': 'legacy'}


class _RecordingRuntime:
    def __init__(self):
        self.calls = []

    def invoke(self, operation_id, params=None, **_kwargs):
        self.calls.append((operation_id, dict(params or {})))
        return {'tools': [], 'cacheStrategy': 'disabled'}

    def dispose(self):
        pass


def test_core_get_tools_forwards_only_a_true_opt_in_to_the_host(monkeypatch):
    runtime = _RecordingRuntime()
    monkeypatch.setattr(core_module, '_stateless_runtime', lambda: runtime)
    for value in (False, 'false', 'true', 1, None):
        core_module._core_get_tools('openai', allow_execute_code=value)
    core_module._core_get_tools('openai', allow_execute_code=True)
    assert [params.get('allowExecuteCode') for _, params in runtime.calls] == [None] * 5 + [True]


class _DispatchRuntime:
    def __init__(self):
        self.calls = []

    def invoke(self, operation_id, params=None, **_kwargs):
        self.calls.append((operation_id, dict(params or {})))
        return {'result': {'ok': True}}


def _bound_document():
    from types import SimpleNamespace

    from superdoc.client import _BoundSyncRuntime

    runtime = _DispatchRuntime()
    return runtime, SimpleNamespace(_bound_runtime=_BoundSyncRuntime(runtime, 'surface-session'))


@pytest.mark.parametrize('value', [None, False, 'true', 1])
def test_standalone_dispatch_does_not_forward_a_non_true_opt_in(value):
    from superdoc import dispatch_superdoc_tool, get_preset

    runtime, document = _bound_document()
    kwargs = {} if value is None else {'allow_execute_code': value}
    dispatch_superdoc_tool(document, 'superdoc_execute_code', {'code': 'return 1'}, preset='core', **kwargs)
    get_preset('core').dispatch(document, 'superdoc_execute_code', {'code': 'return 1'}, **kwargs)
    assert [params.get('allowExecuteCode') for _, params in runtime.calls] == [None, None]


def test_standalone_dispatch_forwards_a_true_opt_in():
    from superdoc import dispatch_superdoc_tool, dispatch_superdoc_tool_async

    runtime, document = _bound_document()
    dispatch_superdoc_tool(document, 'superdoc_execute_code', {'code': 'return 1'}, preset='core',
                           allow_execute_code=True)
    asyncio.run(dispatch_superdoc_tool_async(document, 'superdoc_execute_code', {'code': 'return 1'},
                                             preset='core', allow_execute_code=True))
    assert [params.get('allowExecuteCode') for _, params in runtime.calls] == [True, True]


def test_toolkit_refuses_non_string_tool_names(monkeypatch):
    preset = _RecordingPreset('core', FAKE_PRESETS['core'])
    _install(monkeypatch, preset)
    kit = create_agent_toolkit({'provider': 'openai', 'preset': 'core'})
    for tool_name in ({'toString': None}, 42, None, ['superdoc_inspect']):
        with pytest.raises(SuperDocError) as error:
            kit['dispatch'](object(), tool_name, {})
        assert error.value.code == 'TOOL_DISPATCH_NOT_FOUND'
        assert str(error.value) == (
            'The tool name must be a string. This toolkit provides: superdoc_inspect, superdoc_perform_action.'
        )
        assert error.value.details['toolName'] is None
    assert preset.dispatched == []


def test_toolkit_keeps_the_preset_it_was_built_with():
    original = _RecordingPreset('toolkit-binding-probe', FAKE_PRESETS['core'])
    replacement = _RecordingPreset('toolkit-binding-probe', FAKE_PRESETS['core'])
    register_preset(original)
    try:
        kit = create_agent_toolkit({'provider': 'openai', 'preset': original.id})
        register_preset(replacement)
        kit['dispatch'](object(), 'superdoc_inspect', {})
        assert original.dispatched == [('superdoc_inspect', {})]
        assert replacement.dispatched == []
    finally:
        unregister_preset(original.id)


def _host_doc(client):
    return client.open({})


def _text(doc):
    return ' '.join(block.get('text') or '' for block in doc.blocks.list({'includeText': True, 'limit': 50})['blocks'])


MARKER = 'PY_EXECUTE_CODE_MARKER'
CODE = f"doc.create.paragraph({{ text: '{MARKER}' }}); return 40 + 2;"


@requires_host
@pytest.mark.parametrize('opt_in', [None, False, True])
def test_real_host_toolkit_and_standalone_dispatch(opt_in):
    from superdoc import SuperDocClient, dispatch_superdoc_tool

    toolkit_input = {'provider': 'openai', 'preset': 'core'}
    if opt_in is not None:
        toolkit_input['allowExecuteCode'] = opt_in
    kit = create_agent_toolkit(toolkit_input)
    dispatch_kwargs = {} if opt_in is None else {'allow_execute_code': opt_in}
    with SuperDocClient() as client:
        doc = _host_doc(client)
        try:
            if opt_in is True:
                assert _names(kit['tools'])[-1] == 'superdoc_execute_code'
                assert kit['dispatch'](doc, 'superdoc_execute_code', {'code': CODE})['result'] == 42
                result = dispatch_superdoc_tool(doc, 'superdoc_execute_code', {'code': CODE},
                                                preset='core', **dispatch_kwargs)
                assert result['result'] == 42, result
                assert _text(doc).count(MARKER) == 2
            else:
                assert 'superdoc_execute_code' not in _names(kit['tools'])
                with pytest.raises(SuperDocError) as refused:
                    kit['dispatch'](doc, 'superdoc_execute_code', {'code': CODE})
                assert refused.value.details['reason'] == 'not-advertised'
                for tool_name, args in (
                    ('superdoc_execute_code', {'code': CODE}),
                    ('agent_operation', {'operationId': 'doc.executeCode', 'args': {'code': CODE}}),
                    ('agent_apply', {'plan': {'intent': 'x', 'steps': [
                        {'kind': 'apply', 'operationId': 'doc.executeCode', 'args': {'code': CODE}}]}}),
                    ('agent_operation', {'operationId': 'doc.preset.dispatch', 'args': {
                        'toolName': 'superdoc_execute_code', 'args': {'code': CODE}}}),
                ):
                    with pytest.raises(SuperDocError) as error:
                        dispatch_superdoc_tool(doc, tool_name, args, preset='core', **dispatch_kwargs)
                    assert error.value.code == 'INVALID_ARGUMENT', tool_name
                    assert error.value.details['reason'] == 'execute-code-not-allowed', tool_name
                read = {'operationId': 'doc.preset.getTools', 'args': {'provider': 'generic'}}
                try:
                    dispatch_superdoc_tool(doc, 'agent_operation', read, preset='core', **dispatch_kwargs)
                except SuperDocError as error:
                    assert (error.details or {}).get('reason') != 'execute-code-not-allowed'
                assert MARKER not in _text(doc)
        finally:
            doc.close({'discard': True})


@requires_host
def test_real_host_refuses_the_opt_in_where_the_tool_cannot_run():
    for toolkit_input in (
        {'provider': 'openai', 'preset': 'core', 'allowExecuteCode': True, 'enforceChangeMode': 'tracked'},
        {'provider': 'openai', 'preset': 'full', 'allowExecuteCode': True},
        {'provider': 'openai', 'preset': 'legacy', 'allowExecuteCode': True},
    ):
        with pytest.raises(SuperDocError) as error:
            create_agent_toolkit(toolkit_input)
        assert error.value.code == 'INVALID_ARGUMENT', toolkit_input


@requires_host
def test_real_host_raw_getter_requires_a_true_opt_in():
    from superdoc import get_preset

    for value in ('false', 'true', 1, False):
        tools = get_preset('core').get_tools('openai', allow_execute_code=value)['tools']
        assert 'superdoc_execute_code' not in _names(tools), value
    tools = get_preset('core').get_tools('openai', allow_execute_code=True)['tools']
    assert _names(tools)[-1] == 'superdoc_execute_code'


class _StrictPreset:
    id = 'toolkit-strict-preset'
    description = 'fake'
    supports_cache_control = True

    def get_tools(self, provider, *, cache=False, exclude_actions=None):
        return {'tools': [_tool(provider, 'superdoc_inspect')], 'cacheStrategy': 'disabled'}

    def get_catalog(self):
        return {'tools': []}

    def get_system_prompt(self, *, exclude_actions=None):
        return 'PROMPT'

    def get_mcp_prompt(self):
        return 'MCP'

    def dispatch(self, document_handle, tool_name, args=None, invoke_options=None, *, exclude_actions=None):
        return {'ran': tool_name}

    async def dispatch_async(self, document_handle, tool_name, args=None, invoke_options=None, *,
                             exclude_actions=None):
        return {'ran': tool_name}


def test_presets_without_the_option_refuse_the_opt_in_with_invalid_argument():
    from superdoc import choose_tools, dispatch_superdoc_tool, dispatch_superdoc_tool_async

    strict = _StrictPreset()
    register_preset(strict)
    try:
        attempts = (
            lambda: choose_tools({'provider': 'openai', 'preset': strict.id, 'allowExecuteCode': True}),
            lambda: create_agent_toolkit({'provider': 'openai', 'preset': strict.id, 'allowExecuteCode': True}),
            lambda: create_agent_toolkit({
                'provider': 'openai', 'base': strict.id, 'customActions': [_note_action()], 'allowExecuteCode': True,
            }),
            lambda: dispatch_superdoc_tool(object(), 'superdoc_inspect', {}, preset=strict.id,
                                           allow_execute_code=True),
            lambda: asyncio.run(dispatch_superdoc_tool_async(object(), 'superdoc_inspect', {}, preset=strict.id,
                                                             allow_execute_code=True)),
        )
        for attempt in attempts:
            with pytest.raises(SuperDocError) as error:
                attempt()
            assert error.value.code == 'INVALID_ARGUMENT'
            assert error.value.details == {'allowExecuteCode': True, 'preset': strict.id}
        assert dispatch_superdoc_tool(object(), 'superdoc_inspect', {}, preset=strict.id) == {
            'ran': 'superdoc_inspect',
        }
    finally:
        unregister_preset(strict.id)


class _AdvertiseOnlyPreset(_StrictPreset):
    id = 'toolkit-advertise-only-preset'

    def get_tools(self, provider, *, cache=False, exclude_actions=None, allow_execute_code=False):
        names = ['superdoc_inspect'] + (['superdoc_execute_code'] if allow_execute_code is True else [])
        return {'tools': [_tool(provider, name) for name in names], 'cacheStrategy': 'disabled'}


@pytest.mark.parametrize('custom_actions', [False, True])
def test_toolkit_refuses_the_opt_in_when_dispatch_cannot_take_it(custom_actions):
    preset = _AdvertiseOnlyPreset()
    register_preset(preset)
    try:
        toolkit_input = {'provider': 'openai', 'preset': preset.id, 'allowExecuteCode': True}
        if custom_actions:
            toolkit_input = {**toolkit_input, 'base': preset.id, 'customActions': [_note_action()]}
        with pytest.raises(SuperDocError) as error:
            create_agent_toolkit(toolkit_input)
        assert error.value.code == 'INVALID_ARGUMENT'
        assert error.value.details == {'allowExecuteCode': True, 'preset': preset.id}
    finally:
        unregister_preset(preset.id)


@requires_host
def test_real_host_custom_toolkit_dispatches_with_an_excluded_custom_action_and_the_opt_in():
    from superdoc import SuperDocClient

    kit = create_agent_toolkit({
        'provider': 'openai',
        'customActions': [_note_action()],
        'excludeActions': ['demo.note'],
        'allowExecuteCode': True,
    })
    assert 'superdoc_execute_code' in _names(kit['tools'])
    with SuperDocClient() as client:
        doc = _host_doc(client)
        try:
            assert kit['dispatch'](doc, 'superdoc_inspect', {'countsOnly': True}) is not None
        finally:
            doc.close({'discard': True})
