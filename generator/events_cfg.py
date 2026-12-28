import datetime
Y=datetime.date.today().year+1   # include this year's events
WM=['I','2','III','IV','V','VI','VII','VIII','IX','X','XI','XII','13','XIV','XV','2000','X-Seven','X8','XIX','XX','21','22','23','XXIV','25','XXVI','XXVII','XXVIII','29','XXX','31','32','33','34','35','36','37','38','39','XL','41','42']
EVENTS=[]
WM+= [str(n) for n in range(len(WM)+1, Y-1984)]   # WrestleMania 43, 44... added automatically
for n,s in enumerate(WM,1): EVENTS.append(('wm%d'%n,'WrestleMania %d'%n,'WrestleMania '+s,'results',1))
for y in range(1988,Y): EVENTS.append(('rr%d'%y,'the %d Royal Rumble'%y,'Royal Rumble (%d)'%y,'rumble',1))
for y in range(1988,Y): EVENTS.append(('ss%d'%y,'SummerSlam %d'%y,'SummerSlam (%d)'%y,'results',2))
for y in range(1987,Y): EVENTS.append(('sv%d'%y,'Survivor Series %d'%y,'Survivor Series (%d)'%y,'results',2))
for y in range(1983,2001): EVENTS.append(('sc%d'%y,'Starrcade %d'%y,'Starrcade (%d)'%y,'results',3))
for y in [2018]+list(range(2023,Y)): EVENTS.append(('ai%d'%y,'All In %d'%y,'All In (%d)'%y,'results',3))
for y in range(2019,Y): EVENTS.append(('don%d'%y,'Double or Nothing %d'%y,'Double or Nothing (%d)'%y,'results',3))
# More shows (Dec 2026): every WWE main-roster PPV from the Name That PPV list, plus WCW, ECW, TNA and AEW PPVs.
# events_extra.json = [promotion, Wikipedia page] rows, built from each promotion's "List of ... pay-per-view events" page.
import json as _json, os as _os, re as _re
_have = {e[2] for e in EVENTS}
_PFX = {'WWE': '', 'WCW': 'WCW ', 'ECW': 'ECW ', 'TNA': 'TNA ', 'AEW': 'AEW '}
def _nm(org, pg):
    n = _re.sub(r'\s*\((\d{4})\)$', r' \1', pg).replace('The Great American Bash', 'Great American Bash')
    n = _re.sub(r'^(Impact Wrestling|Impact|WWF|WWE|WCW|ECW|TNA|AEW|AEWxNJPW:?)\s+', '', n) if org != 'WWE' else n
    if org == 'WWE' and not _re.search(r'\d{4}$', n) and pg in _YR: n += ' (%d)' % _YR[pg]
    p = _PFX[org]
    if org == 'AEW' and n.startswith(('All In', 'Double or Nothing')): p = 'AEW '
    return p + n
_pl = _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), 'raw', 'ppv_list.json')
_YR = {e['page']: e['y'] for e in _json.load(open(_pl))} if _os.path.exists(_pl) else {}
_f = _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), 'events_extra.json')
if _os.path.exists(_f):
    for _org, _pg in _json.load(open(_f)):
        if _pg in _have: continue
        _have.add(_pg)
        _id = 'x' + _re.sub(r'\W+', '', _pg.lower())
        EVENTS.append((_id, _nm(_org, _pg), _pg, 'results', 2 if _org == 'WWE' else 3))
