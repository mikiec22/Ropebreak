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
