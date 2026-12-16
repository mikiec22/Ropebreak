import re
LINK=re.compile(r'\[\[([^\[\]|#]+)(?:#[^\[\]|]*)?(?:\|([^\[\]]*))?\]\]')
BAD=('File:','Image:','Category:','Wikipedia:','Template:','Help:',':')
def strip_refs(t):
    for _ in range(3): t=re.sub(r'\{\{\s*(?:efn|refn|NoteTag|Efn)[^{}]*(?:\{\{[^{}]*\}\}[^{}]*)*\}\}','',t)
    t=re.sub(r'<ref[^>/]*/>','',t); t=re.sub(r'<ref[^>]*>.*?</ref>','',t,flags=re.S); t=re.sub(r'<!--.*?-->','',t,flags=re.S); return t
def links(text, drop_with=True):
    from parse_wt_titles import sortname_to_link
    text=sortname_to_link(text)
    toks=[]
    def sub(m):
        toks.append((m.group(1).strip(),(m.group(2) or m.group(1)).strip())); return '\x00%d\x01'%(len(toks)-1)
    t=LINK.sub(sub,text)
    if drop_with: t=re.sub(r'\((?:with|accompanied by)[^()]*\)','',t,flags=re.I)
    out=[]
    for m in re.finditer(r'\x00(\d+)\x01',t):
        tgt,txt=toks[int(m.group(1))]
        if tgt.startswith(BAD) or not tgt: continue
        tgt=tgt[0].upper()+tgt[1:]
        out.append((tgt.replace('_',' '),re.sub(r"'''?",'',txt)))
    return out
def results(wt):
    wt=strip_refs(wt); out=[]
    for m in re.finditer(r'\|\s*match\d+\s*=(.*?)(?=\n\s*\||\n\s*\}\})',wt,flags=re.S):
        out+=links(m.group(1))
    if not out:  # old-style wikitable "Results" sections: take lines in a table under a Results heading
        sec=re.search(r'==\s*Results\s*==(.*?)(\n==[^=]|\Z)',wt,flags=re.S)
        if sec:
            for line in sec.group(1).split('\n'):
                if line.startswith('|') and not line.startswith(('|-','|}')) and 'match' not in line.lower()[:12]:
                    out+=links(line)
    return out
def rumble(wt):
    from parse_wt_titles import sortname_to_link
    wt=sortname_to_link(strip_refs(wt)); out={}
    for m in re.finditer(r'\{\|[^\n]*\n(.*?)\n\|\}',wt,flags=re.S):
        body=m.group(1)
        if not re.search(r'!\s*Draw',body,flags=re.I): continue
        head=wt[:m.start()]; hs=re.findall(r'\n(={2,4})\s*([^=\n]+?)\s*\1',head); htxt=(hs[-1][1] if hs else '').lower()
        cap=re.search(r'\|\+([^\n]*)',body); htxt+=' '+(cap.group(1).lower() if cap else '')
        # header columns
        hdr=re.findall(r'^!\s*([^\n]*)',body,flags=re.M)
        cols=[]
        for h in hdr: cols+= [x.strip().lower() for x in h.split('!!')]
        ej=next((j for j,c in enumerate(cols) if re.match(r'(entrant|wrestler|superstar|participant)',re.sub(r'^.*\|','',c))),1)
        L=[]
        for row in re.split(r'\n\|-[^\n]*',body)[1:]:
            cells=[]
            for line in row.strip('\n').split('\n'):
                if line.startswith('!'): cells=None; break
                if line.startswith('|'): cells+= line[1:].split('||')
            if not cells or len(cells)<=ej: continue
            ls=links(cells[ej],drop_with=False)
            if ls: L.append(ls[0])
        key='women' if 'women' in htxt else 'men'
        if key in out and out[key]: key+='2'
        out[key]=L
    return out
if __name__=='__main__':
    t=open('raw/wt/Royal_Rumble_(2001).txt').read(); r=rumble(t); print({k:(len(v),v[:4]) for k,v in r.items()})
    t=open('raw/wt/WrestleMania_X-Seven.txt').read(); r=results(t); print(len(r), r[:12])
