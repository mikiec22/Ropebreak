"""Render the X header banner (1500x500). Usage: python3 banner.py OUT.png"""
import sys, os, asyncio, random
from playwright.async_api import async_playwright
sys.argv_save=sys.argv; sys.argv=[sys.argv[0]]
from render import P, B, HERE
random.seed(7)
cols=['#e03131','#ffd43b','#4dabf7','#f8f9fa','#51cf66','#cc5de8','#ff922b']
dots=''.join(f'<i style="left:{random.randint(0,1500)}px;top:{random.randint(14,150)}px;background:{random.choice(cols)};opacity:{random.uniform(.25,.7):.2f}"></i>' for _ in range(900))
HTML=f'''<!DOCTYPE html><html><head><meta charset="utf-8"><style>
@font-face{{font-family:PS;src:url({P}/press-start-2p-latin-400-normal.woff2)}}
@font-face{{font-family:Barlow;font-weight:600;src:url({B}/barlow-latin-600-normal.woff2)}}
@font-face{{font-family:Barlow;font-weight:800;src:url({B}/barlow-latin-800-normal.woff2)}}
*{{margin:0;box-sizing:border-box}}
body{{width:1500px;height:500px;background:linear-gradient(#0a1420 0,#0d1b2a 40%,#0d1b2a);overflow:hidden;position:relative;font-family:Barlow;color:#fff}}
.crowd i{{position:absolute;width:6px;height:6px}}
.crowd{{position:absolute;inset:0;-webkit-mask:linear-gradient(#000 10%,transparent 34%)}}
.band{{position:absolute;left:0;right:0;top:0;height:14px;background:repeating-linear-gradient(90deg,#e03131 0 50px,#f8f9fa 50px 100px,#1c7ed6 100px 150px)}}
.ropes{{position:absolute;left:0;right:0;bottom:46px}}
.ropes div{{height:7px;margin-top:16px;border-radius:4px}}
.apron{{position:absolute;left:0;right:0;bottom:0;height:30px;background:#000;border-top:4px solid #ffd43b}}
.main{{position:absolute;left:400px;top:120px;width:680px}}
.logo{{font:400 58px PS;color:#ffd43b;text-shadow:6px 6px 0 #a61e1e;letter-spacing:-2px;white-space:nowrap}}
.logo span{{font-size:34px;color:#fff;text-shadow:4px 4px 0 #1c7ed6}}
.tag{{font:800 30px Barlow;margin-top:22px}}
.chips{{display:flex;gap:12px;margin-top:20px}}
.chip{{font:400 14px PS;padding:11px 12px;border-radius:6px;border-bottom:5px solid rgba(0,0,0,.35)}}
.dy{{background:#ffd43b;color:#1a1300}}.sm{{background:#e03131}}.pv{{background:#4dabf7;color:#04121f}}
.sub{{font:600 20px Barlow;color:#9fb3c8;margin-top:16px}}
.ring{{position:absolute;right:56px;top:96px;width:350px;border:6px solid #000;outline:4px solid #2c4a68;border-radius:8px;overflow:hidden;box-shadow:0 0 40px rgba(77,171,247,.25)}}
.ring img{{width:100%;display:block;image-rendering:pixelated}}
</style></head><body>
<div class="crowd">{dots}</div><div class="band"></div>
<div class="ropes"><div style="background:#e03131"></div><div style="background:#f8f9fa"></div><div style="background:#1c7ed6"></div></div>
<div class="apron"></div>
<div class="main"><div class="logo">ROPEBREAK<span>.io</span></div>
<div class="tag">Take a break. Get between the ropes.</div>
<div class="chips"><span class="chip dy">DAILY</span><span class="chip sm">SMARK</span><span class="chip pv">NAME THAT PPV</span></div>
<div class="sub">Free daily wrestling trivia · New card every night</div></div>
<div class="ring"><img src="{os.path.join(HERE,'ring.png')}"></div>
</body></html>'''
async def main(out):
    open('/tmp/rb_banner.html','w').write(HTML)
    async with async_playwright() as p:
        b=await p.chromium.launch(); pg=await b.new_page(viewport={'width':1500,'height':500})
        await pg.goto('file:///tmp/rb_banner.html'); await pg.wait_for_timeout(500)
        await pg.screenshot(path=out); await b.close()
asyncio.run(main(sys.argv_save[1]))
