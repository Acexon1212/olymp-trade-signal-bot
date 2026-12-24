import asyncio, hashlib, hmac, json, os, time, urllib.request, uuid
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler
from urllib.parse import parse_qsl

WS = ('wss://ws.olymptrade.com/otp?cid_ver=1&cid_app=web%40OlympTrade%402026.4.3647918%403647918'
      '&cid_device=%40%40desktop&cid_os=windows%4010')
otc = lambda names: {n + ' OTC': c + '_OTC' for n, c in names}
# codes other than forex and metals are best guesses; a wrong one can be typed over in the app
TABS = {
    'FOREX': {p[:3] + '/' + p[3:]: p for p in 'EURUSD GBPUSD USDJPY USDCHF AUDUSD USDCAD NZDUSD'.split()},
    'CRYPTO': {'Bitcoin': 'BTCUSD', 'Ethereum': 'ETHUSD', 'Binance Coin': 'BNBUSD', 'Solana': 'SOLUSD', 'Ripple': 'XRPUSD'},
    'OTC CRYPTO': otc([('Bitcoin', 'BTCUSD'), ('Ethereum', 'ETHUSD'), ('BNB', 'BNBUSD'), ('Dogecoin', 'DOGEUSD'),
                       ('Litecoin', 'LTCUSD'), ('PEPE', 'PEPEUSD'), ('SHIB', 'SHIBUSD'), ('Solana', 'SOLUSD')]),
    'OTC METALS': otc([('Gold', 'XAUUSD'), ('Silver', 'XAGUSD')]),
    'OTC STOCKS': otc([(s, s) for s in ('NVDA', 'OPAI', 'ANT', 'SPCX')]),
    'INDEXES': {'Asia Composite': 'ASIA_X', 'Europe Composite': 'EUROPE_X', 'AI Global': 'AI_X', 'Athletic Leagues': 'SPORTS_X'}}

