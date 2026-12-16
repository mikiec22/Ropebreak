import re
from parse_wt import strip_refs, links
from parse_wt_titles import sortname_to_link
def hof(wt):
    wt=sortname_to_link(strip_refs(wt)); out=[]
    for sec in re.finditer(r'\n===\s*((?:19|20)\d\d)\s*===(.*?)(?=\n===?\s*[^=]|\Z)',wt,flags=re.S):
        yr=int(sec.group(1))
        for tb in re.finditer(r'\{\|[^\n]*\n(.*?)\n\|\}',sec.group(2),flags=re.S):
            body=tb.group(1)
            cols=[]
            for h in re.findall(r'^!\s*([^\n]*)',body,flags=re.M): cols+=[re.sub(r'^.*\|','',x).strip().lower() for x in h.split('!!')]
            if not any(c.startswith(('inductee','ring name','name')) for c in cols): continue
            ij=next(j for j,c in enumerate(cols) if c.startswith(('inductee','ring name','name')))
            cj=next((j for j,c in enumerate(cols) if c.startswith('category')),None)
            cat=''
            for row in re.split(r'\n\|-[^\n]*',body)[1:]:
                cells=[]
                for line in row.strip('\n').split('\n'):
                    if line.startswith('|'): cells+=line[1:].split('||')
                    elif cells and not line.startswith(('!','{')): cells[-1]+=' '+line
                if not cells: continue
                k=ij
                if cj is not None:
                    if len(cells)>=len(cols): cat=re.sub(r'^.*\|','',cells[cj]).strip()
                    else: k=ij-1 if ij>cj else ij
                if k>=len(cells): continue
                ls=links(cells[k],drop_with=True)
                if not ls:
                    txt=re.sub(r'\{\{.*?\}\}|<[^>]+>','',cells[k]); txt=re.sub(r'^[^|]*\|','',txt).strip()
                    if txt: ls=[(txt,txt)]
                out.append({'y':yr,'cat':cat or 'Individual','p':ls})
    return out
if __name__=='__main__':
    r=hof(open('raw/wt/WWE Hall of Fame.txt').read())
    from collections import Counter
    print(len(r), Counter(x['cat'] for x in r).most_common(8)); print(Counter(x['y'] for x in r))
    print([x for x in r if x['y']==2015])
