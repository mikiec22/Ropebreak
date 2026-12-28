import json, os, re
from events_cfg import EVENTS
from titles_cfg import TITLES
from parse_wt import results, rumble
from parse_titles import reigns
from export import cache_raw
RED=json.load(open('raw/redirects.json'))
def wt(pg,hops=0):
    pg=RED.get(pg,pg); p=cache_raw(pg)
    if not os.path.exists(p): return None
    t=open(p,encoding='utf-8').read()
    m=re.match(r'\s*#REDIRECT\s*\[\[([^\]#|]+)',t,flags=re.I)   # follow "List of X" -> "X#Reigns" redirects
    return wt(m.group(1).strip(),hops+1) if m and hops<3 else t
ev={}
for eid,name,pg,kind,tier in EVENTS:
    t=wt(pg)
    if not t: print('nofile',pg); continue
    if kind=='rumble':
        r=rumble(t)
        for k,v in r.items():
            if k.startswith('men') and len(v)>=20: ev[eid+'m']={'name':name,'kind':'rumble_m','tier':tier,'p':v}
            if k.startswith('women') and len(v)>=20: ev[eid+'w']={'name':name.replace('Royal Rumble',"women's Royal Rumble"),'kind':'rumble_w','tier':tier,'p':v}
        r2=results(t)
        if r2: ev[eid+'card']={'name':name.replace('the ','')+' event','kind':'card','tier':2,'p':r2}
    else:
        r=results(t)
        ev[eid]={'name':name,'kind':'card','tier':tier,'p':r}
tit={}
import hashlib
for tid,name,pg,tier in TITLES:
    from parse_wt_titles import reigns_wt
    w=wt(pg)
    has_html=os.path.exists(os.path.join('raw/pages',hashlib.md5(pg.encode()).hexdigest()+'.html'))
    r=reigns(pg) if has_html else []
    if not r:
        # no saved HTML copy (or it parsed empty): use the weekly wikitext export on its own
        r=reigns_wt(w) if w else []
        if len(r)<3: print('notitle',tid,pg); continue
    elif w:
        # add champions crowned since the cached page was saved, from the weekly wikitext export
        have={(x[0],rr['y']) for rr in r for x in rr['p']}
        for rr in reigns_wt(w):
            if rr['y'] and rr['y']>=max((x['y'] or 0) for x in r)-1 and not all((x[0],rr['y']) in have for x in rr['p']):
                r.append(rr)
    tit[tid]={'name':name,'tier':tier,'r':r}
json.dump({'events':ev,'titles':tit},open('raw/collected.json','w'))
for k,v in list(ev.items()):
    if len(v['p'])<8: print('SMALL',k,len(v['p']))
print('events',len(ev),'titles',len(tit))
print({k:len(v['p']) for k,v in ev.items() if k.startswith(('rr','wm1','wm4'))})
# every linked name, so resolve2/resolve3 can match new wrestlers from new shows
_T=set(json.load(open('raw/alltargets.json'))) if os.path.exists('raw/alltargets.json') else set()
for _e in ev.values(): _T|={t for t,x in _e['p']}
for _d in tit.values():
    for _r in _d['r']: _T|={t for t,x in _r['p']}
json.dump(sorted(_T),open('raw/alltargets.json','w'))
