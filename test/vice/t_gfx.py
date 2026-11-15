from common import *
from PIL import Image
D = os.path.join(SN, 'data')


def expected(kind, bitmap, screen, color=None, bg=0):
    """320x200 colour index image of a C64 bitmap"""
    out = [[0] * 320 for _ in range(200)]
    for cell in range(1000):
        cx, cy = cell % 40, cell // 40
        for r in range(8):
            byte = bitmap[cell * 8 + r]
            for x in range(8):
                if kind == 'hires':
                    c = (screen[cell] >> 4) if byte & (0x80 >> x) else (screen[cell] & 15)
                else:
                    pair = (byte >> (6 - (x // 2) * 2)) & 3
                    c = [bg, screen[cell] >> 4, screen[cell] & 15, color[cell] & 15][pair]
                out[cy * 8 + r][cx * 8 + x] = c
    return out


def compare(im, exp):
    """find the picture in the screenshot; every colour index must map to
    exactly one RGB value and the other way round"""
    best = None
    for oy in range(40, 50):
        for ox in range(30, 60):
            m, rev, bad = {}, {}, 0
            for y in range(0, 200, 3):
                for x in range(0, 320, 3):
                    p = im.getpixel((ox + x, oy + y)); c = exp[y][x]
                    if m.setdefault(c, p) != p or rev.setdefault(p, c) != c:
                        bad += 1
            if best is None or bad < best[0]:
                best = (bad, ox, oy)
    return best


def exit_ok(v):
    return (v.mem(0xd011, 0xd011)[0] & 0x7f) == 0x1b and v.mem(0xd018, 0xd018)[0] & 0xfe == 0x14 and v.mem(0xdd00, 0xdd00)[0] & 3 == 3 and any('READY.' in screen_text(v, r) for r in range(3))


def run_pic(name, kind, bitmap, screen, color=None, bg=0):
    print('# graphics/' + name)
    prg, L = snippet('graphics/' + name + '.asm')
    v = Vice(prg); v.run_for(1.5)
    im = shot_img(v, name)
    bad, ox, oy = compare(im, expected(kind, bitmap, screen, color, bg))
    check(f'{name}: the picture is shown correctly', bad == 0, f'{bad} wrong pixels at best offset {ox},{oy}')
    v.keybuf(' '); v.run_for(1)
    check(f'{name}: SPACE returns to the text screen', exit_ok(v), [hex(x) for x in (v.mem(0xd011, 0xd011)[0], v.mem(0xd018, 0xd018)[0], v.mem(0xdd00, 0xdd00)[0])])
    v.quit()


k = open(D + '/picture.kla', 'rb').read()[2:]
run_pic('show_koala', 'mc', k[:8000], k[8000:9000], k[9000:10000], k[10000])
a = open(D + '/picture.art', 'rb').read()[2:]
run_pic('show_artstudio', 'hires', a[:8000], a[8000:9000])
d = open(D + '/picture.dd', 'rb').read()[2:]
run_pic('show_doodle', 'hires', d[0x400:0x400 + 8000], d[:1000])
bm = open(D + '/bitmap.bin', 'rb').read(); sc = open(D + '/screen.bin', 'rb').read(); co = open(D + '/colors.bin', 'rb').read()
run_pic('show_raw', 'mc', bm, sc, co[:1000], co[1000])

print('# graphics/bitmap_mode + plot')
prg, L = wrap('bitmap_plot', """
        jsr bitmap_clear
        jsr bitmap_on
        ldy #0                  ; diagonal from (0,0) to (199,199)
-       sty plot_x
        lda #0
        sta plot_x + 1
        sty .yy
        jsr plot
        ldy .yy
        iny
        cpy #200
        bne -
        lda #<319               ; right edge, every second line
        sta plot_x
        lda #>319
        sta plot_x + 1
        ldy #0
-       sty .yy
        jsr plot
        ldy .yy
        iny
        iny
        cpy #200
        bcc -
        lda #100                ; remove one pixel of the diagonal
        sta plot_x
        lda #0
        sta plot_x + 1
        ldy #100
        jsr unplot
-       jsr $ffe4
        cmp #' '
        bne -
        jsr bitmap_off
        rts
.yy     !byte 0
""", ['graphics/bitmap_mode.asm', 'graphics/plot.asm'])
v = Vice(prg); v.run_for(3)
im = shot_img(v, 'bitmap_plot')
exp = [[0] * 320 for _ in range(200)]
for i in range(200):
    if i != 100:
        exp[i][i] = 1
for y in range(0, 200, 2):
    exp[y][319] = 1
best = None
for oy in range(40, 50):
    for ox in range(30, 60):
        bad = sum(1 for y in range(200) for x in list(range(0, 320, 7)) + [y, 319, min(319, y + 1)]
                  if (im.getpixel((ox + x, oy + y)) != im.getpixel((ox + 5, oy + 0))) != bool(exp[y][x] == 1 and not (x == 5 and y == 0)))
        if best is None or bad < best[0]:
            best = (bad, ox, oy)
check('bitmap_mode + plot: bitmap cleared, pixels exactly where plotted, unplot works', best[0] == 0, best)
v.keybuf(' '); v.run_for(1)
check('bitmap_mode: bitmap_off returns to text', (v.mem(0xd011, 0xd011)[0] & 0x7f) == 0x1b and v.mem(0xd018, 0xd018)[0] & 0xfe == 0x14)
v.quit()

print('# graphics/vic_bank')
prg, L = wrap('vic_bank', """
        jsr vic_example
        lda $d018
        sta r1
        lda $dd00
        sta r2
        jsr vic_example_bitmap
        lda $d018
        sta r3
        lda $dd00
        sta r4
        +vic_setup $c400, $e000
        lda $d018
        sta r5
        lda $dd00
        sta r6
        +vic_setup $0400, $1000
        lda #$03
        ora $dd00
        sta $dd00
        lda #$15
        sta $d018
-       jmp -
r1 !byte 0
r2 !byte 0
r3 !byte 0
r4 !byte 0
r5 !byte 0
r6 !byte 0
""", ['graphics/vic_bank.asm'])
v = Vice(prg); v.run_for(1.5)
r = list(v.mem(L['r1'], L['r1'] + 5))
check('vic_bank: $d018/$dd00 values', (r[0] & 0xfe) == 0x1c and r[1] & 3 == 3 and (r[2] & 0xfe) == 0x18 and r[3] & 3 == 2 and (r[4] & 0xfe) == 0x18 and r[5] & 3 == 0, [hex(x) for x in r])
v.quit()
try:
    asm(BASIC + open(os.path.join(SN, 'graphics/vic_bank.asm')).read() + '\ntest_main\n        +vic_setup $0400, $6000\n', 'vic_bank_bad')
    check('vic_bank: wrong banks give an ACME error', False)
except RuntimeError as e:
    check('vic_bank: wrong banks give an ACME error', 'same 16 KB bank' in str(e), str(e)[:200])
report()
