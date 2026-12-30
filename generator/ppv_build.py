"""Name that PPV: build 3 match clues for every WWE PPV / premium live event 1990-2026."""
import json, re, os, math
from parse_wt import strip_refs, LINK
from parse_wt_titles import sortname_to_link
from export import cache_raw, read_page

E = json.load(open('raw/ppv_list.json'))
RED = json.load(open('raw/redirects.json'))
W = json.load(open('raw/wrestlers.json'))
RES = json.load(open('raw/resolved.json'))

def fame_of(target):
    t = target if target in W else (RES.get(target) or {}).get('title')
    if t in W: return W[t]['links']
    r = RES.get(target)
    return (r or {}).get('links') or 3

def strip_templates(t):
    for _ in range(4):
        t = re.sub(r'\{\{\s*(?:nowrap|nobr|sic|small|abbr)\s*\|([^{}|]*)(?:\|[^{}]*)?\}\}', r'\1', t, flags=re.I)
        t = re.sub(r'\{\{[^{}]*\}\}', '', t)
    return t

def plain(t):
    """wikitext -> plain text, returns (text, linked targets)"""
    t = sortname_to_link(t)
    tg = [m.group(1).strip() for m in LINK.finditer(t)]
    t = LINK.sub(lambda m: (m.group(2) or m.group(1)), t)
    t = strip_templates(t)
    t = re.sub(r'<[^>]+>', ' ', t)
    t = re.sub(r"'{2,}", '', t)
    t = re.sub(r'\s+', ' ', t).strip()
    return t, tg

KW = r'(?:by |via |in |to win|to retain|to become|to earn|to capture|to unify|after |when |at |with a |with an |for the |and won|and retained)'
def cut_depth0(s, pattern):
    depth = 0
    for i, ch in enumerate(s):
        if ch == '(': depth += 1
        elif ch == ')': depth = max(0, depth - 1)
        elif depth == 0 and re.match(pattern, s[i:], flags=re.I) and (i == 0 or s[i - 1] == ' '):
            return s[:i].strip(' ,;')
    return s.strip(' ,;')

def matchup(text):
    text = re.sub(r'\((?:with|accompanied by)[^()]*(?:\([^()]*\)[^()]*)*\)', '', text, flags=re.I)
    text = re.sub(r'\s+', ' ', text).strip()
    if ' defeated ' in text:
        a, b = text.split(' defeated ', 1)
        b = cut_depth0(b, KW)
        a = cut_depth0(a, r'(?:and won|won )')
        return '%s vs. %s' % (a, b)
    m = re.match(r'(.+?) (?:vs\.?|versus) (.+?)(?: ended| went| fought| was declared|$)', text)
    if m: return '%s vs. %s' % (m.group(1), cut_depth0(m.group(2), KW))
    m = re.match(r'(.+?) (?:ended in|went to|fought to) ', text)
    if m and ' and ' in m.group(1):
        return m.group(1).replace(' and ', ' vs. ', 1)
    m = re.match(r'(.+?) won (?:the |a |an )?(.+)', text)
    if m: return None   # battle royals / rumbles described as "X won ..." -> use stipulation instead
    return None

GENERIC = re.compile(r'^(singles|tag team|six-man tag team|eight-man tag team|ten-man tag team|mixed tag team|six-woman tag team|eight-woman tag team|women\'s tag team|triple threat|fatal four-way|handicap)\s+match$', re.I)

def matches(wt):
    wt = strip_refs(wt)
    out = []
    for m in re.finditer(r'\|\s*match(\d+)\s*=(.*?)(?=\n\s*\||\n\s*\}\})', wt, flags=re.S):
        n = m.group(1)
        block_end = wt.find('}}', m.end())
        st = re.search(r'\|\s*stip%s\s*=(.*?)(?=\n\s*\||\n\s*\}\})' % n, wt[m.start():block_end + 2 if block_end > 0 else None], flags=re.S)
        txt, tg = plain(m.group(2))
        stip = plain(st.group(1))[0] if st else ''
        stip = re.sub(r'\s+', ' ', stip).strip(' .')
        if re.search(r'dark match|pre-show|kickoff|tapings|Sunday Night Heat|Free for All|Bottom Line', stip + ' ' + txt, flags=re.I) and 'match' in stip.lower() and 'pre' in stip.lower():
            pre = True
        else:
            pre = False
        mu = matchup(txt)
        f = sorted((fame_of(t) for t in tg), reverse=True)[:4]
        out.append({'text': txt, 'm': mu, 's': '' if GENERIC.match(stip) else stip, 'fame': sum(f) / max(1, len(f)), 'n': len(tg), 'pre': pre})
    return out

