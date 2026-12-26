# Visual design layer on top of gpt.py
import os, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gpt

base = gpt.base

CSS = '''
*{box-sizing:border-box}
body{background:linear-gradient(180deg,#121a33,#0a0f1f 320px) #0a0f1f;color:#e8ecf8;font-family:system-ui,sans-serif;padding:16px;min-height:100vh}
.g{color:#5eead4}.red{color:#fb7185}.dim{color:#8c96b5}
#brand{font-size:22px;font-weight:800;letter-spacing:1px;margin-bottom:2px}
#sub{color:#8c96b5;font-size:13px;margin-bottom:16px}
button,input{color:#e8ecf8;background:#151d36;border:1px solid #27315a;border-radius:14px;font:600 15px system-ui,sans-serif}
button:active{transform:scale(.97)}button.on{border-color:#5eead4;color:#5eead4;background:#132b3a}
.glow{box-shadow:0 0 0 1px #5eead4,0 6px 20px rgba(94,234,212,.25)!important}
#eng{display:grid!important;grid-template-columns:1fr 1fr;gap:8px!important;margin-bottom:14px!important}
#eng button{text-align:left;padding:12px}#eng small{display:block;font-weight:400;color:#8c96b5;margin-top:3px}
#eng button:last-child{grid-column:1/-1}
#pick p{margin:0 0 12px}#pick p button{width:100%}
#tabs{display:flex!important;flex-wrap:nowrap!important;overflow-x:auto;gap:8px;padding-bottom:8px}
#tabs button{flex:none;border-radius:30px;padding:9px 16px}
#list{display:grid;grid-template-columns:1fr 1fr;gap:8px}
#list .row{margin:0;text-align:center;padding:18px 8px}
#pick>button{width:100%}input{padding:14px;margin:12px 0 8px}
#setv .row{width:100%;padding:16px;margin-bottom:8px;text-align:left}
#load{background:#0a0f1f}#msg{white-space:pre-wrap}#fill{background:linear-gradient(90deg,#5eead4,#818cf8);border-radius:6px}
.card{background:#121a31;border:1px solid #27315a;border-radius:20px;padding:20px;margin:12px 0;box-shadow:0 10px 30px rgba(0,0,0,.35)}
#sig>.card:first-of-type{text-align:center}#head{font-size:19px}
#arrow{margin:22px auto!important}#arrow.up{border-bottom-color:#5eead4;filter:drop-shadow(0 0 14px #5eead4)}
#arrow.down{border-top-color:#fb7185;filter:drop-shadow(0 0 14px #fb7185)}
.big{font-size:46px;color:#e8ecf8;font-variant-numeric:tabular-nums}
#prog{height:8px;background:#27315a;border-radius:8px;overflow:hidden;margin-top:10px}
#prog i{display:block;height:8px;background:linear-gradient(90deg,#5eead4,#818cf8)}
pre{white-space:pre-wrap;font:14px/1.7 system-ui,sans-serif;color:#cdd4ee}
.two button{padding:24px 8px;font-size:17px}.two button.g{border-color:#5eead4}.two button.red{border-color:#fb7185}
#tally:not(:empty){background:#121a31;border:1px solid #27315a;border-radius:14px;padding:14px;text-align:center}
[hidden]{display:none!important}
'''

JS = r'''
const head=document.querySelector('body>.g');head.id='brand';head.className='';head.textContent='SILENT OLYMP';
const sub=document.createElement('div');sub.id='sub';sub.textContent='Signal engine. Demo test before you trust it.';head.after(sub);
bar.id='eng';bar.style.cssText='';
const LIST=[['local','Delta','Sweep and delta rules'],['core','Core AI','Groq model'],['deep','Deep Pulse','Gemini model'],['neural','Neural Pro','OpenRouter model'],['vote','All 3 vote','Signals only on a majority']];
engines=function(){bar.textContent='';bar.className='';
 LIST.forEach(([k,n,d])=>{const b=button(n,()=>{S.set.engine=k;save();engines()},bar),s=document.createElement('small');s.textContent=d;b.appendChild(s);
  if((S.set.engine||'local')==k)b.className='on glow'})};
engines();
const prog=document.createElement('div');prog.id='prog';const fillbar=document.createElement('i');prog.appendChild(fillbar);$('left').after(prog);
setInterval(()=>{const s=S.sig;if(s)fillbar.style.width=Math.max(0,Math.min(100,100*(s.end-Date.now())/(s.min*60000)))+'%'},500);
'''

head_part, tail = base.PAGE.rsplit('</script>', 1)
base.PAGE = head_part.replace('</style>', CSS + '</style>') + JS + '</script>' + tail


class handler(gpt.handler):
    pass