PAGE = '''<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<script src="https://telegram.org/js/telegram-web-app.js"></script>
<style>body{background:#08110a;color:#d5ecd5;font-family:monospace;margin:0;padding:14px;font-size:15px}
.g{color:#39ff14}.red{color:#ff4444}.dim{color:#6f9a6f}
button,input{font:inherit;color:#d5ecd5;background:#0f1a10;border:1px solid #1d3a22;border-radius:8px;padding:13px}
input{box-sizing:border-box;width:100%;margin:6px 0}button.on{border-color:#39ff14;color:#39ff14}
#tabs{display:flex;flex-wrap:wrap;gap:6px;margin-bottom:10px}.row{display:block;width:100%;text-align:left;margin-bottom:6px}
.glow{border-color:#39ff14!important;color:#39ff14;box-shadow:0 0 16px #39ff14}
#load{position:sticky;top:0;background:#08110a;padding:10px 0}#fill{height:6px;width:0;background:#39ff14}
#fill.run{animation:f 15s ease-out forwards}@keyframes f{to{width:95%}}
.card{border:1px solid #1d3a22;border-radius:10px;background:#0f1a10;padding:16px;margin:10px 0}
#arrow{width:0;height:0;margin:20px 30px;border-left:50px solid transparent;border-right:50px solid transparent}
#arrow.up{border-bottom:100px solid #39ff14}#arrow.down{border-top:100px solid #ff4444}
.big{font-size:34px;color:#39ff14}.two{display:grid;grid-template-columns:1fr 1fr;gap:12px}
pre{white-space:pre-wrap;font:inherit}[hidden]{display:none!important}</style>
<div class="g">OLYMP://SIGNAL_ENGINE</div>
<div id="load" hidden><div id="msg" class="g"></div><div id="fill"></div></div>
<div id="pick"><p><button onclick="show('setv')">[ SETTINGS ]</button></p><div id="tabs"></div><div id="list"></div>
<input id="code" placeholder="Other asset code, e.g. EURGBP_OTC"><button onclick="custom()">[ GET SIGNAL FOR CODE ]</button></div>
<div id="setv"><button onclick="show('pick')">[ &lt; BACK ]</button><p>Olymp Trade access token (demo account only)</p>
<input id="tok" type="password" placeholder="Paste token"><button onclick="saveTok()">[ SAVE TOKEN ]</button><p></p><div id="opts"></div></div>
<div id="sig"><button onclick="home()">[ &lt; NEW SIGNAL ]</button><div class="card"><b id="head"></b><div id="arrow"></div>
<div class="dim">TIME LEFT</div><div id="left" class="big"></div></div>
<div class="card dim">Enter within 1 minute. Keep the same small amount. Never double after a loss. Use demo while testing.<pre id="report"></pre></div></div>
<div id="ask"><div class="card"><h3 id="what"></h3><p>Did this trade close in profit or loss?</p><div class="two">
<button class="g" onclick="record(true)">[ PROFIT ]</button><button class="red" onclick="record(false)">[ LOSS ]</button></div></div></div>
<p id="tally" class="dim"></p>
<script>
const TABS=__TABS__,tg=window.Telegram.WebApp,$=id=>document.getElementById(id);tg.ready();tg.expand();
let S={w:0,l:0,sig:null,mem:[],token:'',set:{size:1,vol:false,noise:false,session:false,sync:false}},busy=false,tab='FOREX',view='pick';
try{Object.assign(S,JSON.parse(localStorage.getItem('olymp1')||'{}'))}catch(e){}
const save=()=>{try{localStorage.setItem('olymp1',JSON.stringify(S))}catch(e){}};
const button=(text,fn,box)=>{const b=document.createElement('button');b.textContent=text;b.onclick=()=>fn(b);box.appendChild(b);return b};
function status(t,run){$('load').hidden=!t;$('msg').textContent=t;$('fill').className='';if(run){void $('fill').offsetWidth;$('fill').className='run'}}
function show(v){view=v;status('');if(v=='setv')opts();draw()}
function saveTok(){const v=$('tok').value.trim();if(!v)return;S.token=v;$('tok').value='';save();show('pick');status('Token saved.')}
function opts(){const box=$('opts');box.textContent='';
 [['vol','Volatility guard'],['noise','Noise rejection'],['session','Session filter (live forex)'],['sync','Momentum sync']].forEach(([k,n])=>{
  button((S.set[k]?'[ON] ':'[OFF] ')+n,()=>{S.set[k]=!S.set[k];save();opts()},box).className='row'+(S.set[k]?' on':'')});
 [1,5].forEach(m=>{button('Candle size M'+m,()=>{S.set.size=m;save();opts()},box).className='row'+(S.set.size==m?' on':'')})}
function list(){$('tabs').textContent='';$('list').textContent='';
 Object.keys(TABS).forEach(t=>{button(t,()=>{tab=t;list()},$('tabs')).className=t==tab?'on':''});
 Object.entries(TABS[tab]).forEach(([n,c])=>button(n,b=>get(n,c,b),$('list')).className='row')}
function custom(){const c=$('code').value.trim().toUpperCase();if(c)get(c,c)}
async function get(name,code,el){if(busy)return;if(!S.token){show('setv');status('Paste your token first.');return}
 busy=true;document.querySelectorAll('.glow').forEach(e=>e.classList.remove('glow'));if(el)el.classList.add('glow');status('Analysing '+name+'...',true);
 const p=S.set.size;
 try{const res=await fetch('/api/webhook',{method:'POST',body:JSON.stringify({app:code,init:tg.initData,token:S.token,set:S.set,mem:S.mem.filter(m=>m.a==code&&m.p==p)})});
  const d=await res.json();if(d.minutes){S.sig={name:name,code:code,p:p,x:d.x,up:d.up,min:d.minutes,report:d.text,end:Date.now()+d.minutes*60000};save();status('')}else status(d.text)
 }catch(e){status('Could not reach the server. Try again.')}busy=false;draw()}
function record(win){const s=S.sig;if(!s)return;win?S.w++:S.l++;S.mem.push({a:s.code,p:s.p,x:s.x,y:(win==s.up)?1:0});S.mem=S.mem.slice(-200);home()}
function home(){S.sig=null;view='pick';status('');save();draw()}
function draw(){const s=S.sig,left=s?Math.max(0,Math.ceil((s.end-Date.now())/1000)):0;
 $('pick').hidden=!!s||view!='pick';$('setv').hidden=!!s||view!='setv';$('sig').hidden=!(s&&left);$('ask').hidden=!(s&&!left);
 if(s){const t=s.name+' | '+s.min+' min | '+(s.up?'CALL / UP':'PUT / DOWN');$('head').textContent=t;$('head').className=s.up?'g':'red';$('what').textContent=t;
  $('arrow').className=s.up?'up':'down';$('left').textContent=Math.floor(left/60)+':'+String(left%60).padStart(2,'0');$('report').textContent=s.report}
 const n=S.w+S.l;$('tally').textContent=n?'Profit '+S.w+' / Loss '+S.l+' ('+Math.round(100*S.w/n)+'%)':''}
list();draw();setInterval(draw,500);
</script>'''


def tg(method, payload):
    url = f"https://api.telegram.org/bot{os.environ['TG_TOKEN']}/{method}"
    req = urllib.request.Request(url, json.dumps(payload).encode(), {'Content-Type': 'application/json'})
    with urllib.request.urlopen(req, timeout=10) as r:
        return json.load(r)


