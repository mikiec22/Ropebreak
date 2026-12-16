import json, time
from resolve2 import sparql
G=json.load(open('genq_people.json'))
import os
out=json.load(open('raw/birth.json')) if os.path.exists('raw/birth.json') else {}
G=[g for g in G if g not in out]
print('birthplaces to look up',len(G))
for i in range(0,len(G),120):
    b=G[i:i+120]; vals=' '.join('"%s"@en'%x.replace('\\','\\\\').replace('"','\\"') for x in b)
    q='''SELECT ?name ?cl ?stl ?by WHERE { VALUES ?name {%s}
      ?art schema:name ?name ; schema:isPartOf <https://en.wikipedia.org/> ; schema:about ?p .
      OPTIONAL { ?p wdt:P19 ?pl . ?pl wdt:P17 ?c . ?c rdfs:label ?cl FILTER(lang(?cl)="en")
                 OPTIONAL { ?pl wdt:P131* ?st . ?st wdt:P31 wd:Q35657 . ?st rdfs:label ?stl FILTER(lang(?stl)="en") } }
      OPTIONAL { ?p wdt:P569 ?b BIND(YEAR(?b) AS ?by) } }'''%vals
    for r in sparql(q):
        n=r['name']['value']; d=out.setdefault(n,{})
        if 'cl' in r: d['country']=r['cl']['value']
        if 'stl' in r: d['state']=r['stl']['value']
        if 'by' in r: d['born']=int(float(r['by']['value']))
    time.sleep(1)
json.dump(out,open('raw/birth.json','w'))
from collections import Counter
print(len(out),Counter(v.get('country') for v in out.values()).most_common(15)); print(Counter(v.get('state') for v in out.values()).most_common(12))
