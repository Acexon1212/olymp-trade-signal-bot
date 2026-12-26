# Three LLM engines on top of webhook.py. Signals only: nothing here places a trade.
import asyncio, json, os, sys, urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import webhook as base

ENGINES = {
    'core': ('Core AI', 'GROQ_API_KEY', 'https://api.groq.com/openai/v1', 'GROQ_MODEL'),
    'deep': ('Deep Pulse', 'GEMINI_API_KEY', 'https://generativelanguage.googleapis.com/v1beta/openai', 'GEMINI_MODEL'),
    'neural': ('Neural Pro', 'OPENROUTER_API_KEY', 'https://openrouter.ai/api/v1', 'OPENROUTER_MODEL')}
PROMPT = ('You classify very short-term price direction. You are given recent candles [open, high, low, close] '
          '(newest last) and statistics. Judge price action, short-term momentum and volatility structure. '
          'Reply with JSON only: {"direction":"CALL" or "PUT","minutes":integer 1 to 15,'
          '"confidence":integer 0 to 100,"reason":"under 30 words"}')
bad = ('guard', 'whisper', 'tts', 'image', 'audio', 'embed', 'live', 'vision', '-vl')


def http(url, key, body=None):
    req = urllib.request.Request(url, json.dumps(body).encode() if body else None,
                                 {'Authorization': f'Bearer {key}', 'Content-Type': 'application/json',
                                  'User-Agent': 'signal-bot/1.0'})
    with urllib.request.urlopen(req, timeout=12) as r:
        return json.load(r)


def models(name):
    _, key_name, url, override = ENGINES[name]
    if os.environ.get(override):
        return [os.environ[override].strip()]
    # ask the provider what it offers now, so model names never go stale
    ids = [m['id'].replace('models/', '') for m in http(url + '/models', os.environ[key_name].strip())['data']]
    ids = [i for i in ids if not any(b in i for b in bad)]
    if name == 'deep':
        return sorted([i for i in ids if 'flash' in i and 'preview' not in i], reverse=True)[:3]
    if name == 'neural':
        ids = [i for i in ids if i.endswith(':free')]
    good = [i for i in ids if any(w in i for w in ('llama', 'qwen', 'gpt-oss', 'deepseek'))]
    return sorted(good, key=lambda i: ('70b' not in i and '120b' not in i, i))[:3]


def ask(name, data):
    title, key_name, url, _ = ENGINES[name]
    key = os.environ.get(key_name, '').strip()
    if not key:
        raise RuntimeError(f'{title}: add {key_name} in Vercel and redeploy')
    error = 'no model found'
    for model in models(name):
        try:
            reply = http(url + '/chat/completions', key, {'model': model, 'temperature': 0.2, 'messages': [
                {'role': 'system', 'content': PROMPT}, {'role': 'user', 'content': data}]})
            text = reply['choices'][0]['message']['content']
            out = json.loads(text[text.index('{'):text.rindex('}') + 1])
            direction = str(out['direction']).upper()
            if direction not in ('CALL', 'PUT'):
                raise ValueError('bad direction')
            return {'title': title, 'model': model, 'up': direction == 'CALL',
                    'minutes': max(1, min(15, int(out['minutes']))),
                    'confidence': int(out.get('confidence', 0)), 'reason': str(out.get('reason', ''))[:200]}
        except Exception as e:
            error = f'{type(e).__name__} {getattr(e, "code", "")}'
    raise RuntimeError(f'{title} failed: {error}')


seen = {}
_analyse, _signal = base.analyse, base.signal


def analyse(candles, memory, size):
    seen.update(candles=candles, size=size)
    return _analyse(candles, memory, size)


async def signal(asset, token, memory, settings):
    seen.clear()
    result = await _signal(asset, token, memory, settings)
    engine = settings.get('engine', 'local')
    if engine == 'local' or not result.get('minutes') or not seen:
        return result
    rows = [[float(c[k]) for k in ('open', 'high', 'low', 'close')] for c in seen['candles'][-40:]]
    closes = [r[3] for r in rows]
    data = json.dumps({'asset': asset, 'candle_minutes': seen['size'], 'candles': rows,
                       'momentum_5': closes[-1] - closes[-6],
                       'average_range_10': sum(r[1] - r[2] for r in rows[-10:]) / 10,
                       'average_range_40': sum(r[1] - r[2] for r in rows) / len(rows)})
    names = list(ENGINES) if engine == 'vote' else [engine if engine in ENGINES else 'core']
    replies = await asyncio.gather(*(asyncio.to_thread(ask, n, data) for n in names), return_exceptions=True)
    good = [r for r in replies if isinstance(r, dict)]
    failed = [str(r) for r in replies if not isinstance(r, dict)]
    if not good:
        return {'text': 'NO TRADE. ' + '; '.join(failed)}
    calls = sum(r['up'] for r in good)
    if engine == 'vote' and (len(good) < 2 or calls * 2 == len(good)):
        return {'text': 'NO TRADE: the engines do not give a majority. ' + '; '.join(failed)}
    up = calls * 2 > len(good)
    agree = [r for r in good if r['up'] == up]
    minutes = sorted(r['minutes'] for r in agree)[len(agree) // 2]
    lines = [f"{r['title']}: {'CALL' if r['up'] else 'PUT'} {r['minutes']} min, "
             f"confidence {r['confidence']} (self-rated, not a win rate)\n{r['reason']}\n[{r['model']}]" for r in good]
    result.update(up=up, minutes=minutes, text='\n\n'.join(lines + failed))
    return result


JS = r'''
const bar=document.createElement('div');bar.style.cssText='display:flex;flex-wrap:wrap;gap:6px;margin-bottom:10px';$('pick').prepend(bar);
function engines(){bar.textContent='ENGINE';bar.className='g';
 [['local','Delta'],['core','Core AI'],['deep','Deep Pulse'],['neural','Neural Pro'],['vote','All 3 vote']].forEach(([k,n])=>{
  button(n,()=>{S.set.engine=k;save();engines()},bar).className=(S.set.engine||'local')==k?'on glow':''})}
engines();
'''

base.analyse, base.signal = analyse, signal
head, tail = base.PAGE.rsplit('</script>', 1)
base.PAGE = head + JS + '</script>' + tail


class handler(base.handler):
    def do_GET(self):
        if 'engines' not in self.path:
            return super().do_GET()
        report = []
        for name, (title, key_name, _, _) in ENGINES.items():
            try:
                test = ask(name, json.dumps({'candles': [[1, 2, 0.5, 1.5]] * 10}))
                report.append(f"{title}: OK ({test['model']})")
            except Exception as e:
                report.append(str(e) if isinstance(e, RuntimeError) else f'{title}: {type(e).__name__}')
        self.reply(200, '\n'.join(report))
