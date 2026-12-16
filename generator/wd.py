import json, urllib.request, urllib.parse
UA="RopebreakTriviaBuilder/0.1 (trivia question generator)"
q='''SELECT ?p ?title ?label ?links ?birth ?country WHERE {
 ?p wdt:P106 wd:Q13474373 ; wdt:P31 wd:Q5 ; wikibase:sitelinks ?links .
 ?art schema:about ?p ; schema:isPartOf <https://en.wikipedia.org/> ; schema:name ?title .
 OPTIONAL { ?p rdfs:label ?label FILTER(lang(?label)="en") }
 OPTIONAL { ?p wdt:P569 ?birth }
}'''
u="https://query.wikidata.org/sparql?"+urllib.parse.urlencode({'query':q,'format':'json'})
r=urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':UA,'Accept':'application/sparql-results+json'}),timeout=120)
d=json.load(r)['results']['bindings']
out={}
for b in d:
    t=b['title']['value']
    if t in out: continue
    out[t]={'qid':b['p']['value'].rsplit('/',1)[1],'label':b.get('label',{}).get('value',t),'links':int(b['links']['value']),'birth':b.get('birth',{}).get('value','')[:4]}
json.dump(out,open('raw/wrestlers.json','w'))
print(len(out)); 
for t in sorted(out,key=lambda k:-out[k]['links'])[:15]: print(t,out[t]['links'])
