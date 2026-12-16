"""Render Ropebreak social images (1200x675) from a JSON spec.
Usage: python3 render.py specs.json OUTPUT_DIR
Spec types: ppv {clues:[[match,stip]x3]}, q {theme:dy|sm,title,chip,label,question,sub,pills}, daily {title,question,sub}
"""
import json, sys, asyncio, html
from playwright.async_api import async_playwright
import glob, os, subprocess
HERE=os.path.dirname(os.path.abspath(__file__))
def _font(pkg):
    d=glob.glob(f'/tmp/rbfonts/*{pkg}*/files')
    if not d:
        os.makedirs('/tmp/rbfonts',exist_ok=True)
        subprocess.run(['npm','pack','@fontsource/'+pkg],cwd='/tmp/rbfonts',check=True,capture_output=True)
        for t in glob.glob(f'/tmp/rbfonts/*{pkg}*.tgz'):
            n=t[:-4]; os.makedirs(n,exist_ok=True); subprocess.run(['tar','xzf',t,'-C',n,'--strip-components=1'],check=True)
        d=glob.glob(f'/tmp/rbfonts/*{pkg}*/files')
    return d[0]
P=_font('press-start-2p'); B=_font('barlow')
CSS=f'''
@font-face{{font-family:PS;src:url({P}/press-start-2p-latin-400-normal.woff2)}}
@font-face{{font-family:Barlow;font-weight:600;src:url({B}/barlow-latin-600-normal.woff2)}}
@font-face{{font-family:Barlow;font-weight:800;src:url({B}/barlow-latin-800-normal.woff2)}}
*{{box-sizing:border-box;margin:0}}
body{{width:1200px;height:675px;background:#0d1b2a;color:#fff;font-family:Barlow;position:relative;overflow:hidden}}
.band{{position:absolute;inset:0 0 auto 0;height:12px;background:repeating-linear-gradient(90deg,#e03131 0 40px,#f8f9fa 40px 80px,#1c7ed6 80px 120px)}}
.frame{{position:absolute;inset:40px 44px 74px 44px;border:6px solid #000;outline:4px solid #2c4a68;border-radius:10px;background:#0a1420;padding:26px 30px}}
.head{{display:flex;justify-content:space-between;align-items:center}}
.title{{font:400 34px PS;color:#ffd43b;text-shadow:4px 4px 0 #a61e1e}}
.chip{{font:400 16px PS;padding:12px 14px;border-radius:6px;border-bottom:5px solid rgba(0,0,0,.35)}}
.pv{{background:#4dabf7;color:#04121f}}.sm{{background:#e03131;color:#fff}}.dy{{background:#ffd43b;color:#1a1300}}
.clues{{display:grid;gap:14px;margin-top:24px}}
.clue{{background:#f1f3f5;color:#14181f;border-left:12px solid #e03131;border-radius:6px;padding:16px 20px}}
.clue.main{{border-left-color:#ffd43b;background:#fff9db}}
.clue small{{display:block;font:400 12px PS;color:#6b7785;margin-bottom:6px}}
.clue b{{font:800 36px/1.15 Barlow}}
.clue i{{display:block;font-style:normal;color:#5c6670;font:600 21px Barlow;margin-top:2px}}
.foot{{position:absolute;left:44px;right:44px;bottom:22px;display:flex;justify-content:space-between;align-items:center}}
.url{{font:400 22px PS;color:#ffd43b}}
.tagl{{font:600 20px Barlow;color:#9fb3c8}}
.q{{display:grid;grid-template-columns:1fr 470px;gap:30px;margin-top:22px;align-items:center}}
.qbox{{background:#f1f3f5;color:#14181f;border-radius:8px;padding:22px 24px;border-bottom:6px solid #ced4da}}
.qbox small{{display:block;font:400 13px PS;color:#6b7785;margin-bottom:12px}}
.qbox b{{display:block;font:800 40px/1.1 Barlow}}
.qbox p{{margin-top:14px;font:600 21px Barlow;color:#495057}}
.ring{{border:6px solid #000;outline:3px solid #2c4a68;border-radius:8px;overflow:hidden}}
.ring img{{width:100%;display:block;image-rendering:pixelated}}
.row{{display:flex;gap:10px;margin-top:16px}}
.pill{{font:400 12px PS;padding:9px 10px;border-radius:4px;background:#000;border:2px solid #2c4a68;color:#ffd43b}}
.grid{{font-size:46px;letter-spacing:6px;margin-top:10px}}
'''
def page(spec):
    t=spec['type']; e=lambda s: html.escape(s)
    if t=='ppv':
        labels=['MATCH 1','MATCH 2','MAIN EVENT']
        clues=''.join(f'<div class="clue {"main" if i==2 else ""}"><small>{labels[i]}</small><b>{e(c[0])}</b>{"<i>"+e(c[1])+"</i>" if c[1] else ""}</div>' for i,c in enumerate(spec['clues']))
        body=f'<div class="head"><div class="title">NAME THAT PPV</div><span class="chip pv">EVENT + YEAR?</span></div><div class="clues">{clues}</div>'
    elif t=='q':
        cls={'sm':'sm','dy':'dy'}[spec['theme']]
        pills=''.join(f'<span class="pill">{e(p)}</span>' for p in spec.get('pills',[]))
        body=f'<div class="head"><div class="title">{e(spec["title"])}</div><span class="chip {cls}">{e(spec["chip"])}</span></div><div class="q"><div><div class="qbox"><small>{e(spec["label"])}</small><b>{e(spec["question"])}</b><p>{e(spec["sub"])}</p></div><div class="row">{pills}</div></div><div class="ring"><img src="'+os.path.join(HERE,'ring.png')+'"></div></div>'
    else:
        body=f'<div class="head"><div class="title">{e(spec["title"])}</div><span class="chip dy">DAILY</span></div><div class="q"><div><div class="qbox"><small>TONIGHT\'S CARD</small><b>{e(spec["question"])}</b><p>{e(spec["sub"])}</p><div class="grid">🟩🟩🟨🟦🟩🟪🟥</div></div></div><div class="ring"><img src="'+os.path.join(HERE,'ring.png')+'"></div></div>'
    return f'<!DOCTYPE html><html><head><meta charset="utf-8"><style>{CSS}</style></head><body><div class="band"></div><div class="frame">{body}</div><div class="foot"><span class="url">ropebreak.io</span><span class="tagl">Take a break. Get between the ropes.</span></div></body></html>'
async def main():
    specs=json.load(open(sys.argv[1])); OUT=sys.argv[2] if len(sys.argv)>2 else '.'; os.makedirs(OUT,exist_ok=True)
    async with async_playwright() as p:
        b=await p.chromium.launch(args=['--no-sandbox','--allow-file-access-from-files'])
        pg=await b.new_page(viewport={'width':1200,'height':675})
        for name,spec in specs.items():
            open('/tmp/rb_card.html','w').write(page(spec))
            await pg.goto('file:///tmp/rb_card.html'); await pg.wait_for_timeout(400)
            await pg.screenshot(path=os.path.join(OUT,name+'.png'))
        await b.close()
if __name__=="__main__": asyncio.run(main())
