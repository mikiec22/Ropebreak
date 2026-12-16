"""Write genq.json into ../index.html between 'const GENQ=' and '// ===== END GENQ'."""
import pathlib, re
root = pathlib.Path(__file__).resolve().parent
html = (root.parent / 'index.html').read_text(encoding='utf-8')
genq = (root / 'genq.json').read_text(encoding='utf-8')
i = html.index('const GENQ='); j = html.index('// ===== END GENQ', i)
html = html[:i] + 'const GENQ=' + genq + ';\n' + html[j:]
(root.parent / 'index.html').write_text(html, encoding='utf-8')
print('index.html updated')
