from common import *

print('# effects/raster_bar')
prg, L = snippet('effects/raster_bar.asm')
v = Vice(prg, warp=False); v.run_for(1)
tops = []
for k in range(3):
    im = shot_img(v, f'raster_bar_{k}')
    col = border_column(im)
    base = (0, 0, 0)
    ys = [y for y, c in enumerate(col) if c != base]
    tops.append((ys[0], ys[-1], len({col[y] for y in ys})) if ys else None)
    v.run_for(0.13)
check('raster_bar: a 16 line colour bar in border and background', all(t and 12 <= t[1] - t[0] + 1 <= 16 and t[2] >= 6 for t in tops), tops)
check('raster_bar: the bar moves', len({t[0] for t in tops if t}) >= 2, tops)
v.quit()

print('# effects/loading_stripes')
prg, L = wrap('loading_stripes', """
        jsr stripes_init
-       jsr stripes_frame
        jmp -
""", ['effects/loading_stripes.asm'])
v = Vice(prg, wav=BUILD + '/stripes.wav', warp=False); v.run_for(1.5)
im = shot_img(v, 'loading_stripes')
col = border_column(im)
changes = sum(1 for a, b in zip(col, col[1:]) if a != b)
check('loading_stripes: many colour stripes in the border', len(set(col)) >= 10 and changes > 40, (len(set(col)), changes))
v.quit()

print('# effects/fade')
prg, L = wrap('fade', """
        lda #1
        sta $d020
        lda #7
        sta $d021
        ldx #0
-       txa
        sta $0400,x
        sta $d800,x
        sta $0500,x
        sta $d900,x
        sta $0600,x
        sta $da00,x
        sta $06e8,x
        sta $dae8,x
        inx
        bne -
        lda #0
        sta steps
fl      ldy #8                  ; 8 frames per step
--      lda $d012
        cmp #$fb
        bne --
-       lda $d012
        cmp #$fb
        beq -
        dey
        bne --
        jsr fade_step
        inc steps
        lda steps
        cmp #8
        bne fl
-       jmp -
steps   !byte 0
""", ['effects/fade.asm'])
v = Vice(prg); v.run_for(3)
cr = {c & 15 for c in v.mem(0xd800, 0xdbe7)}
check('fade: after 8 steps everything is black', cr == {0} and v.mem(0xd020, 0xd020)[0] & 15 == 0 and v.mem(0xd021, 0xd021)[0] & 15 == 0, (cr, v.mem(0xd020, 0xd021).hex()))
v.quit()

print('# effects/open_border')
prg, L = snippet('effects/open_border.asm')
v = Vice(prg); v.run_for(1.5)
im = shot_img(v, 'open_border')
W, H = im.size
yel = None
cnt = {}
for y in range(256 - Y0, min(H, 277 - Y0)):
    for x in range(W):
        p = im.getpixel((x, y)); cnt[p] = cnt.get(p, 0) + 1
# the sprite is a 24x21 block: pixels of a colour that only appears there
blk = [p for p, n in cnt.items() if 300 <= n <= 504]
check('open_border: the sprite is visible in the lower border (lines 256-276)', bool(blk), sorted(cnt.items(), key=lambda kv: -kv[1])[:4])
v.keybuf(' '); v.run_for(1)
check('open_border: SPACE exits, 25 rows again', v.mem(0xd015, 0xd015)[0] == 0 and (v.mem(0xd011, 0xd011)[0] & 0x7f) == 0x1b and v.mem(0x314, 0x315) == bytes([0x31, 0xea]))
v.quit()

print('# effects/vertical_scroller')
prg, L = snippet('effects/vertical_scroller.asm')
v = Vice(prg, warp=False); v.run_for(3)
ys = []
for k in range(4):
    ys.append(v.mem(0xd011, 0xd011)[0] & 7); v.run_for(0.04)
rows = [screen_text(v, r) for r in range(25)]
check('vertical_scroller: $d011 fine scroll changes (24 rows)', len(set(ys)) >= 2 and v.mem(0xd011, 0xd011)[0] & 8 == 0, ys)
check('vertical_scroller: credits text on the screen', any('CREDITS' in r or 'CODE' in r or 'MUSIC' in r or 'MADE WITH' in r for r in rows), rows)
im1 = shot_img(v, 'vertical_scroller')
v.quit()
report()
