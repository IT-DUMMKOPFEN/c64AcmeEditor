from common import *

print('# interrupts/irq_kernal')
prg, L = wrap('irq_kernal', """
        jsr irq_init
-       jsr $ffe4               ; keyboard works through the KERNAL part
        cmp #' '
        bne -
        jsr irq_stop
        rts
""", ['interrupts/irq_kernal.asm'])
v = Vice(prg); v.run_for(1)
im = shot_img(v, 'irq_kernal'); col = border_column(im); base = col[0]
band = [y for y, c in enumerate(col) if c != base]
check('irq_kernal: a border line at raster line $80', band and abs(band[0] + Y0 - 0x80) <= 2 and len(band) <= 3, band)
check('irq_kernal: KERNAL vector points to irq_handler', v.mem(0x314, 0x315) == L['irq_handler'].to_bytes(2, 'little'))
v.keybuf(' '); v.run_for(1)
check('irq_kernal: GETIN works, irq_stop restores $ea31', v.mem(0x314, 0x315) == bytes([0x31, 0xea]) and v.mem(0xd01a, 0xd01a)[0] & 1 == 0)
v.keybuf('print 1+1\n'); v.run_for(1)
check('irq_kernal: BASIC works after irq_stop', any(' 2 ' in screen_text(v, r) for r in range(25)))
v.quit()

print('# interrupts/irq_no_kernal')
prg, L = wrap('irq_no_kernal', """
        jsr irq_init_nokernal
-       inc counter
        bne -
        inc counter + 1
        jmp -
counter !word 0
""", ['interrupts/irq_no_kernal.asm'])
v = Vice(prg); v.run_for(1)
im = shot_img(v, 'irq_no_kernal'); col = border_column(im); base = col[0]
band = [y for y, c in enumerate(col) if c != base]
c1 = v.mem(L['counter'], L['counter'] + 1); v.run_for(0.3); c2 = v.mem(L['counter'], L['counter'] + 1)
check('irq_no_kernal: ROMs off, vector in $fffe', v.mem(1, 1)[0] & 7 == 5 and v.mem(0xfffe, 0xffff) == L['irq_nokernal'].to_bytes(2, 'little'))
check('irq_no_kernal: the interrupt draws its line at $80', band and abs(band[0] + Y0 - 0x80) <= 2 and len(band) <= 3, band)
check('irq_no_kernal: main program keeps running', c1 != c2)
v.quit()

print('# interrupts/irq_chain')
prg, L = wrap('irq_chain', """
        jsr chain_init
-       jsr $ffe4
        cmp #' '
        bne -
        jsr chain_stop
        rts
""", ['interrupts/irq_chain.asm'])
v = Vice(prg); v.run_for(1)
im = shot_img(v, 'irq_chain'); col = border_column(im)
pal = {}
seq = []
for y, c in enumerate(col):
    if not seq or seq[-1][1] != c:
        seq.append((y, c))
lines = [y + Y0 for y, c in seq]
want = [0x10, 0x72, 0xa2, 0xd2]
# each zone line must appear as a colour change
hits = [any(abs(l - w) <= 2 for l in lines) for w in want if w - Y0 >= 0]
check('irq_chain: colour changes at the 4 zone lines', all(hits) and len(seq) <= 6, [(y + Y0, c) for y, c in seq])
v.keybuf(' '); v.run_for(1)
check('irq_chain: keyboard works, chain_stop restores the KERNAL', v.mem(0x314, 0x315) == bytes([0x31, 0xea]))
v.quit()

print('# interrupts/irq_stable')
prg, L = wrap('irq_stable', """
        jsr stable_init
-       inc $0400               ; a busy main program (random jitter source)
        lda $0401
        adc #3
        sta $0401
        jmp -
""", ['interrupts/irq_stable.asm'])
v = Vice(prg); v.run_for(1)
edges_all = []
ok_all = True
for k in range(3):
    im = shot_img(v, f'irq_stable_{k}')
    W, H = im.size
    rows = []
    for line in range(0xfa, 0xfa + 16):
        y = line - Y0
        if y >= H:
            continue
        row = [im.getpixel((x, y)) for x in range(W)]
        # x where the new colour of this line starts (first change from the left)
        ch = [x for x in range(1, W) if row[x] != row[x - 1]]
        rows.append(ch[0] if ch else None)
    edges_all.append(rows)
    v.run_for(0.37)
flat = [e for r in edges_all for e in r[1:-1] if e is not None]
check('irq_stable: colour bars change at the same x in every line and frame', flat and max(flat) - min(flat) == 0, edges_all)
v.quit()

print('# interrupts/irq_timer')
prg, L = wrap('irq_timer', """
        lda $dd0e               ; CIA 2 time-of-day clock as reference (50 Hz)
        ora #$80
        sta $dd0e
        lda #0
        sta $dd0b
        sta $dd0a
        sta $dd09
        sta $dd08               ; (writing tenths starts the clock)
        jsr timer_init
        jsr tick                ; wait for the start of a second
        lda timer_count
        sta first
        jsr tick
        jsr tick                ; two seconds later
        lda timer_count
        sta last
        jsr timer_stop
        rts
tick    lda $dd09
-       cmp $dd09
        beq -
        lda $dd08               ; (unlatch)
        rts
first   !byte 0
last    !byte 0
""", ['interrupts/irq_timer.asm'])
v = Vice(prg); v.run_for(5)
n = (v.mem(L['last'], L['last'])[0] - v.mem(L['first'], L['first'])[0]) % 256
check('irq_timer: 100 interrupts per second', abs(n - 200) <= 2, f'{n} interrupts in 2 seconds')
check('irq_timer: timer_stop restores the KERNAL routine', v.mem(0x314, 0x315) == bytes([0x31, 0xea]) and v.mem(0xdc04, 0xdc05) != b'')
v.keybuf('print 3+3\n'); v.run_for(1)
check('irq_timer: KERNAL fine after timer_stop', any(' 6 ' in screen_text(v, r) for r in range(25)))
v.quit()
report()
