import urllib.request, urllib.parse, re, os, sys, time, html
UA="RopebreakTriviaBuilder/0.1 (trivia question generator)"
from events_cfg import EVENTS
os.makedirs('raw/wt',exist_ok=True)
def cache_raw(t): return os.path.join('raw/wt',t.replace('/','_')+'.txt')
def export(titles):
    data=urllib.parse.urlencode({'pages':'\n'.join(titles),'curonly':'1','action':'submit'}).encode()
    for i in range(5):
        try:
            x=urllib.request.urlopen(urllib.request.Request('https://en.wikipedia.org/wiki/Special:Export',data=data,headers={'User-Agent':UA}),timeout=180).read().decode('utf-8')
            break
        except Exception as e:
            print('err',e,flush=True); time.sleep(30*(i+1))
    else: return 0
    n=0
    for m in re.finditer(r'<page>.*?<title>(.*?)</title>.*?<text[^>]*>(.*?)</text>',x,flags=re.S):
        t=html.unescape(m.group(1)); body=html.unescape(m.group(2))
        open(cache_raw(t),'w',encoding='utf-8').write(body); n+=1
    return n
if __name__=='__main__':
    titles=[pg for _,_,pg,_,_ in EVENTS]+['WWE Hall of Fame']
    todo=[t for t in titles if not os.path.exists(cache_raw(t))]
    for i in range(0,len(todo),40):
        print('batch',i,export(todo[i:i+40]),flush=True); time.sleep(5)
    miss=[t for t in titles if not os.path.exists(cache_raw(t))]
    print('missing',len(miss),miss[:20])


def read_page(pg, red=None, hops=0):
    """Cached wikitext for pg, following redirects. A redirect to 'Page#Section' returns only that section,
    so e.g. 'Saturday Night's Main Event XL' doesn't pull in every SNME since 1985."""
    import os, re
    p = cache_raw(pg)                            # the page's own file keeps the '#Section' part; redirects.json drops it
    if not os.path.exists(p):
        pg = (red or {}).get(pg, pg); p = cache_raw(pg)
        if not os.path.exists(p): return None
    t = open(p, encoding='utf-8').read()
    m = re.match(r'\s*#REDIRECT\s*:?\s*\[\[([^\]#|]+)(?:#([^\]|]+))?', t, flags=re.I)
    if not m or hops >= 3: return t
    from urllib.parse import unquote
    t2 = read_page(unquote(m.group(1)).replace('_', ' ').strip(), red, hops + 1)
    if t2 is None or not m.group(2): return t2
    anchor = unquote(m.group(2)).strip().replace('_', ' ')
    h = re.search(r'^(=+)\s*' + re.escape(anchor) + r'\s*\1\s*$', t2, flags=re.M)
    if not h: return None                        # section gone: better no data than the whole page
    lvl = len(h.group(1))
    nxt = re.search(r'^={1,%d}[^=].*?={1,%d}\s*$' % (lvl, lvl), t2[h.end():], flags=re.M)
    return t2[h.start(): h.end() + (nxt.start() if nxt else len(t2))]
