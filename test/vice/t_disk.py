from common import *
from vice import C1541

def make_d64(path, files):
    if os.path.exists(path):
        os.remove(path)
    subprocess.run([C1541, '-format', 'snippets,64', 'd64', path], check=True, capture_output=True)
    for name, data in files:
        tmp = os.path.join(BUILD, 'f_' + name)
        open(tmp, 'wb').write(data)
        subprocess.run([C1541, path, '-write', tmp, name], check=True, capture_output=True)

pic = bytes([0x00, 0xc0]) + bytes((i * 7 + 3) & 255 for i in range(600))
d64 = os.path.join(BUILD, 'disk.d64')
make_d64(d64, [('picture', pic), ('other file', bytes([0x01, 0x08]) + b'\x00' * 300)])

print('# disk/load_file')
prg, L = wrap('load_file', """
        lda #8
        sta $ba                 ; (device 8, as after loading from disk)
        jsr load_file
        stx end_lo
        sty end_hi
        inc done
-       jmp -
done    !byte 0
end_lo  !byte 0
end_hi  !byte 0
""", ['disk/load_file.asm'])
v = Vice(prg, d64=d64); v.run_for(12)
check('load_file: file loaded to its address $c000', v.mem(L['done'], L['done'])[0] == 1 and v.mem(0xc000, 0xc000 + 599) == pic[2:], v.mem(0xc000, 0xc00f).hex())
check('load_file: X/Y = end address + 1, no error', v.mem(L['end_lo'], L['end_hi']) == (0xc000 + 600).to_bytes(2, 'little') and v.mem(L['load_error'], L['load_error'])[0] == 0, v.mem(L['end_lo'], L['end_hi']).hex())
v.quit()

print('# disk/load_file (file missing)')
make_d64(os.path.join(BUILD, 'empty.d64'), [])
v = Vice(prg, d64=os.path.join(BUILD, 'empty.d64')); v.run_for(12)
check('load_file: missing file -> error code 4, red border', v.mem(L['load_error'], L['load_error'])[0] == 4 and v.mem(0xd020, 0xd020)[0] & 15 == 2, (v.mem(L['load_error'], L['load_error'])[0], v.mem(0xd020, 0xd020)[0] & 15))
v.quit()

print('# disk/save_file')
d64s = os.path.join(BUILD, 'save.d64')
make_d64(d64s, [('highscore', bytes([0, 0xc0, 1, 2, 3]))])      # exists: "@0:" must replace it
prg, L = wrap('save_file', """
        ldx #0
-       txa
        eor #$5a
        sta $c000,x
        inx
        bne -
        jsr save_file
        inc done
-       jmp -
done    !byte 0
""", ['disk/save_file.asm'])
v = Vice(prg, d64=d64s); v.run_for(20)
ok = v.mem(L['done'], L['done'])[0] == 1 and v.mem(0xd020, 0xd020)[0] & 15 != 2
v.quit()
time.sleep(0.5)
out = os.path.join(BUILD, 'highscore.out')
if os.path.exists(out):
    os.remove(out)
subprocess.run([C1541, d64s, '-read', 'highscore', out], capture_output=True)
data = open(out, 'rb').read() if os.path.exists(out) else b''
check('save_file: no error', ok)
check('save_file: the file on the disk = $c000-$c0ff with load address (replaced)', data == bytes([0, 0xc0]) + bytes(i ^ 0x5a for i in range(256)), data[:8].hex())
listing = subprocess.run([C1541, d64s, '-list'], capture_output=True, text=True).stdout
check('save_file: only one "highscore" on the disk', listing.count('"highscore"') == 1, listing)

print('# disk/directory')
prg, L = wrap('directory', """
        jsr $e544
        jsr directory
        inc done
-       jmp -
done    !byte 0
""", ['disk/directory.asm'])
v = Vice(prg, d64=d64); v.run_for(15)
rows = [screen_text(v, r) for r in range(25)]
txt = '\n'.join(rows)
check('directory: finished', v.mem(L['done'], L['done'])[0] == 1)
check('directory: header, files and BLOCKS FREE are listed', 'SNIPPETS' in txt and '"PICTURE"' in txt and '"OTHER FILE"' in txt and 'BLOCKS FREE' in txt, txt)
check('directory: block numbers', any(r.strip().startswith('3 ') and 'PICTURE' in r for r in rows), txt)
shot_img(v, 'directory')
v.quit()
report()
