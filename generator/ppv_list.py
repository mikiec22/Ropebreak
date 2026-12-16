import re, json
from parse_wt import strip_refs, LINK
wt=strip_refs(open('raw/wt/List of WWE pay-per-view and livestreaming supercards.txt',encoding='utf-8').read())
past=wt[:wt.index('==Upcoming event schedule==')]
ev=[]
for m in re.finditer(r'\n====\s*((?:19|20)\d\d)\s*====(.*?)(?=\n====|\n===[^=]|\Z)',past,flags=re.S):
    yr=int(m.group(1))
    if yr<1990: continue
    for tb in re.finditer(r'\{\|[^\n]*Past_events[^\n]*\n(.*?)\n\|\}',m.group(2),flags=re.S):
        for row in re.split(r'\n\|-',tb.group(1))[1:]:
            style=row.split('\n',1)[0]
            if re.search(r'FFFF80|EEE8AA',style,flags=re.I): continue   # NXT / NXT UK
            cells=[]
            for line in row.split('\n')[1:]:
                if line.startswith('|'): cells+=line[1:].split('||')
            if len(cells)<2: continue
            c=re.sub(r'^\s*(?:rowspan|colspan|style)[^|]*\|','',cells[1])
            l=LINK.search(c)
            if not l: continue
            tgt=l.group(1).strip(); disp=(l.group(2) or l.group(1)).strip()
            if re.match(r'\s*\d',c) : continue
            ev.append({'y':yr,'page':tgt,'name':re.sub(r'\s*\(\d{4}\)$','',disp)})
seen=set(); out=[]
for e in ev:
    if e['page'] in seen: continue
    seen.add(e['page']); out.append(e)
json.dump(out,open('raw/ppv_list.json','w'),indent=0)
print(len(out))
from collections import Counter
print(Counter(e['y'] for e in out))
print([e['name'] for e in out if e['y'] in (2011,2017,1996)])
