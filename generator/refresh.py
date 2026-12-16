"""Weekly Ropebreak refresh. Run from the generator folder:  python3 refresh.py
Rebuilds Daily/SMARK questions and Name that PPV events from Wikipedia + Wikidata, writes them into ../index.html.
Exits with an error (and changes nothing) if the new data looks broken.
"""
import os, sys, json, time, tarfile, subprocess, hashlib, urllib.request, urllib.parse, datetime
os.chdir(os.path.dirname(os.path.abspath(__file__)))
UA = "RopebreakTriviaBuilder/0.1 (trivia question generator)"
T0 = time.time()
os.environ['RB_OFFLINE'] = '1'   # parsers use the saved pages; fetching happens in the steps below
def log(*a): print('[%4ds]' % (time.time() - T0), *a, flush=True)
def run(script):
    log('run', script)
    r = subprocess.run([sys.executable, script], timeout=1800)
    if r.returncode: sys.exit('FAILED: %s' % script)

# 0) restore the cache of downloaded pages
if not os.path.isdir('raw') and os.path.exists('cache.tgz'):
    with tarfile.open('cache.tgz') as t: t.extractall('.')
    log('cache restored')
old_q = len(json.load(open('genq.json'))['q']) if os.path.exists('genq.json') else 0
old_p = len(json.load(open('ppv.json'))) if os.path.exists('ppv.json') else 0

# 1) title histories: refresh cached pages (Wikipedia's page API is rate limited, so keep the old copy on failure)
from titles_cfg import TITLES
budget = time.time() + 6 * 60
ok = 0
for _, _, pg, _ in TITLES:
    if time.time() > budget: break
    f = os.path.join('raw/pages', hashlib.md5(pg.encode()).hexdigest() + '.html')
    try:
        b = urllib.request.urlopen(urllib.request.Request('https://en.wikipedia.org/api/rest_v1/page/html/' + urllib.parse.quote(pg.replace(' ', '_'), safe=''), headers={'User-Agent': UA}), timeout=60).read()
        os.makedirs('raw/pages', exist_ok=True); open(f, 'wb').write(b); ok += 1
    except Exception as e:
        log('kept cached copy of', pg, '(%s)' % e)
    time.sleep(4)
log('title pages refreshed', ok, 'of', len(TITLES))

# 2) event pages (this year and last year, plus anything missing), Hall of Fame and the PPV master list, via Special:Export
from export import export, cache_raw
from events_cfg import EVENTS
yr = datetime.date.today().year
want = ['WWE Hall of Fame', 'List of WWE pay-per-view and livestreaming supercards'] + [t[2] for t in TITLES]
for e in EVENTS:
    if str(yr) in e[2] or str(yr - 1) in e[2] or e[0].startswith('wm') or not os.path.exists(cache_raw(e[2])):
        want.append(e[2])
for i in range(0, len(want), 40):
    log('export', export(want[i:i + 40])); time.sleep(5)

# 3) PPV list -> fetch any new event pages
run('ppv_list.py')
red = json.load(open('raw/redirects.json'))
E = json.load(open('raw/ppv_list.json'))
newp = [e['page'] for e in E if e['y'] >= yr - 1 or not os.path.exists(cache_raw(red.get(e['page'], e['page'])))]
for i in range(0, len(newp), 40):
    log('export ppv', export(newp[i:i + 40])); time.sleep(5)
import re, glob
for f in glob.glob('raw/wt/*.txt'):
    m = re.match(r'\s*#redirect\s*\[\[([^\]#]+)', open(f, encoding='utf-8').read(300), flags=re.I)
    if m: red[os.path.basename(f)[:-4]] = m.group(1).strip()
need = [v for v in set(red.values()) if not os.path.exists(cache_raw(v))]
for i in range(0, len(need), 40): export(need[i:i + 40])
json.dump(red, open('raw/redirects.json', 'w'))

# 4) parse + resolve names + build
run('wd.py')
run('collect.py')
run('resolve2.py')
run('resolve3.py')
run('hof_fix.py')
run('gen.py'); run('birth.py'); run('gen.py')
run('ppv_build.py')

# 5) sanity checks before touching the site
new_q = len(json.load(open('genq.json'))['q']); new_p = len(json.load(open('ppv.json')))
log('questions', old_q, '->', new_q, '| PPV events', old_p, '->', new_p)
if new_q < 0.9 * old_q or new_p < 0.9 * old_p:
    sys.exit('ABORT: new data is much smaller than before, not updating the site')

run('inject.py')
with tarfile.open('cache.tgz', 'w:gz') as t: t.add('raw')
log('done')
