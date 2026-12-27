"""Copy the Name That PPV events from index.html into battle.html (run after inject.py)."""
import re, pathlib
root = pathlib.Path(__file__).resolve().parent.parent
idx = (root / 'index.html').read_text()
m = re.search(r'const PPV=(\[.*?\]);\n', idx, re.S)
assert m, 'PPV data not found in index.html'
b = (root / 'battle.html').read_text()
b2 = re.sub(r'/\*PPV_START\*/.*?/\*PPV_END\*/', lambda _: '/*PPV_START*/const PPV=' + m.group(1) + ';/*PPV_END*/', b, flags=re.S)
(root / 'battle.html').write_text(b2)
print('battle.html: PPV events', m.group(1).count('],[\"') + 1 if False else 'updated')
