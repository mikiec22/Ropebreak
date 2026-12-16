import json, re, sys
from bs4 import BeautifulSoup
from wp import page
W=json.load(open('raw/wrestlers.json'))
ALLLINKS=True
YR=re.compile(r'\b(19[0-9]{2}|20[0-4][0-9])\b')
def norm_title(href):
    t=href.split('#')[0].lstrip('./').replace('_',' ')
    from urllib.parse import unquote; return unquote(t)
def expand(table):
    """header-aware grid with rowspan/colspan"""
    rows=table.find_all('tr'); grid=[]; spans={}
    for tr in rows:
        cells=tr.find_all(['td','th'],recursive=False); row=[]; ci=0; it=iter(cells)
        while True:
            if ci in spans and spans[ci][0]>0:
                row.append(spans[ci][1]); spans[ci][0]-=1; ci+=1; continue
            c=next(it,None)
            if c is None: break
            cs=int(re.sub(r'\D','',c.get('colspan','1')) or 1); rs=int(re.sub(r'\D','',c.get('rowspan','1')) or 1)
            for k in range(cs):
                row.append(c)
                if rs>1: spans[ci]=[rs-1,c]
                ci+=1
        grid.append(row)
    return grid
def reigns(title):
    h=page(title); 
    if not h: return None
    s=BeautifulSoup(h,'lxml'); out=[]
    for tb in s.select('table.wikitable'):
        g=expand(tb)
        if not g: continue
        # find header row with Champion
        hi=None
        for i,r in enumerate(g[:3]):
            txt=[c.get_text(' ',strip=True).lower() for c in r]
            for j,t in enumerate(txt):
                if re.match(r'^(champion|champions|wrestler|team|name|holder)s?\b',t): hi=(i,j);break
            if hi:break
        if not hi: continue
        i0,cj=hi; last=i0
        while last+1<len(g) and g[last+1] and all(c.name=='th' for c in g[last+1]): last+=1
        dj=None
        for hr in g[i0:last+1]:
            for j,c in enumerate(hr):
                if dj is None and re.match(r'^date',c.get_text(' ',strip=True).lower()): dj=j
        for r in g[last+1:]:
            if len(r)<=cj or r[cj].name=='th': continue
            c=r[cj]; ppl=[]
            for a in c.find_all('a',href=True):
                t=norm_title(a['href'])
                if (t in W or ALLLINKS) and t not in [x[0] for x in ppl] and not t.startswith(('File:','Help:','Category:','Template:')) and 'cite_note' not in a['href']: ppl.append((t,a.get_text(strip=True)))
            if not ppl: continue
            yr=None
            if dj is not None and len(r)>dj:
                m=YR.search(r[dj].get_text(' ',strip=True)); yr=int(m.group(1)) if m else None
            out.append({'p':ppl,'y':yr})
    return out
if __name__=='__main__':
    r=reigns(sys.argv[1]); print(len(r)); 
    for x in r[:5]+r[-5:]: print(x)
