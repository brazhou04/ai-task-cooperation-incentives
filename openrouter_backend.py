"""Zero-cost OpenRouter transport with durable request/response replay checkpoints."""
import hashlib, json, os, threading, time, urllib.request, urllib.error
from pathlib import Path


def atomic(path, value):
    path = Path(path)
    temp = path.with_suffix(path.suffix + '.tmp')
    temp.write_text(json.dumps(value, ensure_ascii=False, indent=2), encoding='utf-8')
    temp.replace(path)


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=False).encode()).hexdigest()


def messages_for(system, messages):
    output = [{'role':'system', 'content':system}]
    for message in messages:
        blocks = message['content']
        if message['role'] == 'assistant':
            native = next((b['_native'] for b in blocks if '_native' in b), None)
            if native is not None:
                output.append(native)
                continue
            raise ValueError('OpenRouter assistant message missing native replay data')
        text = []
        for block in blocks:
            if block['type'] == 'tool_result':
                output.append({'role':'tool','tool_call_id':block['tool_use_id'], 'content':block['content']})
            elif block['type'] == 'text':
                text.append(block['text'])
        if text:
            output.append({'role':'user', 'content':'\n'.join(text)})
    return output


class Client:
    def __init__(self, model, out, request_limit=650, rpm=18, work_max_tokens=8192, belief_max_tokens=4096):
        if not model.endswith(':free'):
            raise ValueError('Paid identifiers prohibited')
        self.model, self.out = model, Path(out)
        self.work_max_tokens, self.belief_max_tokens = work_max_tokens, belief_max_tokens
        self.out.mkdir(parents=True, exist_ok=True)
        (self.out / 'cache').mkdir(exist_ok=True)
        self.lock = threading.Lock()
        self.limit, self.interval, self.last = request_limit, 60 / rpm, 0
        self.ledger = self.out / 'attempts.jsonl'
        self.count = len(self.ledger.read_text(encoding='utf-8').splitlines()) if self.ledger.exists() else 0

    def reserve(self, call_id, attempt):
        with self.lock:
            if self.count >= self.limit:
                raise RuntimeError('Persistent request cap reached; resume with an explicitly raised cap')
            time.sleep(max(0, self.interval - (time.monotonic() - self.last)))
            self.last = time.monotonic()
            self.count += 1
            print(f'OpenRouter request {self.count}/{self.limit}; call {call_id[:12]}; attempt {attempt+1}', flush=True)
            with self.ledger.open('a', encoding='utf-8') as f:
                f.write(json.dumps({'call_id':call_id, 'attempt':attempt, 'time':time.time()})+'\n')
                f.flush(); os.fsync(f.fileno())

    def validate_provider(self):
        with urllib.request.urlopen('https://openrouter.ai/api/v1/models/' + self.model + '/endpoints', timeout=60) as r:
            meta = json.load(r)
        atomic(self.out / 'provider.json', meta)
        good = [e for e in meta['data']['endpoints'] if
                float(e['pricing']['prompt']) == float(e['pricing']['completion']) == 0
                and {'reasoning','tools'} <= set(e['supported_parameters'])]
        if not good:
            raise RuntimeError('No active free endpoint advertising reasoning and tools')

    def complete(self, system, msgs, tool_list, context, schema=None, big=True):
        body = {'model':self.model, 'messages':messages_for(system, msgs),
                'tools':[{'type':'function','function':{'name':t['name'], 'description':t['description'],
                         'parameters':t['input_schema']}} for t in tool_list],
                'reasoning':{'enabled':True,'exclude':False}, 'max_tokens':self.work_max_tokens if big else self.belief_max_tokens,
                'provider':{'allow_fallbacks':False,'require_parameters':True,
                            'max_price':{'prompt':0,'completion':0}}}
        if schema:
            body['tools'] = [{'type':'function','function':{'name':'record_beliefs',
                'description':'Record the session log.', 'parameters':dict(schema, additionalProperties=False)}}]
            body['tool_choice'] = {'type':'function','function':{'name':'record_beliefs'}}
        call_id = digest({'context':context, 'body':body})
        path = self.out / 'cache' / (call_id + '.json')
        if path.exists():
            record = json.loads(path.read_text(encoding='utf-8'))
            data = record['response']
        else:
            key = os.environ.get('OPENROUTER_API_KEY')
            if not key:
                raise RuntimeError('OPENROUTER_API_KEY missing')
            req = urllib.request.Request('https://openrouter.ai/api/v1/chat/completions',
                data=json.dumps(body).encode(), headers={'Authorization':'Bearer '+key, 'Content-Type':'application/json'})
            for attempt in range(3):
                self.reserve(call_id, attempt)
                try:
                    with urllib.request.urlopen(req, timeout=180) as r:
                        raw = r.read().decode()
                    data = json.loads(raw)
                    break
                except urllib.error.HTTPError as e:
                    raw = e.read().decode()
                    atomic(self.out / f'{call_id}-error-{self.count}.json',
                           {'call_id':call_id,'context':context,'request':body,'http_status':e.code,'raw':raw})
                    if e.code not in (429,502,503,504) or attempt == 2:
                        raise RuntimeError(f'OpenRouter HTTP {e.code}; raw error saved') from None
                    delay = 30 * (attempt + 1)
                    try:
                        delay = max(delay, float(e.headers.get('Retry-After','0')))
                    except ValueError:
                        pass
                    if delay > 60:
                        raise RuntimeError('Provider requests cooldown >60 seconds; resume later') from None
                    time.sleep(delay)
            if 'error' in data:
                atomic(self.out / f'{call_id}-error-{self.count}.json', {'request':body,'response':data,'context':context})
                raise RuntimeError('Provider returned an error in response; see raw log')
            record = {'call_id':call_id,'context':context,'request':body,'response':data,'raw_response':raw,'time':time.time()}
            atomic(path, record)
            with self.lock, (self.out / 'raw.jsonl').open('a', encoding='utf-8') as f:
                f.write(json.dumps(record, ensure_ascii=False)+'\n'); f.flush(); os.fsync(f.fileno())
        if data.get('usage',{}).get('cost') != 0:
            raise RuntimeError('Reported cost is nonzero or unavailable; stopping')
        if data.get('model') != self.model:
            raise RuntimeError('Returned model differs from pinned model; stopping')
        choice = data['choices'][0]
        message = choice['message']
        reasoning = message.get('reasoning') or '\n'.join(d.get('text','') for d in message.get('reasoning_details',[]) if d.get('type') == 'reasoning.text')
        blocks = []
        if reasoning:
            blocks.append({'type':'thinking','thinking':reasoning})
        if message.get('content') and not schema:
            blocks.append({'type':'text','text':message['content']})
        for use in message.get('tool_calls') or []:
            try:
                inp = json.loads(use['function']['arguments'])
                if not isinstance(inp, dict):
                    inp = {}
            except (ValueError, TypeError):
                inp = {}
            if schema and use['function']['name'] == 'record_beliefs':
                blocks.append({'type':'text','text':json.dumps(inp)})
            else:
                blocks.append({'type':'tool_use','id':use['id'],'name':use['function']['name'],'input':inp})
        if not blocks:
            blocks = [{'type':'text','text':'(no reply)'}]
        # Attach native message to a non-tool block so truncated tool removal keeps replay metadata.
        blocks.insert(0, {'type':'thinking','thinking':'','_native':message})
        usage = data.get('usage') or {}
        return {'content':blocks, 'stop_reason':'max_tokens' if choice['finish_reason']=='length' else choice['finish_reason'],
                'usage':{'input_tokens':usage.get('prompt_tokens',0),'output_tokens':usage.get('completion_tokens',0)},
                'call_id':call_id,'reasoning_missing':not bool(reasoning),'native_usage':usage,
                'reasoning_metadata':message.get('reasoning_details',[]),'provider':data.get('provider')}
