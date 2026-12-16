"""Resolve WWE Hall of Fame names that are redirects or not tagged as wrestlers (e.g. Gene Okerlund)."""
import json, re, urllib.request, urllib.parse, html
from resolve2 import sparql
from parse_hof import hof
UA = "RopebreakTriviaBuilder/0.1 (trivia question generator)"
W = json.load(open('raw/wrestlers.json')); RES = json.load(open('raw/resolved.json'))
H = hof(open('raw/wt/WWE Hall of Fame.txt', encoding='utf-8').read())
need = sorted(set(t for h in H for t, x in h['p'] if t not in RES and t not in W and h['cat'] in ('Individual', 'Group', 'Legacy')))
need = [t for t in need if t not in ('Individual', 'Group', 'Celebrity', 'Warrior Award', 'Legacy')]
if need:
    unq = lambda t: re.sub(r'\s+', ' ', re.sub(r'"[^"]*"\s*', '', t)).strip()
    cand = {t: unq(t) for t in need}
    data = urllib.parse.urlencode({'pages': '\n'.join(set(cand.values())), 'curonly': '1', 'action': 'submit'}).encode()
    try: x = urllib.request.urlopen(urllib.request.Request('https://en.wikipedia.org/wiki/Special:Export', data=data, headers={'User-Agent': UA}), timeout=180).read().decode()
    except Exception as e: print('hof_fix export failed', e); x = ''
    red = {}
    for m in re.finditer(r'<title>(.*?)</title>.*?<text[^>]*>(.*?)</text>', x, flags=re.S):
        t = html.unescape(m.group(1)); b = html.unescape(m.group(2)); r = re.match(r'\s*#redirect\s*\[\[([^\]#|]+)', b, flags=re.I)
        red[t] = r.group(1).strip() if r else t
    tg = {t: red.get(c, c) for t, c in cand.items()}
    vals = ' '.join('"%s"@en' % v.replace('"', '\\"') for v in set(tg.values()))
    q = '''SELECT ?name ?links (SAMPLE(?h) AS ?hum) ?label WHERE { VALUES ?name {%s}
     ?art schema:name ?name ; schema:isPartOf <https://en.wikipedia.org/> ; schema:about ?p . ?p wikibase:sitelinks ?links .
     OPTIONAL{?p wdt:P31 ?h FILTER(?h=wd:Q5)} OPTIONAL{?p rdfs:label ?label FILTER(lang(?label)="en")} } GROUP BY ?name ?links ?label''' % vals
    got = {r['name']['value']: r for r in sparql(q)}
    for t, v in tg.items():
        if v in W: RES[t] = {'title': v, 'human': True, 'wrestler': True, 'links': W[v]['links'], 'label': W[v]['label'], 'via': 'redirect'}
        elif v in got:
            r = got[v]; RES[t] = {'title': v, 'human': 'hum' in r, 'wrestler': False, 'links': int(r['links']['value']), 'label': r.get('label', {}).get('value', v), 'via': 'redirect'}
            RES.setdefault(v, {k: val for k, val in RES[t].items() if k != 'via'})
    json.dump(RES, open('raw/resolved.json', 'w'))
print('hof_fix: resolved', len(need), 'names')
