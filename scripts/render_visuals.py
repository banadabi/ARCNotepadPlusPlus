"""Original privacy-safe installation diagrams; requires Pillow and DejaVu fonts."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'docs/images'
OUT.mkdir(parents=True, exist_ok=True)
INK, GREEN, PALE, LINE = '#10251e', '#168447', '#f1f8f4', '#d3e4d9'


def font(size, bold=False, mono=False):
    name = 'DejaVuSansMono.ttf' if mono else ('DejaVuSans-Bold.ttf' if bold else 'DejaVuSans.ttf')
    for folder in ['/usr/share/fonts/TTF', '/usr/share/fonts/truetype/dejavu']:
        if (Path(folder) / name).exists():
            return ImageFont.truetype(str(Path(folder) / name), size)
    return ImageFont.truetype(name, size)


def text(d, xy, value, size=22, fill=INK, bold=False, mono=False):
    d.text(xy, value, font=font(size, bold, mono), fill=fill)


def card(d, bounds, fill='white', outline=LINE):
    d.rounded_rectangle(bounds, radius=20, fill=fill, outline=outline, width=2)


def banner():
    image = Image.new('RGB', (1500, 470), INK)
    d = ImageDraw.Draw(image)
    text(d, (66, 56), 'ARCNotepad++', 68, '#f1fff5', True)
    text(d, (70, 159), 'Your Linux files. Real Notepad++.', 31, '#91dfaa', True)
    text(d, (70, 225), 'Right-click • Multiple tabs • Save to the original file', 23, '#c5ddcf')
    card(d, (70, 319, 514, 380), GREEN, GREEN)
    text(d, (96, 335), 'Tested on CachyOS / Wayland', 23, 'white', True)
    card(d, (1014, 61, 1432, 400), '#183b2c', '#2b5740')
    text(d, (1044, 89), 'notes.txt   settings.json', 20, '#a3e7ba', mono=True)
    d.line((1044, 138, 1402, 138), fill='#37624a', width=2)
    for index, line in enumerate(['# Two files, one window', 'VALUE=456', 'Ctrl + S']):
        text(d, (1044, 174 + index * 62), line, 22, '#ecfff2', mono=True)
    image.save(OUT / 'banner.png', optimize=True)


def workflow(language):
    tr = language == 'tr'
    image = Image.new('RGB', (1440, 820), PALE)
    d = ImageDraw.Draw(image)
    d.rectangle((0, 0, 1440, 165), fill=INK)
    text(d, (48, 36), 'ARCNotepad++', 43, 'white', True)
    text(d, (48, 107), 'Sağ tıkla aç, düzenle ve aynı dosyaya kaydet.' if tr else
         'Right-click, edit and save back to the same file.', 25, '#a3e7ba')
    card(d, (48, 211, 646, 655))
    text(d, (76, 242), 'Belgeler' if tr else 'Documents', 27, bold=True)
    for index, name in enumerate(['notes.txt', 'settings.json']):
        card(d, (76, 304 + index * 63, 617, 359 + index * 63), '#e1f1e7')
        text(d, (96, 317 + index * 63), name, 23, GREEN, True)
    card(d, (126, 461, 685, 577))
    text(d, (148, 479), 'Birlikte Aç → ARCNotepad++' if tr else 'Open With → ARCNotepad++', 23)
    text(d, (148, 527), 'ARCNotepad++ ile aç' if tr else 'Open with ARCNotepad++', 24, GREEN, True)
    d.line((703, 468, 748, 468), fill=GREEN, width=6)
    d.polygon([(748, 468), (732, 455), (732, 481)], fill=GREEN)
    card(d, (770, 211, 1392, 655))
    text(d, (797, 243), 'Notepad++', 28, GREEN, True)
    card(d, (796, 305, 1025, 360), '#e1f1e7')
    text(d, (813, 319), 'notes.txt', 22, bold=True)
    text(d, (1055, 319), 'settings.json', 22)
    for index, line in enumerate(['1  ARCNotepad++', '2  VALUE=456', '3  ÇĞİÖŞÜ çğıöşü']):
        text(d, (797, 398 + index * 50), line, 24, mono=True)
    text(d, (797, 594), 'Ctrl + S', 25, GREEN, True)
    card(d, (48, 689, 1392, 756), '#e1f1e7')
    text(d, (77, 707), 'Kopya oluşturulmaz. Kaydet → özgün Linux dosyası.' if tr else
         'No working copy. Save → the original Linux file.', 25, GREEN, True)
    text(d, (48, 785), 'Temsili çizim • gerçek ekran görüntüsü değildir' if tr else
         'Original illustration • not a screenshot', 17, '#52715e')
    image.save(OUT / ('workflow-' + language + '.png'), optimize=True)


if __name__ == '__main__':
    banner()
    workflow('en')
    workflow('tr')
    print('Rendered 3 original ARCNotepad++ illustrations.')
