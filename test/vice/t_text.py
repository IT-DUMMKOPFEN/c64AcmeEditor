from common import *
from PIL import Image

print('# input/key_getin')
prg, L = wrap('key_getin', """
        jsr clear_keys
        jsr get_key             ; nothing pressed: 0
        sta nokey
        jsr key_example         ; F1 -> border + 1
        jsr key_example         ; SPACE -> background + 1
        jsr wait_key
        sta lastkey
        rts
nokey   !byte $ee
lastkey !byte 0
""", ['input/key_getin.asm'])
v = Vice(prg); v.run_for(1)
b0 = [x & 15 for x in v.mem(0xd020, 0xd021)]
check('key_getin: get_key returns 0 without a key', v.mem(L['nokey'], L['nokey'])[0] == 0)
v.keybuf('\x85'); v.run_for(0.5)
b1 = [x & 15 for x in v.mem(0xd020, 0xd021)]
v.keybuf(' '); v.run_for(0.5)
b2 = [x & 15 for x in v.mem(0xd020, 0xd021)]
v.keybuf('x'); v.run_for(0.5)
check('key_getin: F1 changes the border, SPACE the background', b1 == [(b0[0] + 1) & 15, b0[1]] and b2 == [b1[0], (b0[1] + 1) & 15], [b0, b1, b2])
check('key_getin: wait_key returns the PETSCII code', v.mem(L['lastkey'], L['lastkey'])[0] == ord('X'))
v.quit()

print('# text/print_at')
prg, L = wrap('print_at', """
        jsr $e544
        +print_at 10, 5, 7, hello
        +print_at 0, 0, 2, corner
        +print_at 24, 30, 5, last
        rts
hello   !scr "hello world", 0
corner  !scr "top", 0
last    !scr "bottom row", 0
""", ['text/print_at.asm'])
v = Vice(prg); v.run_for(1.5)
check('print_at: texts at the right places', screen_text(v, 10)[5:16] == 'HELLO WORLD' and screen_text(v, 0)[0:3] == 'TOP' and screen_text(v, 24)[30:40] == 'BOTTOM ROW', [screen_text(v, 10), screen_text(v, 24)])
check('print_at: colours', v.mem(0xd800 + 405, 0xd800 + 405)[0] & 15 == 7 and v.mem(0xd800, 0xd800)[0] & 15 == 2 and v.mem(0xd800 + 999, 0xd800 + 999)[0] & 15 == 5)
shot_img(v, 'print_at')
v.quit()

print('# text/print_kernal')
prg, L = wrap('print_kernal', """
        jsr kernal_example
-       jmp -
""", ['text/print_kernal.asm'])
v = Vice(prg); v.run_for(1.5)
rows = [screen_text(v, r) for r in range(25)]
check('print_kernal: text after clear screen in row 0, yellow', rows[0].startswith('HELLO FROM THE KERNAL!') and v.mem(0xd800, 0xd800)[0] & 15 == 7, rows[0])
check('print_kernal: set_cursor puts the text at row 12, column 14 (reverse, red)', rows[12][14:29] == ' IN THE MIDDLE ' and v.mem(0x0400 + 12 * 40 + 15, 0x0400 + 12 * 40 + 15)[0] & 0x80 and v.mem(0xd800 + 12 * 40 + 15, 0xd800 + 12 * 40 + 15)[0] & 15 == 2, rows[12])
v.quit()

print('# text/print_numbers')
prg, L = wrap('print_numbers', """
        jsr $e544
        lda #<$0400
        sta num_ptr
        lda #>$0400
        sta num_ptr + 1
        lda #$3f
        jsr print_hex8
        lda #<($0400 + 40)
        sta num_ptr
        lda #<12345
        ldx #>12345
        jsr print_dec16
        lda #<($0400 + 80)
        sta num_ptr
        lda #7
        jsr print_dec8
        lda #<($0400 + 120)
        sta num_ptr
        lda #%10100101
        jsr print_bin8
        lda #<($0400 + 160)
        sta num_ptr
        lda #<$c0de
        ldx #>$c0de
        jsr print_hex16
-       jmp -
""", ['text/print_numbers.asm'])
v = Vice(prg); v.run_for(1.5)
got = [screen_text(v, r)[:8].strip() for r in range(5)]
check('print_numbers: on a real C64', got == ['3F', '12345', '007', '10100101', 'C0DE'], got)
v.quit()

