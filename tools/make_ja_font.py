"""Cut Noto Sans JP down to the Japanese the Japanese page shows: fonts/NotoSansJP-ja.woff2.

js/i18n.js lays it under Space Grotesk and JetBrains Mono for the kana and kanji (a
unicode-range face), and only the Japanese page asks for it. Run it again whenever
Japanese text is added or changed, then set the ?v= of the font in js/i18n.js to the
hash it prints.

    pip install fonttools brotli
    python tools/make_ja_font.py [path/to/NotoSansJP-VariableFont_wght.ttf]

The source is Google Fonts' variable Noto Sans JP (SIL OFL); the weights the page uses,
300 to 700, stay variable.
"""
import hashlib
import re
import sys
from pathlib import Path

from fontTools import subset
from fontTools.ttLib import TTFont
from fontTools.varLib import instancer

ROOT = Path(__file__).resolve().parent.parent
SRC = Path(sys.argv[1] if len(sys.argv) > 1 else Path.home() / 'Library/Fonts/NotoSansJP-VariableFont_wght.ttf')
OUT = ROOT / 'fonts/NotoSansJP-ja.woff2'
# the ranges js/i18n.js gives the face
WIDE = re.compile('[　-〿぀-ヿ㐀-䶿一-鿿＀-￯]')
SOURCES = ['index.html', 'js/*.js', 'concept/*.js', 'concept/*/*.js', 'intro/*.js']

chars = set()
for pattern in SOURCES:
    for path in ROOT.glob(pattern):
        if 'vendor' in path.parts:
            continue
        chars.update(WIDE.findall(path.read_text(encoding='utf-8')))

font = TTFont(SRC, lazy=False)
options = subset.Options()
options.flavor = 'woff2'
options.layout_features = ['*']
options.name_IDs = ['*']
options.notdef_outline = True
sub = subset.Subsetter(options)
sub.populate(text=''.join(sorted(chars)))
sub.subset(font)
font = instancer.instantiateVariableFont(font, {'wght': (300, 700)})
font.flavor = 'woff2'
font.save(OUT)

data = OUT.read_bytes()
print(f'{len(chars)} characters, {len(data) / 1024:.0f} KB -> {OUT.relative_to(ROOT)}')
print('?v=' + hashlib.sha256(data).hexdigest()[:10])
