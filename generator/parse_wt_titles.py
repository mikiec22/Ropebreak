import re
from parse_wt import links, strip_refs
def sortname_to_link(t):
    def f(m):
        raw=[p.strip() for p in m.group(1).split('|')]
        dab=next((p.split('=',1)[1].strip() for p in raw if p.startswith('dab')),None)
        ps=[p for p in raw if '=' not in p]
        first=ps[0] if ps else ''; last=ps[1] if len(ps)>1 else ''
        disp=(first+' '+last).strip()
        tgt=ps[2] if len(ps)>2 and ps[2] else (disp+' (%s)'%dab if dab else disp)
        return '[[%s|%s]]'%(tgt,disp)
    return re.sub(r'\{\{\s*sortname\s*\|([^{}]*)\}\}',f,t,flags=re.I)
def reigns_wt(wt):
    wt=sortname_to_link(strip_refs(wt)); out=[]
    for chunk in re.split(r'\{\{\s*PWtitlereign',wt)[1:]:
        m=re.search(r'\|\s*champion\s*=(.*?)(?=\n\s*\||\n\s*\}\})',chunk,flags=re.S)
        if not m: continue
        ch=sortname_to_link(m.group(1))
        ppl=links(ch,drop_with=True)
        d=re.search(r'\|\s*date\s*=\s*[^\n]*?((?:19|20)\d\d)',chunk)
        if ppl: out.append({'p':ppl,'y':int(d.group(1)) if d else None})
    return out
if __name__=='__main__':
    import sys
    r=reigns_wt(open(sys.argv[1]).read()); print(len(r),r[:3],r[-2:])
