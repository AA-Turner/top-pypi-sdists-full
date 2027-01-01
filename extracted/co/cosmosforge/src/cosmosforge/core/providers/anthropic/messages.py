"""Translate Claude Code messages and tool exchanges without flattening history."""

import json
import uuid


def chat_content(blocks):
    if isinstance(blocks, str):
        return blocks
    output = []
    for block in blocks:
        kind = block.get('type')
        if kind == 'text':
            output.append({'type': 'text', 'text': block['text']})
        elif kind == 'image':
            source = block['source']
            url = (source['url'] if source['type'] == 'url' else
                   f"data:{source['media_type']};base64,{source['data']}")
            output.append({'type': 'image_url', 'image_url': {'url': url}})
        else:
            raise ValueError(f'Unsupported message content block: {kind}')
    return output


def messages_to_chat(payload):
    messages = []
    if system := payload.get('system'):
        messages.append({'role': 'system', 'content': chat_content(system)})
    for message in payload['messages']:
        role, content = message['role'], message['content']
        if isinstance(content, str):
            messages.append({'role': role, 'content': content})
            continue
        text, calls = [], []
        for block in content:
            if block['type'] == 'tool_use':
                calls.append({'id': block['id'], 'type': 'function', 'function': {
                    'name': block['name'], 'arguments': json.dumps(block['input'])}})
            elif block['type'] == 'tool_result':
                messages.append({'role': 'tool', 'tool_call_id': block['tool_use_id'],
                                 'content': chat_content(block.get('content', ''))})
            elif block['type'] not in {'thinking', 'redacted_thinking'}:
                text.append(block)
        if text or calls:
            value = {'role': role, 'content': chat_content(text) if text else None}
            if calls:
                value['tool_calls'] = calls
            messages.append(value)
    result = {'messages': messages, 'max_tokens': payload['max_tokens'],
              'stream': payload.get('stream', False)}
    for name in ('temperature', 'top_p'):
        if name in payload:
            result[name] = payload[name]
    if payload.get('stop_sequences'):
        result['stop'] = payload['stop_sequences']
    if tools := payload.get('tools'):
        result['tools'] = [{'type': 'function', 'function': {
            'name': tool['name'], 'description': tool.get('description', ''),
            'parameters': tool['input_schema']}} for tool in tools]
    if choice := payload.get('tool_choice'):
        kind = choice['type']
        result['tool_choice'] = ({'type': 'function', 'function': {'name': choice['name']}}
                                if kind == 'tool' else {'any': 'required'}.get(kind, kind))
        if choice.get('disable_parallel_tool_use'):
            result['parallel_tool_calls'] = False
    if result['stream']:
        result['stream_options'] = {'include_usage': True}
    return result


def message_usage(usage):
    cached = (usage.get('prompt_tokens_details') or {}).get('cached_tokens', 0)
    return {'input_tokens': max(0, usage.get('prompt_tokens', 0) - cached),
            'output_tokens': usage.get('completion_tokens', 0),
            'cache_read_input_tokens': cached, 'cache_creation_input_tokens': 0}


def stop_reason(reason):
    return {'tool_calls': 'tool_use', 'length': 'max_tokens', 'stop': 'end_turn'}.get(reason, 'end_turn')


def chat_to_message(payload, model):
    choice = payload['choices'][0]
    message = choice['message']
    blocks = []
    if message.get('content'):
        blocks.append({'type': 'text', 'text': message['content']})
    for call in message.get('tool_calls') or []:
        blocks.append({'type': 'tool_use', 'id': call['id'], 'name': call['function']['name'],
                       'input': json.loads(call['function']['arguments'])})
    return {'id': payload.get('id') or 'msg_' + uuid.uuid4().hex,
            'type': 'message', 'role': 'assistant', 'model': model, 'content': blocks,
            'stop_reason': stop_reason(choice.get('finish_reason')), 'stop_sequence': None,
            'usage': message_usage(payload.get('usage') or {})}


def sse(event, **data):
    return f'event: {event}\ndata: {json.dumps(dict(type=event, **data))}\n\n'


async def chat_to_events(response, model, *, record_usage=None):
    message = {'id': 'msg_' + uuid.uuid4().hex, 'type': 'message', 'role': 'assistant',
               'model': model, 'content': [], 'stop_reason': None, 'stop_sequence': None,
               'usage': message_usage({})}
    yield sse('message_start', message=message)
    indices, pending = {}, {}
    usage, finish = {}, None
    recorded = False
    async for line in response.aiter_lines():
        if not line.startswith('data:'):
            continue
        data = line[5:].strip()
        if data == '[DONE]':
            break
        chunk = json.loads(data)
        if chunk.get('error'):
            yield sse('error', error={'type': 'api_error', 'message': 'Qwen upstream stream failed'})
            return
        usage = chunk.get('usage') or usage
        # OpenAI-compatible servers send consolidated usage in a final
        # chunk with no choices. Save it before yielding back to the client.
        if record_usage and not recorded and not chunk.get('choices') and chunk.get('usage'):
            record_usage(chunk['usage'])
            recorded = True
        for choice in chunk.get('choices', []):
            delta = choice.get('delta') or {}
            finish = choice.get('finish_reason') or finish
            if delta.get('content'):
                if 'text' not in indices:
                    indices['text'] = len(indices)
                    yield sse('content_block_start', index=indices['text'],
                              content_block={'type': 'text', 'text': ''})
                yield sse('content_block_delta', index=indices['text'],
                          delta={'type': 'text_delta', 'text': delta['content']})
            for call in delta.get('tool_calls') or []:
                key = call['index']
                tool = pending.setdefault(key, {'id': '', 'name': '', 'arguments': ''})
                tool['id'] += call.get('id') or ''
                function = call.get('function') or {}
                tool['name'] += function.get('name') or ''
                tool['arguments'] += function.get('arguments') or ''
                if key not in indices and tool['id'] and tool['name']:
                    indices[key] = len(indices)
                    yield sse('content_block_start', index=indices[key], content_block={
                        'type': 'tool_use', 'id': tool['id'], 'name': tool['name'], 'input': {}})
                if key in indices and tool['arguments']:
                    yield sse('content_block_delta', index=indices[key], delta={
                        'type': 'input_json_delta', 'partial_json': tool['arguments']})
                    tool['arguments'] = ''
    if finish is None:
        yield sse('error', error={'type': 'api_error', 'message': 'Qwen stream ended before completion'})
        return
    if record_usage and not recorded and usage:
        record_usage(usage)
    for index in indices.values():
        yield sse('content_block_stop', index=index)
    yield sse('message_delta', delta={'stop_reason': stop_reason(finish), 'stop_sequence': None},
              usage=message_usage(usage))
    yield sse('message_stop')
