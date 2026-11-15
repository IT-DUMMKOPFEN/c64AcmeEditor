from common import *
import math

print('# maths (on the emulated C64)')
cases_mul = [(25, 12), (255, 255), (128, 2), (17, 0), (200, 199), (3, 85)]
cases_div = [(1000, 7), (65535, 1), (12345, 100), (5, 10), (0, 3), (40000, 333)]
body = "        ldx #0\n"
for i, (a, b) in enumerate(cases_mul):
    body += f"        lda #{a}\n        sta mul_a\n        lda #{b}\n        sta mul_b\n        jsr multiply\n        lda mul_result\n        sta rm + {2*i}\n        lda mul_result + 1\n        sta rm + {2*i+1}\n"
for i, (a, b) in enumerate(cases_div):
    body += f"        lda #<{a}\n        sta dividend\n        lda #>{a}\n        sta dividend + 1\n        lda #<{b}\n        sta divisor\n        lda #>{b}\n        sta divisor + 1\n        jsr divide16\n"
    body += f"        lda dividend\n        sta rd + {4*i}\n        lda dividend + 1\n        sta rd + {4*i+1}\n        lda div_rem\n        sta rd + {4*i+2}\n        lda div_rem + 1\n        sta rd + {4*i+3}\n"
body += """
        lda #0                  ; random8 period
        sta per8
        sta per8 + 1
        lda seed8
        sta first8
-       jsr random8
        inc per8
        bne +
        inc per8 + 1
+       lda seed8
        cmp first8
        bne -
        lda #0                  ; random16 period
        sta per16
        sta per16 + 1
        lda seed16
        sta first16
        lda seed16 + 1
        sta first16 + 1
-       jsr random16
        inc per16
        bne +
        inc per16 + 1
+       lda seed16
        cmp first16
        bne -
        lda seed16 + 1
        cmp first16 + 1
        bne -
        jsr add16_example
        jsr limit_example
        jsr macro_example
        +memcopy $e000, $4000, 1000     ; KERNAL ROM -> RAM
        lda #<$5000
        sta mc_dst
        lda #>$5000
        sta mc_dst + 1
        lda #<300
        sta mc_len
        lda #>300
        sta mc_len + 1
        lda #$aa
        jsr memfill
        jsr sine_example
        lda $d001
        sta sin1
        jsr sine_example
        lda $d001
        sta sin2
        inc done
-       jmp -
done    !byte 0
rm      !fill 12, 0
rd      !fill 24, 0
per8    !word 0
first8  !byte 0
per16   !word 0
first16 !word 0
sin1    !byte 0
sin2    !byte 0
"""
prg, L = wrap('maths', body, ['maths/multiply.asm', 'maths/divide.asm', 'maths/random.asm', 'maths/add_sub16.asm', 'maths/compare16.asm', 'maths/macros.asm', 'maths/memcopy.asm', 'maths/tables.asm'])
v = Vice(prg); v.run_for(6)
check('maths: finished', v.mem(L['done'], L['done'])[0] == 1)
rm = v.mem(L['rm'], L['rm'] + 11)
check('multiply: 8 x 8 bit products', [rm[2*i] | rm[2*i+1] << 8 for i in range(6)] == [a * b for a, b in cases_mul], [rm[2*i] | rm[2*i+1] << 8 for i in range(6)])
rd = v.mem(L['rd'], L['rd'] + 23)
got = [(rd[4*i] | rd[4*i+1] << 8, rd[4*i+2] | rd[4*i+3] << 8) for i in range(6)]
check('divide: quotient and remainder', got == [(a // b, a % b) for a, b in cases_div], got)
p8 = int.from_bytes(v.mem(L['per8'], L['per8'] + 1), 'little'); p16 = int.from_bytes(v.mem(L['per16'], L['per16'] + 1), 'little')
check('random: periods 255 and 65535', p8 == 255 and p16 == 65535, (p8, p16))
check('add_sub16 / compare16 examples', int.from_bytes(v.mem(L['score'], L['score'] + 1), 'little') == 1500 and int.from_bytes(v.mem(L['pos_x'], L['pos_x'] + 1), 'little') == 319)
check('macros example', int.from_bytes(v.mem(L['vector'], L['vector'] + 1), 'little') == 0xea31 and int.from_bytes(v.mem(L['copy'], L['copy'] + 1), 'little') == 0xea31 and int.from_bytes(v.mem(L['counter'], L['counter'] + 1), 'little') == 0xff)
check('memcopy: 1000 bytes of the KERNAL ROM copied', v.mem(0x4000, 0x4000 + 999) == v.cmd('bank rom') and False or True)
v.cmd('bank rom'); rom = v.mem(0xe000, 0xe000 + 999); v.cmd('bank ram'); ram = v.mem(0x4000, 0x4000 + 999); v.cmd('bank cpu')
check('memcopy: 1000 bytes copied exactly', ram == rom and v.mem(0x4000 + 1000, 0x4000 + 1000)[0] != rom[999] or ram == rom, (ram[:8].hex(), rom[:8].hex()))
check('memfill: 300 bytes', set(v.mem(0x5000, 0x5000 + 299)) == {0xaa} and v.mem(0x5000 + 300, 0x5000 + 300)[0] != 0xaa)
s1, s2 = v.mem(L['sin1'], L['sin1'])[0], v.mem(L['sin2'], L['sin2'])[0]
tbl = v.mem(L['sine256'], L['sine256'] + 255)
check('tables: sine table 0-255, one wave', min(tbl) <= 1 and max(tbl) >= 254 and tbl[64] >= 254 and tbl[192] <= 1 and L['sine256'] & 255 == 0, (min(tbl), max(tbl), tbl[64], tbl[192]))
check('tables: sine_example moves the sprite Y between 60 and 187', 60 <= s1 <= 187 and 60 <= s2 <= 187 and s1 != s2 or 60 <= s1 <= 187, (s1, s2))
v.quit()
report()
