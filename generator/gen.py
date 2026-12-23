"""Ropebreak question generator.
Reads the collected Wikipedia/Wikidata data in raw/ and writes questions.json + a GENQ block for index.html.
"""
import json, re, math, itertools, collections, unicodedata
from titles_cfg import TITLES
from parse_hof import hof

W = json.load(open('raw/wrestlers.json'))
RES = json.load(open('raw/resolved.json'))
COL = json.load(open('raw/collected.json'))
AL = json.load(open('raw/aliases.json'))
TIER = {t[0]: t[3] for t in TITLES}

# ---------- lineage fix: the original Cruiserweight title (1991-2007) began as WCW's and became WWE's after
# the WWF bought WCW in 2001. Wikipedia lists it all on the "WCW" list, so split it at the ownership change:
# reigns before WWF's SmackDown branding stay WCW; reigns from the WWF takeover on also count as WWE Cruiserweight
# (alongside the 2016-2022 title). Reigns in the 2001 overlap count for both.
def split_cruiserweight():
    t = COL['titles']
    if 'wcwcw' not in t or 'cw' not in t: return
    R = t['wcwcw']['r']
    sep = [i for i, r in enumerate(R) if r.get('y') is None and any(p[0] == 'WWE' for p in r['p'])]
    if not sep: return
    takeover = sep[0]
    rebrand = next((i for i in sep if any('SmackDown' in p[0] for p in R[i]['p'])), takeover)
    t['wcwcw']['r'] = R[:rebrand]
    last = max(i for i, r in enumerate(R) if r.get('y'))   # rows after this are the page's combined-reigns table
    t['cw']['r'] = R[takeover + 1:last + 1] + t['cw']['r']
split_cruiserweight()
THIS_YEAR = 2026

# ---------- people ----------
def canon(target):
    """link target -> canonical article title of a human, or None"""
    r = RES.get(target)
    if r is None:
        if target in W: return target
        return None
    if not r or not r.get('human'): return None
    if r.get('via') in ('alias', 'alias2') and r['title'] not in W: return None
    t = r['title']
    if t not in W and RES.get(t) and not RES[t].get('human'): return None
    return t

def info(t):
    if t in W: return W[t]['links'], W[t]['label']
    for r in RES.values():
        if r and r.get('title') == t: return r.get('links') or 5, r.get('label', t)
    return 5, t

texts = collections.defaultdict(collections.Counter)   # canonical -> link texts used
def add(target, text):
    c = canon(target)
    if not c: return None
    txt = re.sub(r'\s+', ' ', text.replace('"', '').replace("''", '')).strip()
    if txt and '&' not in txt and not re.search(r'\band\b', txt): texts[c][txt] += 1
    return c

# ---------- containers: each becomes one or more questions ----------
Q = []          # {id,t,people:set,kind,era(year),tier}
def q(id, t, ppl, kind, year, tier, minn=3, maxn=400):
    ppl = set(p for p in ppl if p)
    if minn <= len(ppl) <= maxn:
        Q.append({'id': id, 't': t, 'p': ppl, 'kind': kind, 'year': year, 'tier': tier})