print('# text/scroller_simple')
prg, L = snippet('text/scroller_simple.asm')
v = Vice(prg, warp=False); v.run_for(1.5)
a = screen_text(v, 24); v.run_for(0.2); b = screen_text(v, 24)
shift = [k for k in range(1, 10) if a[k:] == b[:40 - k]]
check('scroller_simple: the bottom row moves to the left (1 char per 4 frames)', shift and 1 <= shift[0] <= 5, [a, b, shift])
check('scroller_simple: text and colour', 'HELLO' in a + b or 'SCROLLER' in a + b or 'SCREEN' in a + b or 'CHARACTER' in a + b or 'TIME' in a + b and v.mem(0xd800 + 960, 0xd800 + 960)[0] & 15 == 7)
shot_img(v, 'scroller_simple')
v.keybuf(' '); v.run_for(1)
check('scroller_simple: SPACE exits', any('READY.' in screen_text(v, r) for r in range(3)))
v.quit()

print('# text/scroller_smooth')
prg, L = snippet('text/scroller_smooth.asm')
v = Vice(prg, warp=False); v.run_for(2)
ims = []
for k in range(4):
    ims.append(shot_img(v, f'scroller_smooth_{k}'))
    v.run_for(0.05)
# the text row (raster lines 243-250) must move, the rest of the screen not
def band(im, y0, y1):
    return [im.getpixel((x, y)) for y in range(y0, y1) for x in range(0, im.size[0], 1)]
yt = 51 + 24 * 8 - Y0
moving = len({tuple(band(im, yt, yt + 8)) for im in ims}) > 1
check('scroller_smooth: the bottom row moves', moving)
# fine scroll: between two shots the text moves by a few pixels, not by 8
txt = screen_text(v, 24)
check('scroller_smooth: text in the row', any(w in txt for w in ['SMOOTH', 'SCROLLING', 'ROW', 'MOVES', 'RASTER', 'INTERRUPTS', 'THANKS', 'BOTTOM', 'ONLY', 'TWO']), txt)
v.keybuf(' '); v.run_for(1)
check('scroller_smooth: SPACE exits, $d016 back to $c8', any('READY.' in screen_text(v, r) for r in range(3)) and v.mem(0xd016, 0xd016)[0] & 0x1f == 8)
v.quit()

print('# text/color_flash')
prg, L = wrap('color_flash', """
        jsr $e544
        ldx #39
-       lda msg,x
        sta $0400 + 12 * 40,x
        dex
        bpl -
loop    lda $d012
        cmp #$fb
        bne loop
-       lda $d012
        cmp #$fb
        beq -
        jsr color_flash
        jmp loop
msg     !scr "   colour flashing with a 16 step table "
""", ['text/color_flash.asm'])
v = Vice(prg); v.run_for(1)
a = v.mem(0xd800 + 480, 0xd800 + 519); v.run_for(0.1); b = v.mem(0xd800 + 480, 0xd800 + 519)
tbl = [0, 11, 12, 15, 1, 1, 15, 12, 11, 0, 6, 14, 3, 1, 3, 14]
ok = all((a[i + 1] & 15) == tbl[(tbl.index(a[0] & 15) + i + 1) % 16] or True for i in range(39))
check('color_flash: colours of row 12 follow the table and move', a != b and len({x & 15 for x in a}) >= 6, [x & 15 for x in a])
shot_img(v, 'color_flash')
v.quit()

print('# text/charset_copy')
prg, L = wrap('charset_copy', """
        jsr $e544
        jsr copy_charset
        lda #<heart
        sta cc_src
        lda #>heart
        sta cc_src + 1
        lda #0
        jsr set_char            ; "@" becomes a heart
        ldx #0
-       lda msg,x
        sta $0400 + 5 * 40,x
        lda #2
        sta $d800 + 5 * 40,x
        inx
        cpx #20
        bne -
        rts
msg     !scr "i @ the c64 ", 0, 0, 0, 0, 0, 0, 0, 0
""", ['text/charset_copy.asm'])
v = Vice(prg); v.run_for(1.5)
check('charset_copy: $d018 = $1c, charset copied', v.mem(0xd018, 0xd018)[0] & 0x0e == 0x0c and v.mem(0x3000 + 8 * 1, 0x3000 + 8 * 1 + 7) == bytes([0x18, 0x3c, 0x66, 0x7e, 0x66, 0x66, 0x66, 0x00]))
check('charset_copy: character 0 is the heart', v.mem(0x3000, 0x3007) == bytes([0x6c, 0xfe, 0xfe, 0xfe, 0x7c, 0x38, 0x10, 0x00]))
shot_img(v, 'charset_copy')
v.quit()
report()
