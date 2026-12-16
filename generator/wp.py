import json, os, time, urllib.request, urllib.parse, hashlib, sys
UA="RopebreakTriviaBuilder/0.1 (trivia question generator)"
CACHE='raw/pages'; os.makedirs(CACHE,exist_ok=True)
def get(url):
    for i in range(5):
        try:
            return urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':UA}),timeout=60).read()
        except urllib.error.HTTPError as e:
            if e.code==404: return None
            time.sleep([8,20,40,60,90][i])
    return None
def page(title):
    f=os.path.join(CACHE,hashlib.md5(title.encode()).hexdigest()+'.html')
    if os.path.exists(f): return open(f,encoding='utf-8').read()
    if os.environ.get('RB_OFFLINE'): return None
    h=get('https://en.wikipedia.org/api/rest_v1/page/html/'+urllib.parse.quote(title.replace(' ','_'),safe=''))
    time.sleep(1.2)
    if h is None: return None
    h=h.decode('utf-8'); open(f,'w',encoding='utf-8').write(h); return h
def search(q,n=5):
    u='https://en.wikipedia.org/w/api.php?'+urllib.parse.urlencode({'action':'query','list':'search','srsearch':q,'format':'json','srlimit':n})
    r=get(u); time.sleep(0.5)
    return [x['title'] for x in json.loads(r)['query']['search']] if r else []
if __name__=='__main__':
    for q in sys.argv[1:]: print(q,'->',search(q))
