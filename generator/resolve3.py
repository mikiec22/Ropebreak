import json, re, urllib.request, urllib.parse, html, time
from resolve2 import sparql
UA="RopebreakTriviaBuilder/0.1 (trivia question generator)"
W=json.load(open('raw/wrestlers.json')); out=json.load(open('raw/resolved.json')); rest=json.load(open('raw/unresolved.json'))
AL={k:set(v) for k,v in json.load(open('raw/aliases.json')).items()}
def best(c): return max(c,key=lambda t:W.get(t,{}).get('links',0))
def key(t): return re.sub(r'\s*\((?:professional )?wrestler[^)]*\)|\s*\(entertainer\)|\s*\(born \d+\)','',t).lower().strip()
def unq(t): return re.sub(r'\s+',' ',re.sub(r'"[^"]*"\s*','',t)).strip()
# 1) redirects via Special:Export
red={}
for i in range(0,len(rest),60):
    b=rest[i:i+60]
    data=urllib.parse.urlencode({'pages':'\n'.join(b),'curonly':'1','action':'submit'}).encode()
    for k in range(5):
        try: x=urllib.request.urlopen(urllib.request.Request('https://en.wikipedia.org/wiki/Special:Export',data=data,headers={'User-Agent':UA}),timeout=180).read().decode(); break
        except Exception as e: print('err',e); time.sleep(30*(k+1)); x=''
    for m in re.finditer(r'<title>(.*?)</title>.*?<text[^>]*>(.*?)</text>',x,flags=re.S):
        t=html.unescape(m.group(1)); body=html.unescape(m.group(2))
        r=re.match(r'\s*#redirect\s*\[\[([^\]#|]+)',body,flags=re.I)
        if r: red[t]=r.group(1).strip()
    time.sleep(3)
print('redirects found',len(red))
need=[v for v in set(red.values()) if v not in W and v not in out]
for i in range(0,len(need),150):
    b=need[i:i+150]; vals=' '.join('"%s"@en'%x.replace('\\','\\\\').replace('"','\\"') for x in b)
    q='''SELECT ?name ?links (SAMPLE(?h) AS ?hum) (SAMPLE(?w) AS ?wr) ?label WHERE { VALUES ?name {%s}
     ?art schema:name ?name ; schema:isPartOf <https://en.wikipedia.org/> ; schema:about ?p . ?p wikibase:sitelinks ?links .
     OPTIONAL{?p wdt:P31 ?h FILTER(?h=wd:Q5)} OPTIONAL{?p wdt:P106 ?w FILTER(?w=wd:Q13474373)}
     OPTIONAL{?p rdfs:label ?label FILTER(lang(?label)="en")} } GROUP BY ?name ?links ?label'''%vals
    for r in sparql(q):
        n=r['name']['value']; out[n]={'title':n,'human':'hum' in r,'wrestler':'wr' in r,'links':int(r['links']['value']),'label':r.get('label',{}).get('value',n)}
for t in rest:
    tgt=red.get(t)
    if tgt:
        if tgt in W: out[t]={'title':tgt,'human':True,'wrestler':True,'links':W[tgt]['links'],'label':W[tgt]['label'],'via':'redirect'}
        elif tgt in out and out[tgt].get('title')==tgt: out[t]=dict(out[tgt],via='redirect')
# 2) quotes / aliases with best match
for t in rest:
    if t in out: continue
    for k in (key(t),key(unq(t)),unq(t).lower()):
        c=AL.get(k)
        if c: tt=best(c); out[t]={'title':tt,'human':True,'wrestler':True,'links':W.get(tt,{}).get('links',5),'label':W.get(tt,{}).get('label',tt),'via':'alias2'}; break
still=[t for t in rest if t not in out]
json.dump(out,open('raw/resolved.json','w')); json.dump(still,open('raw/unresolved.json','w'))
print('resolved total',len(out),'still',len(still)); print(still)