# titles
title_people = {}
for tid, d in COL['titles'].items():
    allp, bydec = set(), collections.defaultdict(set)
    for r in d['r']:
        ps = [add(t, x) for t, x in r['p']]
        for p in ps:
            if not p: continue
            allp.add(p)
            if r['y']: bydec[r['y'] // 10 * 10].add(p)
    title_people[tid] = allp
    yrs = [r['y'] for r in d['r'] if r['y']]
    mid = sorted(yrs)[len(yrs) // 2] if yrs else 2000
    q('t_' + tid, 'Held ' + d['name'], allp, 'title', mid, d['tier'])
    if len(bydec) > 1:
        for dec, ps in bydec.items():
            q('td_%s_%d' % (tid, dec), 'Won %s in the %ds' % (d['name'], dec), ps, 'title_dec', dec + 5, d['tier'])

# title pairs ("held both")
major = [t for t in title_people if TIER.get(t, 3) <= 2 and len(title_people[t]) >= 5]
names = {t: COL['titles'][t]['name'] for t in title_people}
for a, b in itertools.combinations(major, 2):
    both = title_people[a] & title_people[b]
    if len(both) >= 4:
        q('tp_%s_%s' % (a, b), 'Held both %s and %s' % (names[a], names[b]), both, 'pair', 1995, max(TIER[a], TIER[b]))

# events
wm_all, wm_dec, rr_dec = set(), collections.defaultdict(set), collections.defaultdict(set)
for eid, e in COL['events'].items():
    ps = set(add(t, x) for t, x in e['p'])
    ps.discard(None)
    m = re.search(r'(19|20)\d\d', e['name'])
    year = int(m.group(0)) if m else None
    if eid.startswith('wm'):
        n = int(eid[2:]); year = 1984 + n
        wm_all |= ps; wm_dec[year // 10 * 10] |= ps
        q('e_' + eid, 'Wrestled at WrestleMania %d (%d)' % (n, year), ps, 'event', year, 1, minn=6)
    elif e['kind'] == 'rumble_m':
        rr_dec[year // 10 * 10] |= ps
        q('e_' + eid, "Entered the %d men's Royal Rumble match" % year, ps, 'rumble', year, 1, minn=15)
    elif e['kind'] == 'rumble_w':
        q('e_' + eid, "Entered the %d women's Royal Rumble match" % year, ps, 'rumble', year, 1, minn=15)
    elif e['kind'] == 'card' and not eid.endswith('card'):
        q('e_' + eid, 'Wrestled at ' + e['name'], ps, 'event', year or 2000, e['tier'], minn=6)
for dec, ps in wm_dec.items():
    q('wmd_%d' % dec, 'Wrestled at a WrestleMania in the %ds' % dec, ps, 'event_dec', dec + 5, 1)
for dec, ps in rr_dec.items():
    q('rrd_%d' % dec, "Entered a men's Royal Rumble match in the %ds" % dec, ps, 'event_dec', dec + 5, 1)

# WWE Hall of Fame
H = hof(open('raw/wt/WWE Hall of Fame.txt').read())
hof_all, hof_cls, hof_dec = set(), collections.defaultdict(set), collections.defaultdict(set)
unres_hof = []
for h in H:
    if h['cat'] not in ('Individual', 'Group', 'Legacy'): continue
    for t, x in h['p']:
        c = add(t, x)
        if not c:
            if t not in RES and t not in W: unres_hof.append(t)
            continue
        hof_all.add(c); hof_dec[h['y'] // 10 * 10].add(c)
        if h['cat'] != 'Legacy': hof_cls[h['y']].add(c)
q('hof_all', 'Inducted into the WWE Hall of Fame', hof_all, 'hof', 2000, 1)
for y, ps in hof_cls.items():
    q('hof_%d' % y, 'WWE Hall of Fame class of %d' % y, ps, 'hof_class', y, 1, minn=4)
for d, ps in hof_dec.items():
    q('hofd_%d' % d, 'Inducted into the WWE Hall of Fame in the %ds' % d, ps, 'hof', d + 5, 1)

# cross: Hall of Famers who held a title; Rumble entrants who held a title
for tid in [t for t in major if TIER[t] == 1]:
    q('hx_' + tid, 'WWE Hall of Famer who held ' + names[tid], hof_all & title_people[tid], 'pair', 1995, 1, minn=4)

# who counts as a wrestler (vs. a celebrity who appeared once)
WREST = set(W) | {r['title'] for r in RES.values() if r and r.get('wrestler')}
for ps in title_people.values(): WREST |= ps
for x in Q:
    if x['kind'] == 'rumble': WREST |= x['p']
# birthplace (Wikidata)
B = json.load(open('raw/birth.json'))
# Corrections where Wikidata's birthplace is wrong (checked against Wikipedia; reported by players)
BIRTH_FIX = {'Ken Anderson (wrestler)': {'country': 'United States', 'state': 'Wisconsin'}}  # Mr. Kennedy: Wisconsin Rapids, WI
for _p, _v in BIRTH_FIX.items(): B[_p] = {**B.get(_p, {}), **_v}
allpeople = set(p for x in Q for p in x['p'])
groups = {'hof': hof_all, 'wm': wm_all, 'rr': set().union(*rr_dec.values()) if rr_dec else set(),
          'world': title_people.get('wwe', set()) | title_people.get('whc02', set()) | title_people.get('univ', set()) | title_people.get('whc23', set()) | title_people.get('wcw', set()),
          'ic': title_people.get('ic', set()), 'us': title_people.get('us', set())}
gname = {'hof': 'and inducted into the WWE Hall of Fame', 'wm': 'and wrestled at WrestleMania', 'rr': "and entered a men's Royal Rumble match",
         'world': 'and held a WWE or WCW world title', 'ic': 'and held the Intercontinental Championship', 'us': 'and held the United States Championship'}
places = collections.defaultdict(set)
for p in allpeople:
    if p not in WREST: continue                  # "Wrestler born in..." only counts wrestlers
    b = B.get(p, {})
    if b.get('country') and b['country'] != 'United States': places[b['country']].add(p)
    if b.get('state'): places[b['state']].add(p)
for pl, ps in places.items():
    slug = re.sub(r'\W+', '', pl.lower())
    q('b_' + slug, 'Wrestler born in ' + pl, ps, 'birth', 2000, 1, minn=5)
    for g, gp in groups.items():
        q('bx_%s_%s' % (slug, g), 'Born in %s %s' % (pl, gname[g]), ps & gp, 'birth_x', 2000, 1, minn=4)

# ---------- fame & names ----------
appear = collections.Counter(p for x in Q for p in x['p'])
people = sorted(appear)
def fame(p):
    links, _ = info(p)
    if p not in WREST: links = min(links, 8)          # celebrities: real answers, but never the "obvious" one
    return 0.72 * math.log1p(links) / math.log1p(120) + 0.28 * math.log1p(appear[p]) / math.log1p(max(appear.values()))
F = {p: fame(p) for p in people}
rank = {p: i for i, p in enumerate(sorted(people, key=lambda p: -F[p]))}
def gtier(p):
    r = rank[p]
    return 1 if r < 50 else 2 if r < 150 else 3 if r < 350 else 4 if r < 700 else 5

def strip_dab(t): return re.sub(r'\s*\([^)]*\)$', '', t).strip()
# names where the most-used link text is an old gimmick name rather than the name fans know
DISPLAY_FIX = {'Chris Candido': 'Chris Candido', 'Pac (wrestler)': 'Neville (PAC)', 'Mike Santana': 'Cruz Montana'}
def display(p):
    if p in DISPLAY_FIX: return DISPLAY_FIX[p]
    c = texts.get(p)
    if c:
        best = c.most_common(1)[0][0]
        full = strip_dab(p)
        # "Luke" -> "Bushwhacker Luke", "Bradshaw" -> "John Bradshaw Layfield"
        if best != full and re.search(r'\b%s\b' % re.escape(best), full) and len(full.split()) - len(best.split()) <= 2:
            return full
        return best
    return strip_dab(info(p)[1])
alias_of = collections.defaultdict(set)
for a, ts in AL.items():
    if len(ts) == 1 and len(a) >= 3: alias_of[ts[0]].add(a)
# hand-curated nicknames from the written questions (Stone Cold, JBL, HBK, Taker...)
HAND = collections.defaultdict(set)
_src = open(__import__('pathlib').Path(__file__).resolve().parent.parent/'index.html',encoding='utf-8').read()
_src = _src[_src.find('const CATS=['):_src.find('const EXTRA=')]
for m in re.finditer(r'([^;`|]+)\|[1-5]\|([^;`]+)', _src):
    for a in m.group(2).split(','): HAND[m.group(1).strip().lower()].add(a.strip())
EXTRA_NICK = {'John Bradshaw Layfield': ['JBL', 'Bradshaw'], 'Stone Cold Steve Austin': ['Stone Cold', 'Austin', 'Steve Austin'], 'The Undertaker': ['Taker', 'Undertaker'],
              'Shawn Michaels': ['HBK'], 'Triple H': ['HHH', 'Hunter Hearst Helmsley'], 'Chris Jericho': ['Y2J'], 'Rob Van Dam': ['RVD'], 'Randy Savage': ['Macho Man'],
              'The Rock': ['Rock', 'Rocky Maivia'], 'Mankind': ['Mick Foley', 'Cactus Jack', 'Dude Love'], 'André the Giant': ['Andre', 'Andre the Giant'], 'Bret Hart': ['Hitman'],
              'Hulk Hogan': ['Hogan', 'Hollywood Hogan'], 'Big Show': ['The Giant', 'Paul Wight'], 'Dean Ambrose': ['Jon Moxley', 'Moxley'], 'Daniel Bryan': ['Bryan Danielson'],
              'MJF': ['Maxwell Jacob Friedman'], 'Kevin Nash': ['Diesel'], 'Razor Ramon (Scott Hall)': ['Scott Hall', 'Razor Ramon'], 'X-Pac': ['Sean Waltman', '1-2-3 Kid', 'Syxx']}
def aliases(p):
    s = set(texts.get(p, {}).keys()) | {strip_dab(p), strip_dab(info(p)[1])} | alias_of.get(p, set())
    s |= HAND.get(display(p).lower(), set()) | set(EXTRA_NICK.get(display(p), [])) | set(EXTRA_NICK.get(DN.get(p, ''), []))
    d = display(p).lower()
    return sorted(x for x in s if x and x.lower() != d and len(x) <= 40)

# make display names unique
DN = {}
seen = collections.Counter(display(p) for p in people)
for p in people:
    d = display(p)
    DN[p] = d if seen[d] == 1 else '%s (%s)' % (d, strip_dab(p) if strip_dab(p) != d else p)

# ---------- difficulty & rarity ----------
def difficulty(x):
    ps = x['p']; n = len(ps)
    top = sum(1 for p in ps if rank[p] < 180)
    mid = sum(1 for p in ps if rank[p] < 600)
    yr = x['year'] or 2000
    if x['kind'] == 'pair' and top < 4: return 'hard'
    if top >= 5 and yr >= 1995 and x['tier'] <= 2 and x['kind'] not in ('hof_class',): return 'easy'
    if top >= 3 and yr >= 1985: return 'medium'
    if mid >= 3: return 'hard'
    return 'hard' if top >= 1 else None   # None = too obscure, dropped

def rarity(x):
    ps = sorted(x['p'], key=lambda p: -F[p]); n = len(ps); out = {}
    for i, p in enumerate(ps):
        loc = 1 if i < max(1, n * .12) else 2 if i < n * .3 else 3 if i < n * .55 else 4 if i < n * .8 else 5
        out[p] = max(1, min(5, round((gtier(p) + loc) / 2)))
    return out

def ease(x):
    top = sorted((F[p] for p in x['p']), reverse=True)[:6]
    top += [0] * (6 - len(top))
    yr = x['year'] or 2000
    recency = 1.0 if yr >= 1997 else 0.85 if yr >= 1985 else 0.7
    k = {'title': 1.0, 'event': 1.0, 'rumble': 1.0, 'event_dec': 1.05, 'hof': 1.05, 'birth': 0.95,
         'title_dec': 0.95, 'hof_class': 0.85, 'pair': 0.85, 'birth_x': 0.85}.get(x['kind'], 1)
    return sum(top) / 6 * recency * k * (1 if x['tier'] <= 2 else 0.85)
final = []
for x in Q:
    if difficulty(x) is None: continue
    x['e'] = ease(x); final.append(x)
final.sort(key=lambda x: -x['e'])
n = len(final)
# Daily uses 6 easy + 1 medium a day, SMARK 7 hard: split roughly 45% / 10% / 45%
for i, x in enumerate(final):
    x['d'] = 'easy' if i < n * .45 else 'medium' if i < n * .55 else 'hard'
    x['r'] = rarity(x)

# ---------- write ----------
json.dump(people,open('genq_people.json','w'))
idx = {p: i for i, p in enumerate(people)}
def b36(n):
    s = ''
    while True:
        n, r = divmod(n, 36); s = '0123456789abcdefghijklmnopqrstuvwxyz'[r] + s
        if n == 0: return s
ALI = {p: [a for a in aliases(p) if a.lower() != DN[p].lower()] for p in people}
owners = collections.defaultdict(set)
for p, al in ALI.items():
    for a in al: owners[a.lower()].add(p)
dnl = {DN[p].lower(): p for p in people}
def keep(p, a):
    k = a.lower()
    if k in dnl and dnl[k] != p: return False          # someone else's name
    if a in EXTRA_NICK.get(DN[p], []) or a in EXTRA_NICK.get(display(p), []): return True
    if len(owners[k]) > 1:                               # shared nickname: only the most famous owner keeps it
        cnt = lambda x: sum(v for t, v in texts.get(x, {}).items() if t.lower() == k)
        return p == max(owners[k], key=lambda x: (cnt(x), F[x]))
    return True
GENQ = {'p': [DN[p] for p in people],
        'a': ['|'.join(a for a in ALI[p] if keep(p, a)) for p in people],
        'f': [int(20 + 80 * F[p]) for p in people],
        'q': []}
for x in final:
    ps = sorted(x['p'], key=lambda p: x['r'][p])
    GENQ['q'].append([x['id'], x['t'], ','.join(b36(idx[p]) for p in ps), ''.join(str(x['r'][p]) for p in ps), x['d']])
json.dump(GENQ, open('genq.json', 'w'), ensure_ascii=False, separators=(',', ':'))
c = collections.Counter(x['d'] for x in final)
k = collections.Counter(x['kind'] for x in final)
print('questions', len(final), dict(c), dict(k))
print('people', len(people), 'answers', sum(len(x['p']) for x in final))
print('unresolved HOF names', len(unres_hof), unres_hof[:20])
