import os, re, subprocess, sys, json, time
import tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, '..', '..'))
SN = os.path.join(REPO, 'snippets')
ACME = os.environ.get('ACME', os.path.join(REPO, 'prebuilt', 'linux-x64', 'acme'))
OUT = os.environ.get('VT_OUT', os.path.join(tempfile.gettempdir(), 'c64ae_vice_tests'))
BUILD = os.path.join(OUT, 'build')
SHOTS = os.path.join(OUT, 'shots')
os.makedirs(BUILD, exist_ok=True)
os.makedirs(SHOTS, exist_ok=True)
sys.path.insert(0, HERE)
from vice import Vice  # noqa

RESULTS = []


def check(name, cond, detail=''):
    RESULTS.append((name, bool(cond), detail))
    print(('  ok   ' if cond else '  FAIL ') + name + ('' if cond else '   -> ' + str(detail)[:300]), flush=True)
    return cond


def asm(text, name):
    """assemble text (cwd = snippets folder, so data/... and !src work) -> prg, labels"""
    src = os.path.join(SN, f'_vt_{name}.asm')
    prg = os.path.join(BUILD, name + '.prg')
    sym = os.path.join(BUILD, name + '.sym')
    open(src, 'w').write(text)
    r = subprocess.run([ACME, '-f', 'cbm', '-o', prg, '-l', sym, os.path.basename(src)], cwd=SN, capture_output=True, text=True)
    os.remove(src)
    if r.returncode:
        raise RuntimeError(f'ACME {name}: {r.stdout}{r.stderr}')
    labels = {}
    for ln in open(sym):
        m = re.match(r'\s*([A-Za-z_]\w*)\s*=\s*\$([0-9a-f]+)', ln)
        if m:
            labels[m.group(1)] = int(m.group(2), 16)
    return prg, labels


def snippet(path):
    """build a program snippet as it is"""
    return asm(open(os.path.join(SN, path)).read(), os.path.basename(path)[:-4])


BASIC = """        * = $0801
        !word +, 10
        !byte $9e
        !text "2061"
        !byte 0
+       !word 0
        jmp test_main
"""


def wrap(name, body, srcs=(), data=''):
    """a test program: BASIC line, the snippet routines (inserted like the
    library does it), then the test code; ends in test_done (endless loop)"""
    text = BASIC
    for s in srcs:
        text += '\n' + open(os.path.join(SN, s)).read() + '\n'
    text += '\ntest_main\n' + body + '\ntest_done\n        jmp test_done\n' + data
    return asm(text, name)


def screen_text(v, row, n=40):
    raw = v.mem(0x0400 + row * 40, 0x0400 + row * 40 + n - 1)
    out = ''
    for c in raw:
        c &= 0x7f
        out += chr(c + 64) if 1 <= c <= 26 else (' ' if c == 32 else (chr(c) if 32 < c < 64 else '@' if c == 0 else '~'))
    return out


def report():
    bad = [r for r in RESULTS if not r[1]]
    print(f'\n{len(RESULTS) - len(bad)} ok, {len(bad)} failed')
    for b in bad:
        print('  FAIL', b[0], '->', b[2])


def shot_img(v, name):
    from PIL import Image
    p = os.path.join(SHOTS, name + '.png')
    v.shot(p)
    return Image.open(p).convert('RGB')


Y0 = 7          # screenshot row = raster line - Y0 (VICE "full" borders, PAL)
X0 = 0          # screenshot x of the left edge


def border_column(im, x=4):
    return [im.getpixel((x, y)) for y in range(im.size[1])]