def owner_in_app(init):
    data = dict(parse_qsl(init))
    given = data.pop('hash', '')
    check = '\n'.join(f'{k}={v}' for k, v in sorted(data.items()))
    key = hmac.new(b'WebAppData', os.environ['TG_TOKEN'].encode(), hashlib.sha256).digest()
    good = hmac.new(key, check.encode(), hashlib.sha256).hexdigest()
    return (hmac.compare_digest(good, given) and time.time() - int(data.get('auth_date', 0)) < 86400
            and str(json.loads(data.get('user', '{}')).get('id')) == os.environ['TG_USER_ID'].strip())


async def fetch(token, asset, size):
    # reads candles only; nothing here can place a trade
    import websockets
    token = token.strip().strip('"')
    if 'access_token=' in token:
        token = token.split('access_token=', 1)[1].split(';', 1)[0].strip()
    ref = uuid.uuid4().hex[:6]
    headers = {'Origin': 'https://olymptrade.com', 'Cookie': f'access_token={token}',
               'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)'}
    async with websockets.connect(WS, additional_headers=headers, open_timeout=10, max_size=None) as ws:
        await ws.send(json.dumps([{'t': 2, 'e': 10, 'uuid': ref, 'd': [
            {'pair': asset, 'size': size, 'to': int(time.time()), 'limit': 600}]}]))
        async with asyncio.timeout(12):
            async for raw in ws:
                msgs = json.loads(raw)
                for m in msgs if isinstance(msgs, list) else [msgs]:
                    if m.get('err') and m.get('uuid') == ref:
                        raise ValueError('rejected')
                    for d in m.get('d') if isinstance(m.get('d'), list) else []:
                        if isinstance(d, dict) and 'candles' in d and d.get('p') == asset and d.get('tf') == size:
                            return sorted(d['candles'], key=lambda c: c.get('t', c.get('time')))
    return []


def analyse(candles, memory, size):
    from sklearn.linear_model import LogisticRegression
    high = [float(c['high']) for c in candles]
    low = [float(c['low']) for c in candles]
    close = [float(c['close']) for c in candles]
    delta = [((x - l) - (h - x)) / (h - l) if h > l else 0.0 for h, l, x in zip(high, low, close)]
    X = [[delta[i], sum(delta[i - 4:i + 1]) / 5, sum(delta[i - 14:i + 1]) / 15] for i in range(14, len(delta))]
    px = close[14:]
    rows = [(X[i], int(px[i + 3] > px[i]), 1) for i in range(len(X) - 4) if px[i + 3] != px[i]]
    rows += [(m['x'], int(m['y']), 3) for m in memory[-200:] if len(m.get('x') or []) == 3]
    ai_up = X[-1][1] > 0
    if len({r[1] for r in rows}) == 2:
        model = LogisticRegression(C=0.5).fit([r[0] for r in rows], [r[1] for r in rows],
                                              sample_weight=[r[2] for r in rows])
        ai_up = bool(model.predict_proba([X[-1]])[0][1] >= .5)
    top, bottom = max(high[-23:-3]), min(low[-23:-3])
    price, middle = close[-1], (top + bottom) / 2
    usual = max(sum(h - l for h, l in zip(high[-21:-1], low[-21:-1])) / 20, 1e-12)
    swept_high = max(high[-3:]) > top and price < top
    swept_low = min(low[-3:]) < bottom and price > bottom
    recent, before = sum(delta[-5:]), sum(delta[-10:-5])
    if swept_high and not swept_low:
        setup, up, target = 'Sweep of the swing high', False, middle
    elif swept_low and not swept_high:
        setup, up, target = 'Sweep of the swing low', True, middle
    elif price > top:
        setup, up, target = 'Breakout above the swing high', True, price + 3 * usual
    elif price < bottom:
        setup, up, target = 'Breakout below the swing low', False, price - 3 * usual
    elif max(high[-5:]) > max(high[-23:-5]) and recent < before:
        setup, up, target = 'Bearish delta divergence (estimated)', False, middle
    elif min(low[-5:]) < min(low[-23:-5]) and recent > before:
        setup, up, target = 'Bullish delta divergence (estimated)', True, middle
    else:
        setup, up, target = 'NO SWEEP, AI direction only', ai_up, top if ai_up else bottom
    minutes = max(2, min(7, round(abs(target - price) / usual * size)))
    text = (f"Setup: {setup}.\nSwing high {top}\nSwing low {bottom}\n"
            f"5-candle delta (estimate): {X[-1][1] * 100:+.0f}\n"
            f"AI lean: {'UP' if ai_up else 'DOWN'}\n{len(candles)} candles, M{size}. Price {price}\n"
            'Expiry is a rule of thumb and has not been tested.')
    return up, minutes, X[-1], text


