import os
import json, urllib.request, urllib.parse, re, time
UA="RopebreakTriviaBuilder/0.1 (trivia question generator)"
def sparql(q):
    u="https://query.wikidata.org/sparql"
    data=urllib.parse.urlencode({'query':q}).encode()
    for i in range(5):
        try: return json.load(urllib.request.urlopen(urllib.request.Request(u,data=data,headers={'User-Agent':UA,'Accept':'application/sparql-results+json','Content-Type':'application/x-www-form-urlencoded'}),timeout=120))['results']['bindings']
        except Exception as e: print('sparql err',e); time.sleep(65)
    return []
if __name__=="__main__":
    W=json.load(open('raw/wrestlers.json'))
    T=json.load(open('raw/alltargets.json'))
    out=json.load(open('raw/resolved.json')) if os.path.exists('raw/resolved.json') else {}
    for t in T:
        if t in W: out[t]={'title':t,'human':True,'wrestler':True,'links':W[t]['links'],'label':W[t]['label']}
    rest=[t for t in T if t not in out]
    print('known',len(out),'new to look up',len(rest))
    # direct article lookup for the rest (non-wrestler humans, teams, wrestlers without occupation)
    for i in range(0,len(rest),150):
        b=rest[i:i+150]
        vals=' '.join('"%s"@en'%x.replace('\\','\\\\').replace('"','\\"') for x in b)
        q='''SELECT ?name ?p ?links (SAMPLE(?h) AS ?hum) (SAMPLE(?w) AS ?wr) ?label WHERE { VALUES ?name {%s}
         ?art schema:name ?name ; schema:isPartOf <https://en.wikipedia.org/> ; schema:about ?p . ?p wikibase:sitelinks ?links .
         OPTIONAL{?p wdt:P31 ?h FILTER(?h=wd:Q5)} OPTIONAL{?p wdt:P106 ?w FILTER(?w=wd:Q13474373)}
         OPTIONAL{?p rdfs:label ?label FILTER(lang(?label)="en")} } GROUP BY ?name ?p ?links ?label'''%vals
        for r in sparql(q):
            n=r['name']['value']; out[n]={'title':n,'human':'hum' in r,'wrestler':'wr' in r,'links':int(r['links']['value']),'label':r.get('label',{}).get('value',n)}
        time.sleep(1)
    rest=[t for t in T if t not in out]
    print('after direct',len(out),'rest (redirects?)',len(rest))
    # alias index of wrestlers: labels + altLabels
    q='''SELECT ?title ?alt WHERE { ?p wdt:P106 wd:Q13474373 . ?art schema:about ?p ; schema:isPartOf <https://en.wikipedia.org/> ; schema:name ?title .
     { ?p skos:altLabel ?alt FILTER(lang(?alt)="en") } UNION { ?p rdfs:label ?alt FILTER(lang(?alt)="en") } }'''
    AL={}
    for r in sparql(q):
        a=r['alt']['value'].lower().strip(); AL.setdefault(a,set()).add(r['title']['value'])
    json.dump({k:sorted(v) for k,v in AL.items()},open('raw/aliases.json','w'))
    print('aliases',len(AL))
    def key(t): return re.sub(r'\s*\((?:professional )?wrestler[^)]*\)|\s*\(entertainer\)|\s*\(born \d+\)','',t).lower().strip()
    fix=0
    for t in rest:
        c=AL.get(key(t)) or AL.get(t.lower())
        if c and len(c)==1:
            tt=list(c)[0]; out[t]={'title':tt,'human':True,'wrestler':True,'links':W.get(tt,{}).get('links',5),'label':W.get(tt,{}).get('label',tt),'via':'alias'}; fix+=1
    rest=[t for t in T if t not in out]
    print('alias-resolved',fix,'still unresolved',len(rest))
    json.dump(out,open('raw/resolved.json','w')); json.dump(rest,open('raw/unresolved.json','w'))
    print(rest[:80])
    