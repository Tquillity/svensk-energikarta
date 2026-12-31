"""Lifts the energy pages out of the project's artifact.

Usage: python3 scripts/import_artifact.py FOLDER
FOLDER holds a copy of the artifact's files. The pages about aid, the UN and the EU are left out.
The result is content/pages.html, content/base.css and the files in site/, except site/prices.js and site/prices.json.
Those are kept here: the artifact ships hourly price files, and this site only holds averages.
"""
import hashlib, json, pathlib, re, shutil, sys

src, root = pathlib.Path(sys.argv[1]), pathlib.Path(__file__).resolve().parent.parent
PRICES_SCRIPT = '0effb1d5552eb7fa3618c17f14273f076008bca5389ffb6a4af6b4f72a7d3582'
OUT = ('front', 'aid', 'un', 'eu')
html = (src / 'index.html').read_text()
body_m = re.search(r'<body\b[^>]*>(.*)</body>', html, flags=re.S)
if not body_m:
    sys.exit('Could not find <body>...</body> in artifact')
body = body_m.group(1)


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
scripts = re.findall(r'<script\b[^>]*\bsrc="([^"]+)"[^>]*></script>', body)
body = re.sub(r'<script\b.*?</script>', '', body, flags=re.S)
body = sub(r'<main id="start" hidden>', '<main id="start">', body)

# The Prices page: averages only, and the hours of one day on request.
body = sub('<summary>Every hour of that day, with energy sources</summary>', "<summary>That day's energy sources</summary>", body)
body = sub(r'(<li>Prices have been set every 15 minutes)', '<li>This site holds only averages. When you ask to see a day hour by hour, your browser fetches that day from elprisetjustnu.se.</li>\n\\1', body)

ids = set(re.findall(r'\bid="([^"]+)"', body))
lost = sorted(set(re.findall(r'href="#([^"]+)"', body)) - ids)
if lost:
    sys.exit(f'Links to pages that are not here: {lost}')
# Validate Prices script hash BEFORE writing any files so a mismatch never leaves a dirty repo.
if hashlib.sha256(code[0].strip().encode()).hexdigest() != PRICES_SCRIPT:
    sys.exit('The Prices script has changed in the artifact. Bring the change into site/prices.js by hand, then update PRICES_SCRIPT.')

style_m = re.search(r'<style\b[^>]*>\n?(.*?)</style>', html, re.S)
if not style_m:
    sys.exit('Could not find <style>...</style> in artifact')
(root / 'content').mkdir(exist_ok=True)
(root / 'content/pages.html').write_text(re.sub(r'[ \t]+\n', '\n', body).strip() + '\n')
(root / 'content/base.css').write_text(style_m.group(1))

site = root / 'site'
for old in site.iterdir():
    if old.is_file() and old.name not in ('prices.js', 'prices.json'):
        old.unlink()
for name in scripts:
    text = (src / name).read_text()
    if name == 'reports.js':
        text = sub(r"\$\('front'\)", "$('start')", text)
    (site / name).write_text(text)
(root / 'content/scripts.json').write_text(json.dumps(['prices.js', *scripts]) + '\n')
wanted = {n for n in re.findall(r'src="([^"]+\.(?:svg|webp|png))"', body) if not n.startswith(('http://', 'https://', '/'))}
wanted |= {p.name for p in src.glob('se4-*.json')}
css_files = re.findall(r'<link rel="stylesheet" href="([^":]+\.css)"', html)
wanted |= set(css_files)
for name in sorted(wanted):
    shutil.copy(src / name, site / name)
print('Pages:', ' '.join(re.findall(r'<main id="([^"]+)"', body)))
print('Scripts:', ' '.join(['prices.js', *scripts]))
print('Stylesheets (in artifact order):', ' '.join(css_files))
