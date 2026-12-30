"""Lifts the energy pages out of the project's artifact.

Usage: python3 scripts/import_artifact.py FOLDER
FOLDER holds a copy of the artifact's files. The pages about aid, the UN and the EU are left out.
The result is content/pages.html, content/base.css and the files in site/.
"""
import json, pathlib, re, shutil, sys

src, root = pathlib.Path(sys.argv[1]), pathlib.Path(__file__).resolve().parent.parent
OUT = ('front', 'aid', 'un', 'eu')
html = (src / 'index.html').read_text()
body = html[html.index('<body>') + 6:html.rindex('</body>')]


def sub(pattern, new, text, **kw):
    text, n = re.subn(pattern, new, text, **kw)
    if not n:
        sys.exit(f'The artifact has changed, nothing matches: {pattern}')
    return text


for page in OUT:
    body = sub(rf'<main id="{page}".*?</main>\n?', '', body, flags=re.S)
body = sub(r'<nav class="tabs" data-group="money".*?</nav>\n?', '', body, flags=re.S)
body = sub(r'<a class="home" href="#front">.*?</a>', '', body)
code = re.findall(r'<script>(.*?)</script>', body, flags=re.S)
if len(code) != 1:
    sys.exit(f'Expected one inline script, found {len(code)}')
scripts = re.findall(r'<script src="([^"]+)"></script>', body)
body = re.sub(r'<script.*?</script>', '', body, flags=re.S)
body = sub(r'<main id="start" hidden>', '<main id="start">', body)

ids = set(re.findall(r'\bid="([^"]+)"', body))
lost = sorted(set(re.findall(r'href="#([^"]+)"', body)) - ids)
if lost:
    sys.exit(f'Links to pages that are not here: {lost}')
(root / 'content').mkdir(exist_ok=True)
(root / 'content/pages.html').write_text(re.sub(r'[ \t]+\n', '\n', body).strip() + '\n')
(root / 'content/base.css').write_text(re.search(r'<style>\n?(.*?)</style>', html, re.S)[1])

app = code[0].strip()
app = sub(r"const hot=window\.claude\?\.hot;.*?start\(hot\?\.data\);", 'start();', app)
site = root / 'site'
shutil.rmtree(site, ignore_errors=True)
site.mkdir()
(site / 'prices.js').write_text('// The Prices tab: hourly prices and energy sources, read from the se*.csv files.\n' + app + '\n')
for name in scripts:
    text = (src / name).read_text()
    if name == 'reports.js':
        text = sub(r"\$\('front'\)", "$('start')", text)
    (site / name).write_text(text)
(root / 'content/scripts.json').write_text(json.dumps(['prices.js', *scripts]) + '\n')
wanted = set(re.findall(r'src="([^"]+\.(?:svg|webp|png))"', body)) | {p.name for p in src.glob('se4-*.json')}
wanted |= {f'se{i}.csv' for i in range(1, 5)} | set(re.findall(r'<link rel="stylesheet" href="([^":]+\.css)"', html))
for name in sorted(wanted):
    shutil.copy(src / name, site / name)
print('Pages:', ' '.join(re.findall(r'<main id="([^"]+)"', body)))
print('Scripts:', ' '.join(['prices.js', *scripts]))
