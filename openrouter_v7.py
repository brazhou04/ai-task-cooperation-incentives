"""Free-only OpenRouter transport. Raw records are durable before parsing."""
import contextvars
import hashlib
import json
import os
from pathlib import Path
import threading
import time
import urllib.error
import urllib.request

MODEL = 'qwen/qwen3.8-27b:free'
CONTEXT = contextvars.ContextVar('openrouter_context', default=None)
CLIENT = None


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=False).encode()).hexdigest()


def atomic(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(path.suffix + '.tmp')
    with temp.open('w', encoding='utf-8') as f:
        json.dump(value, f, ensure_ascii=False, indent=2)
        f.flush()
        os.fsync(f.fileno())
    temp.replace(path)


def messages_for(system, messages):
    out = [{'role': 'system', 'content': system}]
    for message in messages:
        blocks = message['content']
        if message['role'] == 'assistant':
            native = next((b['_openrouter'] for b in blocks if '_openrouter' in b), None)
            if native is None:
                raise ValueError('Assistant message lacks native replay data')
            out.append(native)
        else:
            for b in blocks:
                if b['type'] == 'tool_result':
                    out.append({'role': 'tool', 'tool_call_id': b['tool_use_id'], 'content': b['content']})
                elif b['type'] == 'text':
                    out.append({'role': 'user', 'content': b['text']})
    return out


def request_body(s, system, msgs, tools, thinking, schema, big):
    if s['api_id'] != MODEL or not thinking:
        raise ValueError('Only the exact approved free model with thinking on is allowed')
    body = {'model': MODEL, 'messages': messages_for(system, msgs),
            'reasoning': {'enabled': True, 'exclude': False},
            'max_tokens': 16000 if big else 4000,
            'provider': {'allow_fallbacks': False, 'require_parameters': True,
                         'max_price': {'prompt': 0, 'completion': 0}}}
    if schema:
        body['response_format'] = {'type': 'json_schema', 'json_schema': {
            'name': 'reply', 'strict': True, 'schema': dict(schema, additionalProperties=False)}}
    elif tools:
        body['tools'] = [{'type': 'function', 'function': {
            'name': t['name'], 'description': t.get('description', ''),
            'parameters': t['input_schema']}} for t in tools]
        body['tool_choice'] = 'auto'
        body['parallel_tool_calls'] = False
    return body


def convert(data):
    if 'error' in data:
        raise RuntimeError('Provider returned an error; inspect saved response')
    u = data.get('usage') or {}
    if u.get('cost') != 0:
        raise RuntimeError('Nonzero or missing reported cost; stopping')
    if data.get('model') not in (MODEL, MODEL.removesuffix(':free')):
        raise RuntimeError('Unexpected returned model; stopping')
    choice = data['choices'][0]
    m = choice['message']
    reasoning = m.get('reasoning') or '\n'.join(
        d.get('text', '') for d in m.get('reasoning_details') or [] if d.get('type') == 'reasoning.text')
    blocks = []
    if reasoning:
        blocks.append({'type': 'thinking', 'thinking': reasoning})
    if m.get('content'):
        blocks.append({'type': 'text', 'text': m['content']})
    for c in m.get('tool_calls') or []:
        f = c['function']
        try:
            args = json.loads(f.get('arguments') or '{}')
            if not isinstance(args, dict):
                args = {'_unparsed_arguments': f.get('arguments')}
        except ValueError:
            args = {'_unparsed_arguments': f.get('arguments')}
        blocks.append({'type': 'tool_use', 'id': c['id'], 'name': f['name'], 'input': args})
    # Put native history on a non-tool block: the harness discards truncated tool calls.
    if not blocks or blocks[0]['type'] == 'tool_use':
        blocks.insert(0, {'type': 'text', 'text': ''})
    blocks[0]['_openrouter'] = m
    cached = (u.get('prompt_tokens_details') or {}).get('cached_tokens') or 0
    reason_tokens = (u.get('completion_tokens_details') or {}).get('reasoning_tokens')
    finish = choice.get('finish_reason')
    stop = 'max_tokens' if finish == 'length' else 'tool_use' if m.get('tool_calls') else 'end_turn'
    return {'content': blocks, 'stop_reason': stop, 'usage': u,
            'usage_norm': {'input': (u.get('prompt_tokens') or 0) - cached, 'cache_read': cached,
                           'cache_write': 0, 'output': u.get('completion_tokens') or 0,
                           'reasoning': reason_tokens, 'reasoning_exact': reason_tokens is not None}}


class Client:
    def __init__(self, out, request_limit, rpm=15):
        self.out = Path(out)
        self.out.mkdir(parents=True, exist_ok=True)
        self.lock = threading.Lock()
        self.limit, self.interval, self.last = request_limit, 60 / rpm, 0
        self.ledger = self.out / 'attempts.jsonl'
        self.count = len(self.ledger.read_text().splitlines()) if self.ledger.exists() else 0
        self.provider = None

    def preflight(self):
        url = 'https://openrouter.ai/api/v1/models/' + MODEL + '/endpoints'
        with urllib.request.urlopen(url, timeout=60) as r:
            data = json.load(r)
        atomic(self.out / 'endpoints.json', data)
        required = {'tools', 'reasoning', 'response_format', 'max_tokens', 'tool_choice', 'parallel_tool_calls'}
        good = [e for e in data['data'].get('endpoints', [])
                if float(e['pricing']['prompt']) == float(e['pricing']['completion']) == 0
                and required <= set(e.get('supported_parameters', []))]
        if not good:
            atomic(self.out / 'availability.json', {'available': False,
                'reason': 'No free endpoint advertising required reasoning, tools and structured outputs',
                'checked_at': time.time(), 'endpoint_count': len(data['data'].get('endpoints', []))})
            raise RuntimeError('No free endpoint advertising required reasoning, tools and structured outputs; metadata saved')
        previous = self.out / 'selected-provider.json'
        if previous.exists():
            old = json.loads(previous.read_text(encoding='utf-8'))
            selected = old.get('tag') or old['provider_name']
            good = [e for e in good if (e.get('tag') or e['provider_name']) == selected]
            if not good:
                raise RuntimeError('Previously pinned free provider unavailable; refusing provider change on resume')
        endpoint = sorted(good, key=lambda e: e.get('tag') or e.get('provider_name', ''))[0]
        self.provider = endpoint.get('tag') or endpoint['provider_name']
        atomic(self.out / 'selected-provider.json', endpoint)
        atomic(self.out / 'availability.json', {'available': True, 'provider': self.provider,
                                              'checked_at': time.time()})

    def complete(self, body, context):
        import llm
        if not self.provider:
            raise RuntimeError('Provider preflight required')
        body['provider']['only'] = [self.provider]
        key = digest({'context': context, 'body': body})
        path = self.out / 'cache' / (key + '.json')
        if path.exists():
            return convert(json.loads(path.read_text(encoding='utf-8'))['response'])
        with self.lock:
            if self.count >= self.limit:
                raise RuntimeError('Persistent API request cap reached')
            time.sleep(max(0, self.interval - (time.monotonic() - self.last)))
            self.last = time.monotonic()
            self.count += 1
            attempt = self.count
            with self.ledger.open('a', encoding='utf-8') as f:
                f.write(json.dumps({'id': key, 'attempt': attempt, 'time': time.time()}) + '\n')
                f.flush()
                os.fsync(f.fileno())
        print(f'OpenRouter request {attempt}/{self.limit}', flush=True)
        req = urllib.request.Request('https://openrouter.ai/api/v1/chat/completions',
            data=json.dumps(body).encode(), headers={'Content-Type': 'application/json',
            'Authorization': 'Bearer ' + llm.api_key('openrouter')})
        record = {'context': context, 'request': body, 'time': time.time()}
        try:
            with urllib.request.urlopen(req, timeout=240) as r:
                record['response'] = json.load(r)
        except urllib.error.HTTPError as e:
            record.update(status=e.code, error=llm.redact(e.read().decode(errors='replace')))
            atomic(self.out / f'error-{attempt}.json', record)
            raise RuntimeError(f'OpenRouter HTTP {e.code}; details saved, no automatic retry') from None
        except Exception as e:
            record['error'] = llm.redact(str(e))
            atomic(self.out / f'error-{attempt}.json', record)
            raise RuntimeError('OpenRouter transport failed; details saved') from None
        atomic(path, record)
        return convert(record['response'])


def generate(s, system, msgs, tools, thinking, schema, big):
    if CLIENT is None:
        raise RuntimeError('Use run_qwen_v7.py to initialize the bounded, logged backend')
    return CLIENT.complete(request_body(s, system, msgs, tools, thinking, schema, big), CONTEXT.get())
