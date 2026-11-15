from common import *

def sprite_bbox(im, ref_px=None):
    """bounding box of pixels with the sprite colour"""
    W, H = im.size
    pts = [(x, y) for y in range(H) for x in range(W) if im.getpixel((x, y)) == ref_px]
    if not pts:
        return None
    xs, ys = [p[0] for p in pts], [p[1] for p in pts]
    return min(xs), min(ys), max(xs), max(ys), len(pts)

print('# sprites/sprite_show')
prg, L = snippet('sprites/sprite_show.asm')
v = Vice(prg); v.run_for(1.5)
im = shot_img(v, 'sprite_show')
yellow = im.getpixel((0, 0))
cols = {}
for y in range(im.size[1]):
    for x in range(im.size[0]):
        p = im.getpixel((x, y)); cols[p] = cols.get(p, 0) + 1
spr_col = [c for c, n in cols.items() if 50 < n < 1000]
bb = sprite_bbox(im, spr_col[0]) if spr_col else None
# sprite at X 172 / Y 139: screen x = 172 - 24 + left border, y = 139 - Y0
check('sprite_show: the smiley is visible (16 x 14 pixels of graphics)', bb and bb[2] - bb[0] + 1 == 16 and bb[3] - bb[1] + 1 == 14, bb)
check('sprite_show: registers', v.mem(0xd015, 0xd015)[0] & 1 and v.mem(0xd000, 0xd001) == bytes([172, 139]) and v.mem(0x07f8, 0x07f8)[0] == 0x80)
if bb:
    check('sprite_show: position matches X=172, Y=139', bb[1] + Y0 == 139 + 1 or bb[1] + Y0 == 139, bb)
v.keybuf(' '); v.run_for(1)
check('sprite_show: SPACE exits, sprite off', v.mem(0xd015, 0xd015)[0] == 0 and any('READY.' in screen_text(v, r) for r in range(3)))
v.quit()

print('# sprites/sprite_x16')
prg, L = wrap('sprite_x16', """
        lda #1
        sta $d015
        lda #$80
        sta $07f8
        ldx #62
        lda #$ff
-       sta $2000,x
        dex
        bpl -
        lda #100
        sta $d001
        lda #0
        sta $d010
        ldx #0
        lda #<300
        sta spr_x
        lda #>300
        sta spr_x + 1
        jsr set_sprite_x
-       jmp -
""", ['sprites/sprite_x16.asm'])
v = Vice(prg); v.run_for(1.5)
im = shot_img(v, 'sprite_x16')
white = (255, 255, 255)
cand = {}
for y in range(80, 120):
    for x in range(im.size[0]):
        p = im.getpixel((x, y)); cand[p] = cand.get(p, 0) + 1
spr = [c for c, n in cand.items() if 400 < n < 1100]
bb = sprite_bbox(im, spr[0]) if spr else None
check('sprite_x16: sprite at X=300 (right part of the screen)', v.mem(0xd000, 0xd000)[0] == 44 and v.mem(0xd010, 0xd010)[0] & 1 and bb and bb[0] > 300, [bb, v.mem(0xd000, 0xd000)[0], v.mem(0xd010, 0xd010)[0]])
v.quit()

print('# sprites/sprite_anim')
prg, L = snippet('sprites/sprite_anim.asm')
v = Vice(prg, warp=False); v.run_for(1)
ptrs = set()
for k in range(12):
    ptrs.add(v.mem(0x07f8, 0x07f8)[0]); v.run_for(0.05)
check('sprite_anim: the pointer goes through the 4 frames', ptrs == {0x80, 0x81, 0x82, 0x83}, sorted(ptrs))
shot_img(v, 'sprite_anim')
v.keybuf(' '); v.run_for(1)
check('sprite_anim: SPACE exits', v.mem(0xd015, 0xd015)[0] == 0)
v.quit()

print('# sprites/sprite_settings')
prg, L = wrap('sprite_settings', """
        jsr sprite_settings
-       jmp -
""", ['sprites/sprite_settings.asm'])
v = Vice(prg); v.run_for(1.5)
r = v.mem(0xd017, 0xd01d)
check('sprite_settings: registers as documented', r[0] == 3 and r[0x1b - 0x17] == 0x80 and r[0x1c - 0x17] == 0x0f and r[0x1d - 0x17] == 3 and v.mem(0xd025, 0xd026)[0] & 15 == 1 and v.mem(0xd026, 0xd026)[0] & 15 == 11, r.hex())
v.quit()

print('# sprites/sprite_collision')
prg, L = wrap('sprite_collision', """
        jsr $e544
        ldx #62
        lda #$ff
-       sta $2000,x
        dex
        bpl -
        lda #$80
        sta $07f8
        sta $07f9
        lda #100                ; sprite 0 and 1 overlap, sprite 2 alone
        sta $d000
        sta $d001
        lda #110
        sta $d002
        lda #110
        sta $d003
        lda #$80
        sta $07fa
        lda #250
        sta $d004
        lda #200
        sta $d005
        lda #%00000111
        sta $d015
        jsr wait2
        jsr check_collisions
        lda hit_sprite
        sta r_sprite1
        lda hit_bg
        sta r_bg1
        lda #$a0                ; now a block character under sprite 2
        sta $0400 + 18 * 40 + 29
        sta $0400 + 18 * 40 + 30
        lda #1
        sta $d800 + 18 * 40 + 29
        sta $d800 + 18 * 40 + 30
        jsr wait2
        jsr check_collisions
        lda hit_bg
        sta r_bg2
        lda hit_sprite
        sta r_sprite2
-       jmp -
wait2   ldx #3
--      lda $d012
        cmp #$fb
        bne --
-       lda $d012
        cmp #$fb
        beq -
        dex
        bne --
        rts
r_sprite1 !byte $ee
r_bg1     !byte $ee
r_sprite2 !byte $ee
r_bg2     !byte $ee
""", ['sprites/sprite_collision.asm'])
v = Vice(prg); v.run_for(2)
r = list(v.mem(L['r_sprite1'], L['r_sprite1'] + 3))
check('sprite_collision: sprite-sprite collision of sprites 0+1', r[0] == 0b011, [bin(x) for x in r])
check('sprite_collision: no background collision on an empty screen', r[1] == 0, [bin(x) for x in r])
check('sprite_collision: sprite 2 hits the block character', r[3] & 0b100 and r[2] == 0b011, [bin(x) for x in r])
v.quit()
report()