def blocked(candles, settings):
    spread = lambda c: float(c['high']) - float(c['low'])
    usual = sum(spread(c) for c in candles[-16:-2]) / 14
    done = candles[-2]
    if settings.get('vol') and max(spread(done), spread(candles[-1])) > 3 * usual:
        return 'volatility spike'
    if settings.get('noise') and abs(float(done['close']) - float(done['open'])) < 0.2 * usual:
        return 'the last candle was too flat'


async def signal(asset, token, memory, settings):
    if (settings.get('session') and len(asset) == 6 and not 7 <= datetime.now(timezone.utc).hour < 21):
        return {'text': 'NO TRADE: outside London and New York hours.'}
    size = 5 if settings.get('size') == 5 else 1
    candles = await fetch(token, asset, size * 60)
    if len(candles) < 40:
        return {'text': f'Too little price data for {asset} ({len(candles)} candles).'}
    up, minutes, x, text = analyse(candles, memory, size)
    reason = blocked(candles, settings)
    if reason:
        return {'text': f'NO TRADE: {reason}.'}
    if settings.get('sync'):
        price = float(candles[-1]['close'])
        await asyncio.sleep(2)
        newer = float((await fetch(token, asset, size * 60))[-1]['close'])
        if (up and newer < price) or (not up and newer > price):
            return {'text': 'NO TRADE: price moved against the signal.'}
    return {'text': text, 'minutes': minutes, 'up': up, 'x': x}


class handler(BaseHTTPRequestHandler):
    def reply(self, code, text, kind='text/plain'):
        self.send_response(code)
        self.send_header('Content-Type', kind + '; charset=utf-8')
        self.send_header('Cache-Control', 'no-store')
        self.end_headers()
        self.wfile.write(text.encode())

    def do_GET(self):
        if 'app=1' in self.path:
            return self.reply(200, PAGE.replace('__TABS__', json.dumps(TABS)), 'text/html')
        missing = [k for k in ('TG_TOKEN', 'TG_USER_ID', 'WEBHOOK_SECRET') if not os.environ.get(k)]
        if missing:
            return self.reply(200, 'Add these environment variables, then redeploy: ' + ', '.join(missing))
        try:
            url = f"https://{os.environ['VERCEL_PROJECT_PRODUCTION_URL']}/api/webhook"
            tg('setWebhook', {'url': url, 'secret_token': os.environ['WEBHOOK_SECRET']})
            tg('setChatMenuButton', {'menu_button': {'type': 'web_app', 'text': 'Signals', 'web_app': {'url': url + '?app=1'}}})
            self.reply(200, 'Webhook and app button set.')
        except Exception as e:
            self.reply(500, f'Setup failed: {type(e).__name__}')

    def do_POST(self):
        try:
            body = json.loads(self.rfile.read(int(self.headers.get('Content-Length', 0))))
            if 'app' in body:
                if not owner_in_app(body.get('init', '')):
                    return self.reply(403, json.dumps({'text': 'Not allowed. Reopen the app from your bot.'}), 'application/json')
                asset = str(body['app'])[:30]
                try:
                    result = asyncio.run(asyncio.wait_for(signal(
                        asset, body.get('token', ''), body.get('mem') or [], body.get('set') or {}), 45))
                except ValueError:
                    result = {'text': f'Olymp Trade rejected the code {asset}. Type the exact code in the box.'}
                except TimeoutError:
                    result = {'text': f'No answer for {asset}. The code may be wrong or the token expired.'}
                except Exception as e:
                    print('signal error', asset, type(e).__name__)
                    result = {'text': f'Connection failed ({type(e).__name__}). Try a fresh token.'}
                return self.reply(200, json.dumps(result), 'application/json')
            secret = os.environ.get('WEBHOOK_SECRET')
            if not secret or self.headers.get('X-Telegram-Bot-Api-Secret-Token') != secret:
                return self.reply(403, 'forbidden')
            msg = body.get('message')
            if msg and str(msg.get('from', {}).get('id')) == os.environ['TG_USER_ID'].strip():
                url = f"https://{os.environ['VERCEL_PROJECT_PRODUCTION_URL']}/api/webhook?app=1"
                tg('sendMessage', {'chat_id': msg['chat']['id'], 'text': 'Open your signal app:',
                                   'reply_markup': {'inline_keyboard': [[{'text': 'Open app', 'web_app': {'url': url}}]]}})
        except Exception as e:
            print('request error', type(e).__name__)
        self.reply(200, 'ok')
