from common import *
import json
out = {}
# key_matrix: test every key of the documented table, results into a table
keys = [('SPACE', 0x7f, 0x10), ('RETURN', 0xfe, 0x02), ('Q', 0x7f, 0x40), ('A', 0xfd, 0x04), ('Z', 0xfd, 0x10), ('P', 0xdf, 0x02),
        ('W', 0xfd, 0x02), ('S', 0xfd, 0x20), ('1', 0x7f, 0x01), ('F1', 0xfe, 0x10), ('F7', 0xfe, 0x08), ('RUNSTOP', 0x7f, 0x80)]
body = "        sei\n-\n"
for i, (n, c, r) in enumerate(keys):
    body += f"        ldx #${c:02x}\n        lda #${r:02x}\n        jsr check_key\n        sta res + {i}\n"
body += "        jsr space_pressed\n        php\n        pla\n        sta res + 12\n        jmp -\nres     !fill 13, 0\n"
prg, L = wrap('key_matrix', body, ['input/key_matrix.asm'])
out['key_matrix'] = {'prg': prg, 'res': L['res'], 'keys': [k[0] for k in keys]}
# wait_space: count how long it waits
prg, L = wrap('wait_space', """
        jsr wait_space
        inc done
-       jmp -
done    !byte 0
""", ['input/wait_space.asm'])
out['wait_space'] = {'prg': prg, 'done': L['done']}
prg, L = wrap('joystick', """
-       lda $d012               ; once per frame
        cmp #$fb
        bne -
-       lda $d012
        cmp #$fb
        beq -
        jsr read_joy2
        lda joy_dx
        sta r2
        lda joy_dy
        sta r2 + 1
        lda joy_fire
        sta r2 + 2
        lda joy_press
        beq +
        inc presses2
+       jsr read_joy1
        lda joy_dx
        sta r1
        lda joy_dy
        sta r1 + 1
        jmp test_main
r2      !byte 0, 0, 0
r1      !byte 0, 0
presses2 !byte 0
""", ['input/joystick.asm'])
out['joystick'] = {'prg': prg, 'r2': L['r2'], 'r1': L['r1'], 'presses2': L['presses2']}
for p in ['sprites/sprite_joystick.asm', 'effects/raster_bar.asm', 'effects/vertical_scroller.asm']:
    prg, L = snippet(p)
    out[os.path.basename(p)[:-4]] = {'prg': prg, **L}
json.dump(out, open(BUILD + '/matrix.json', 'w'))
