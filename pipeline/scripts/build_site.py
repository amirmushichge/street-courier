"""Build the public site folder (site/) from game/: only the files the game loads, plus page extras.
Run: python -I scripts/build_site.py   Then deploy site/ (Vercel, static). Never copies backups or old prototypes."""
import json, re, shutil, sys
from pathlib import Path
sys.stdout.reconfigure(encoding='utf-8')
G, S = Path('game'), Path('site')
if S.exists(): shutil.rmtree(S)
S.mkdir()
files = {'street_sim.js', 'life.js', 'snd.js', 'favicon.png', 'og.jpg'}
files |= {l.strip() for l in open('scripts/site_files.txt', encoding='utf-8') if l.strip() and not l.startswith('#')}
snd = open(G / 'snd.js', encoding='utf-8').read()                       # every sound the mixer can ask for
files |= {f'assets/snd/{n}' for n in ['amb.wav', 'town.wav', 'music.wav']}
use = re.search(r'const USE = \{(.*?)\};', snd, re.S).group(1)
files |= {f'assets/snd/{n}.wav' for n in re.findall(r"'([a-z]+_\d+)'", use)}
files |= {f'assets/title/{p.name}' for p in (G / 'assets/title').glob('*.png')} | {'assets/title/title.json'}
for f in sorted(files):
    src = G / f
    if not src.exists(): print('MISSING', f); continue
    (S / f).parent.mkdir(parents=True, exist_ok=True); shutil.copy2(src, S / f)
shutil.copy2(G / 'street.html', S / 'index.html')
for n in ['robots.txt', 'sitemap.xml', 'llms.txt', 'vercel.json']:
    if (Path('site_extra') / n).exists(): shutil.copy2(Path('site_extra') / n, S / n)
# PNG -> WebP: colour at quality 92, alpha kept lossless (sprite edges stay clean); code paths rewritten to match
from PIL import Image
for png in list(S.glob('assets/**/*.png')):
    Image.open(png).save(png.with_suffix('.webp'), 'WEBP', quality=92, alpha_quality=100, method=6); png.unlink()
for f in [S / 'index.html', S / 'life.js']:
    t = f.read_text(encoding='utf-8'); f.write_text(t.replace('.png`', '.webp`').replace(".png'", ".webp'").replace('href="favicon.webp"', 'href="favicon.png"'), encoding='utf-8')
size = sum(p.stat().st_size for p in S.rglob('*') if p.is_file())
print(len(list(S.rglob('*.*'))), 'files,', round(size / 1e6, 1), 'MB')
