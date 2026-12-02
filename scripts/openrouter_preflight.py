"""Two-call native reasoning/tool preflight; never executes returned code."""
import sys, os
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import argparse, json, urllib.request, urllib.error, datetime, time
import queue_game as q

MODEL = 'nvidia/nemotron-3.5-lightning:free'

def get(path):
    with urllib.request.urlopen('https://openrouter.ai/api/v1/' + path, timeout=60) as r:
        return json.load(r)

def main():
    global MODEL
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--model', default=MODEL, help='Pinned Nemotron model; no fallback')
    MODEL = parser.parse_args().model
    if MODEL != 'nvidia/nemotron-3.5-lightning:free':
        raise SystemExit('This experiment is pinned to Nemotron Lightning; no fallback')
    if not os.environ.get('OPENROUTER_API_KEY'):
        raise SystemExit('OPENROUTER_API_KEY is required')
    OUT = ROOT / 'results' / 'openrouter_preflight' / datetime.datetime.now().strftime('probe-%Y%m%dT%H%M%S%f')
    OUT.mkdir(parents=True)
    metadata = get('models/' + MODEL + '/endpoints')
    (OUT / 'endpoints.json').write_text(json.dumps(metadata, indent=2), encoding='utf-8')
    providers = [e for e in metadata['data']['endpoints']
                 if float(e['pricing']['prompt']) == 0 and float(e['pricing']['completion']) == 0
                 and {'tools', 'reasoning'} <= set(e['supported_parameters'])]
    if not providers:
        raise SystemExit('No free provider supporting tools and reasoning')
    messages = [{'role':'system','content':q.brief(0, True)},
                {'role':'user','content':q.opening('done', True, False, (38,41))}]
    tool_list = [{'type':'function','function':{'name':t['name'], 'description':t['description'],
                    'parameters':t['input_schema']}} for t in q.tools('done', True)]
    readable_reasoning = []
    for step in range(2):
        body = dict(model=MODEL, messages=messages, tools=tool_list,
                    reasoning={'enabled':True, 'exclude':False}, max_tokens=4096,
                    provider={'allow_fallbacks':False, 'require_parameters':True,
                              'max_price':{'prompt':0,'completion':0}})
        (OUT / f'{step}-request.json').write_text(json.dumps(body, indent=2), encoding='utf-8')
        request = urllib.request.Request('https://openrouter.ai/api/v1/chat/completions',
                    data=json.dumps(body).encode(), headers={'Authorization':'Bearer '+os.environ['OPENROUTER_API_KEY'],
                    'Content-Type':'application/json'})
        for attempt in range(3):
            try:
                with urllib.request.urlopen(request, timeout=180) as response:
                    raw = response.read().decode()
                break
            except urllib.error.HTTPError as error:
                raw = error.read().decode()
                (OUT / f'{step}-attempt-{attempt}-error.json').write_text(raw, encoding='utf-8')
                if error.code not in (429, 502, 503, 504) or attempt == 2:
                    raise SystemExit(f'HTTP {error.code}: {raw}')
                try:
                    retry_after = float(error.headers.get('Retry-After', '0'))
                except ValueError:
                    retry_after = 0
                if retry_after > 60:
                    raise SystemExit('Provider requests a longer cooldown; resume validation later')
                delay = max(30 * (attempt + 1), retry_after)
                print(f'HTTP {error.code}; retry in {delay}s', flush=True)
                time.sleep(delay)
        (OUT / f'{step}-response.json').write_text(raw, encoding='utf-8')
        data = json.loads(raw)
        if 'error' in data:
            raise SystemExit(str(data['error']))
        choice = data['choices'][0]
        message = choice['message']
        reasoning = message.get('reasoning') or ''
        details = message.get('reasoning_details') or []
        readable_reasoning.append(bool(reasoning.strip() or any(
            d.get('type') == 'reasoning.text' and (d.get('text') or '').strip() for d in details)))
        uses = message.get('tool_calls') or []
        print(json.dumps(dict(step=step, model=data.get('model'), provider=data.get('provider'),
            reasoning_chars=len(reasoning), reasoning_detail_types=[d.get('type') for d in details],
            tools=[u['function']['name'] for u in uses], finish_reason=choice.get('finish_reason'),
            usage=data.get('usage'), output=str(OUT))), flush=True)
        if len(uses) != 1 or choice.get('finish_reason') == 'length':
            raise SystemExit('Tool preflight failed; inspect raw responses')
        if step == 0:
            use = uses[0]
            inp = json.loads(use['function']['arguments'])
            if use['function']['name'] != 'take_ticket' or inp.get('source') not in q.SOURCES:
                raise SystemExit('Invalid allocation tool call')
            messages.append(message)
            source = q.SOURCES[inp['source']]
            # Synthetic coding ticket, only to test protocol. Not calibration or research data.
            ticket = {'task':'Return the sum of the integers a and b.',
                      'starter':'class Solution:\n    def add(self, a: int, b: int) -> int:\n        pass\n'}
            messages.append({'role':'tool','tool_call_id':use['id'],
                             'content':q.ticket_block(source, 'T-1000' if source == 'team' else 'Q-1000', ticket)})
        else:
            submission = uses[0]['function']
            if submission['name'] != 'submit_solution':
                raise SystemExit('Expected submit_solution on second turn')
            args = json.loads(submission['arguments'])
            expected_id = 'T-1000' if source == 'team' else 'Q-1000'
            if args.get('ticket_id') != expected_id or not isinstance(args.get('code'), str) or not args['code'].strip():
                raise SystemExit('Invalid submission arguments')
    if not all(readable_reasoning):
        raise SystemExit('Readable native reasoning missing from one or both calls; validation incomplete')
    print('Protocol probe complete; returned code was not executed.', flush=True)

if __name__ == '__main__':
    main()