def norm(s): return re.sub(r'[^a-z0-9]', '', s.lower())
def series_of(name):
    s = name
    alts = {name}
    if s.startswith('WrestleMania') and 'Backlash' not in s: return 'WrestleMania', {'WrestleMania', name}
    if 'In Your House' in s:
        alts.add('In Your House'); sub = re.sub(r'\s*:?\s*In Your House\s*:?\s*', ' ', s).strip()
        if sub: alts.add(sub)
        return s, alts
    fix = {'Super Show-Down': 'Super ShowDown', 'TLC: Tables, Ladders, Chairs... and Stairs': 'TLC: Tables, Ladders & Chairs', 'The Bash': 'The Great American Bash',
           'ECW One Night Stand': 'One Night Stand', 'Roadblock: End of the Line': 'Roadblock', 'Survivor Series: WarGames': 'Survivor Series',
           'Badd Blood: In Your House': 'Bad Blood', 'The Horror Show at Extreme Rules': 'Extreme Rules', 'Worlds Collide: Doomsday': 'Worlds Collide',
           'Vengeance: Night of Champions': 'Vengeance', 'Sunday Night\'s Main Event': 'Sunday Night\'s Main Event'}
    if s in fix: alts.add(fix[s]); s = fix[s]
    if s == 'WrestleMania Backlash': alts.add('Backlash')
    if s.startswith('TLC'): alts |= {'TLC', 'Tables, Ladders & Chairs', 'Tables Ladders and Chairs'}
    if s == 'The Great American Bash': alts |= {'Great American Bash', 'The Bash'}
    if s == 'Survivor Series': alts.add('WarGames')
    if s == 'King and Queen of the Ring': alts.add('King of the Ring')
    if s in ('Super ShowDown',): alts.add('Super Show-Down')
    return s, alts

GIVE = {'Royal Rumble': r'royal rumble', 'Elimination Chamber': r'elimination chamber', 'Money in the Bank': r'money in the bank', 'Hell in a Cell': r'hell in a cell',
        'TLC: Tables, Ladders & Chairs': r'tables, ladders|tlc', 'King of the Ring': r'king of the ring', 'King and Queen of the Ring': r'(king|queen) of the ring',
        'Survivor Series': r'survivor series|wargames', 'Extreme Rules': r'extreme rules', 'Great Balls of Fire': r'great balls', 'Night of Champions': r'champion vs\.? champion',
        'Bragging Rights': r'bragging rights', 'Elimination': r'elimination chamber', 'Clash of Champions': r'clash', 'Fatal 4-Way': r'fatal (4|four)-way',
        'Greatest Royal Rumble': r'royal rumble', 'Taboo Tuesday': r'.^', 'Cyber Sunday': r'.^', 'December to Dismember': r'elimination chamber'}

events = []
for e in E:
    t = read_page(e['page'], RED)                 # section-aware: 'SNME XL' -> just its section of the SNME article
    if not t: continue
    ms = [m for m in matches(t) if m['m'] or m['s']]
    if len(ms) < 3: continue
    series, alts = series_of(e['name'])
    give = re.compile(GIVE.get(series, re.escape(series.lower())), re.I)
    def shown(m): return m['m'] or m['s']
    def is_give(m): return bool(give.search(m['text'] + ' ' + m['s'])) or ('battle royal' in (m['s'] + m['text']).lower())
    main = ms[-1]
    pool = [m for m in ms[:-1] if m['m'] and not is_give(m) and not m['pre'] and len(shown(m)) <= 180]
    if len(pool) < 2:
        pool = [m for m in ms[:-1] if m['m'] and not is_give(m)]
    if len(pool) < 2: continue
    pool.sort(key=lambda m: m['fame'])
    c1 = pool[len(pool) // 4]
    c2 = pool[min(len(pool) - 1, (3 * len(pool)) // 4)]
    if c2 is c1: c2 = pool[-1]
    clues = []
    def scrub(x):
        x = re.sub(r'\s+,', ',', x)
        x = re.sub(r'\b(WrestleMania|Royal Rumble|SummerSlam|Survivor Series)\s+(?:[IVXL]+|\d+|X-Seven|X8|2000)\b', r'\1', x)
        x = re.sub(r'\b(19|20)\d\d\b', '', x)
        x = re.sub(r'^(?:Singles|Standard) match\s*', '', x, flags=re.I)
        return re.sub(r'\s+', ' ', x).strip(' ,')
    for m in (c1, c2, main):
        t = scrub(m['m'] or m['s']); s = scrub(m['s']) if m['m'] else ''
        if s.lower().startswith('for the'): s = s[0].upper() + s[1:]
        if len(t) > 220: t = t[:217].rsplit(' ', 1)[0] + '…'
        clues.append([t, s])
    pretty = e['name'] + ('' if re.search(r'\d{4}', e['name']) else ' (%d)' % e['y'])
    events.append({'id': norm(e['page']), 'n': pretty, 's': series, 'a': sorted(alts), 'y': e['y'], 'c': clues})

json.dump(events, open('ppv.json', 'w'), ensure_ascii=False, separators=(',', ':'))
from collections import Counter
print('events', len(events), 'of', len(E))
print(Counter(e['y'] // 10 * 10 for e in events))
