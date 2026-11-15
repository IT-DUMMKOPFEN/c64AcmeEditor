from common import *

print('# basics/basic_start_black')
prg, L = snippet('basics/basic_start_black.asm')
v = Vice(prg)
v.run_for(1.5)
check('basic_start: black border+background', v.mem(0xd020, 0xd021)[0] & 15 == 0 and v.mem(0xd021, 0xd021)[0] & 15 == 0)
check('basic_start: screen cleared', set(v.mem(0x0400, 0x07e7)) == {0x20})
check('basic_start: text colour white', v.mem(0x0286, 0x0286)[0] == 1)
v.shot(SHOTS + '/basic_start_black.png')
v.keybuf(' ')
v.run_for(1)
check('basic_start: SPACE returns to BASIC (READY.)', 'READY.' in screen_text(v, 1) or 'READY.' in screen_text(v, 0), screen_text(v, 1))
check('basic_start: colours restored', [x & 15 for x in v.mem(0xd020, 0xd021)] == [14, 6])
v.quit()

print('# basics/return_to_basic')
body = """
        ldx #100                ; wait 2 seconds (VICE autostart must be finished)
--      lda $d012
        bne --
-       lda $d012
        beq -
        dex
        bne --
        sei
        lda #$35                ; mess everything up
        sta $01
        lda $dd00
        and #$fc
        ora #2
        sta $dd00
        lda #$3b
        sta $d011
        lda #$ff
        sta $d015
        lda #$0f
        sta $d418
        lda #1
        sta $d01a
        lda #$7f
        sta $dc0d
        lda #<test_done
        sta $0314
        lda #>test_done
        sta $0315
        jmp return_to_basic
"""
prg, L = wrap('return_to_basic', body, ['basics/return_to_basic.asm'])
v = Vice(prg)
v.run_for(4)
txt = screen_text(v, 0) + screen_text(v, 1)
check('return_to_basic: READY. shown', 'READY.' in txt, txt)
check('return_to_basic: registers back to normal', (v.mem(1, 1)[0] & 7) == 7 and (v.mem(0xdd00, 0xdd00)[0] & 3) == 3 and v.mem(0xd015, 0xd015)[0] == 0 and (v.mem(0xd011, 0xd011)[0] & 0x7f) == 0x1b,
      [hex(x) for x in (v.mem(1, 1)[0], v.mem(0xdd00, 0xdd00)[0], v.mem(0xd015, 0xd015)[0], v.mem(0xd011, 0xd011)[0])])
v.keybuf('print 6*7\n')
v.run_for(1)
txt = ''.join(screen_text(v, r) for r in range(0, 6))
check('return_to_basic: BASIC still works (PRINT 6*7)', ' 42 ' in txt, txt)
v.quit()

print('# basics/wait_frame')
body = """
        lda #0
        sta count
        sta count + 1
-       jsr wait_frame
        inc count
        bne -
        inc count + 1
        jmp -
count   !word 0
"""
prg, L = wrap('wait_frame', body, ['basics/wait_frame.asm'])
v = Vice(prg, warp=False)
v.run_for(1)
c0 = int.from_bytes(v.mem(L['count'], L['count'] + 1), 'little'); j0 = int.from_bytes(v.mem(0xa0, 0xa2), 'big')
v.run_for(3)
c1 = int.from_bytes(v.mem(L['count'], L['count'] + 1), 'little'); j1 = int.from_bytes(v.mem(0xa0, 0xa2), 'big')
ratio = (c1 - c0) / max(1, (j1 - j0))       # frames (50 Hz) per jiffy (60 Hz) = 0.833
check('wait_frame: exactly one call per frame', abs(ratio - 50 / 60) < 0.03, f'frames {c1 - c0}, jiffies {j1 - j0}, ratio {ratio:.3f}')
v.quit()

print('# basics/clear_screen')
prg, L = wrap('clear_screen', """
        lda #$51                ; ball character
        ldx #7
        jsr clear_screen
""", ['basics/clear_screen.asm'])
v = Vice(prg)
v.run_until(L['test_done'])
check('clear_screen: 1000 characters and colours', set(v.mem(0x0400, 0x07e7)) == {0x51} and {c & 15 for c in v.mem(0xd800, 0xdbe7)} == {7} and v.mem(0x07e8, 0x07e8)[0] != 0x51)
v.shot(SHOTS + '/clear_screen.png')
v.quit()

print('# basics/rom_off')
# 1) the main program must keep running after rom_off (no interrupt storm)
prg, L = wrap('rom_off', """
        jsr rom_off
-       inc counter
        bne -
        inc counter + 1
        jmp -
counter !word 0
""", ['basics/rom_off.asm'])
v = Vice(prg, warp=False)
v.run_for(1.0)
a = int.from_bytes(v.mem(L['counter'], L['counter'] + 1), 'little')
v.run_for(1.0)
b = int.from_bytes(v.mem(L['counter'], L['counter'] + 1), 'little')
check('rom_off: $01 = $35', v.mem(1, 1)[0] & 7 == 5, hex(v.mem(1, 1)[0]))
check('rom_off: main program keeps running (no interrupt storm)', (b - a) % 65536 > 20000, f'{a} -> {b}')
v.quit()
# 2) NMI blocker: another NMI source must not get through
prg, L = wrap('rom_off_nmi', """
        jsr rom_off
        lda #<nmi_count          ; count every NMI from now on
        sta $fffa
        lda #>nmi_count
        sta $fffb
        lda #<1000
        sta $dd06               ; CIA 2 timer B: NMI every 1000 cycles
        lda #>1000
        sta $dd07
        lda #$82
        sta $dd0d
        lda #$11
        sta $dd0f
-       jmp -
nmi_count
        inc nmis
        rti
nmis    !byte 0
""", ['basics/rom_off.asm'])
v = Vice(prg)
v.run_for(1.0)
check('rom_off: NMI blocker stops further NMIs (RESTORE)', v.mem(L['nmis'], L['nmis'])[0] == 0, v.mem(L['nmis'], L['nmis'])[0])
v.quit()

report()
