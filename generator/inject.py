"""Write genq.json (Daily/SMARK questions) and ppv.json (Name that PPV) into ../index.html."""
import pathlib, json, re
root = pathlib.Path(__file__).resolve().parent
p = root.parent / 'index.html'
html = p.read_text(encoding='utf-8')
genq = (root / 'genq.json').read_text(encoding='utf-8')
i = html.index('const GENQ='); j = html.index('// ===== END GENQ', i)
html = html[:i] + 'const GENQ=' + genq + ';\n' + html[j:]
ev = json.load(open(root / 'ppv.json', encoding='utf-8'))
data = json.dumps([[e['id'], e['n'], e['s'], e['a'], e['y'], e['c']] for e in ev], ensure_ascii=False, separators=(',', ':'))
i = html.index('const PPV='); j = html.index('// ===== NAME THAT PPV', i)
html = html[:i] + 'const PPV=' + data + ';\n' + html[j:]
p.write_text(html, encoding='utf-8')
print('index.html updated')
