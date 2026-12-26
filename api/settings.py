# Settings screen in the same layout as the Pocket Option bot, on top of skin.py
import os, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import skin

base = skin.base

CSS = '''
.sec{border:1px solid #27315a;border-radius:16px;margin-bottom:14px;background:#10172c;overflow:hidden}
.sec h4{margin:0;padding:12px 16px;background:#151d36;color:#8c96b5;font-family:monospace;letter-spacing:3px;font-weight:normal}
.item{padding:16px;border-top:1px solid #27315a}
.top{display:flex;justify-content:space-between;align-items:center;gap:12px;font-weight:700;font-size:17px}
.item p{color:#8c96b5;margin:10px 0 0;line-height:1.6;font-size:14px}
.sw{flex:none;width:62px;height:34px;border-radius:20px!important;padding:0;position:relative}
.sw:after{content:"";position:absolute;top:5px;left:6px;width:22px;height:22px;border-radius:50%;background:#46528a}
.sw.on:after{left:32px;background:#5eead4;box-shadow:0 0 8px #5eead4}
.seg{display:flex;margin-top:12px}.seg button{flex:1;border-radius:0;padding:14px}
#setv input{width:100%;margin:12px 0 10px}.full{display:block;width:100%;padding:14px}
#opts .full{margin-bottom:16px;padding:18px;letter-spacing:2px}
'''

JS = r'''
const make=(tag,cls,text,box)=>{const e=document.createElement(tag);e.className=cls;e.textContent=text;box.appendChild(e);return e};
const setv=$('setv'),tok=$('tok'),saveBtn=tok.nextElementSibling;
Array.from(setv.children).filter(e=>e.tagName=='P').forEach(e=>e.remove());
const account=document.createElement('div');account.className='sec';setv.insertBefore(account,$('opts'));
make('h4','','>> ACCOUNT',account);const acc=make('div','item','',account),accTop=make('div','top','',acc);
make('span','','Olymp Trade Token',accTop);const state=make('span','','',accTop);
make('p','','Use a demo account only. The token is stored on this phone.',acc);
acc.appendChild(tok);acc.appendChild(saveBtn);saveBtn.className='full';saveBtn.textContent='SAVE TOKEN';
const GROUPS={'SIGNAL QUALITY':[['noise','Noise Rejection','Skips the signal when the last completed candle is nearly flat.']],
 'FILTERS':[['vol','Volatility Guard','Skips the signal when a candle is more than 3 times the usual size.'],
  ['session','Session Filter','Limits live forex to London and New York hours. OTC is not affected.'],
  ['sync','Momentum Sync','Waits 2 seconds and cancels the signal if price moved against it.']]};
opts=function(){const box=$('opts');box.textContent='';state.textContent=S.token?'SAVED':'MISSING';state.className=S.token?'g':'red';
 let engine;
 Object.keys(GROUPS).forEach(name=>{const sec=make('div','sec','',box);make('h4','','>> '+name,sec);
  GROUPS[name].forEach(([k,title,desc])=>{const i=make('div','item','',sec),top=make('div','top','',i);make('span','',title,top);
   const b=make('button','sw'+(S.set[k]?' on':''),'',top);b.onclick=()=>{S.set[k]=!S.set[k];save();opts()};make('p','',desc,i)})});
 engine=make('div','sec','',box);make('h4','','>> ENGINE CONFIG',engine);const i=make('div','item','',engine);
 make('div','top','Tick Resolution',i);make('p','','Candle size used for analysis.',i);const seg=make('div','seg','',i);
 [1,5].forEach(m=>{const b=make('button',S.set.size==m?'on':'','M'+m,seg);b.onclick=()=>{S.set.size=m;save();opts()}});
 const d=make('button','full','RESTORE DEFAULTS',box);
 d.onclick=()=>{S.set={size:1,vol:false,noise:false,session:false,sync:false,engine:'local'};save();engines();opts()}};
'''

head, tail = base.PAGE.rsplit('</script>', 1)
base.PAGE = head.replace('</style>', CSS + '</style>') + JS + '</script>' + tail


class handler(skin.handler):
    pass
