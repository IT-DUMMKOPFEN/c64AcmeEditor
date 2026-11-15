from common import *
import numpy as np, wave

def load_wav(p):
    w = wave.open(p)
    n, ch, rate = w.getnframes(), w.getnchannels(), w.getframerate()
    a = np.frombuffer(w.readframes(n), dtype=np.int16).astype(float)
    if ch > 1:
        a = a.reshape(-1, ch).mean(axis=1)
    return a, rate

def rms(a):
    return float(np.sqrt(np.mean(a * a))) if len(a) else 0.0

def seg(a, rate, t0, t1):
    return a[int(t0 * rate):int(t1 * rate)]

def peak_freq(a, rate, fmin=20, fmax=5000):
    a = a - a.mean()
    f = np.abs(np.fft.rfft(a * np.hanning(len(a))))
    fr = np.fft.rfftfreq(len(a), 1 / rate)
    m = (fr >= fmin) & (fr <= fmax)
    return float(fr[m][np.argmax(f[m])])

def centroid(a, rate):
    a = a - a.mean()
    f = np.abs(np.fft.rfft(a * np.hanning(len(a))))
    fr = np.fft.rfftfreq(len(a), 1 / rate)
    return float((f * fr).sum() / max(1e-9, f.sum()))

def flat(a, rate):
    a = a - a.mean()
    p = np.abs(np.fft.rfft(a * np.hanning(len(a)))) ** 2 + 1e-9
    fr = np.fft.rfftfreq(len(a), 1 / rate)
    p = p[(fr > 100) & (fr < 8000)]
    return float(np.exp(np.mean(np.log(p))) / np.mean(p))

def zcr(a):
    a = a - a.mean()
    return float(np.mean(np.abs(np.diff(np.sign(a))) > 0))

WAITS = """
waitf   ldx #50                 ; X = frames? no: wait 50 frames (1 s)
--      lda $d012
        cmp #$fb
        bne --
-       lda $d012
        cmp #$fb
        beq -
        dex
        bne --
        rts
"""

def record(name, prg, seconds, keys_at=None):
    wav = os.path.join(BUILD, name + '.wav')
    if os.path.exists(wav):
        os.remove(wav)
    v = Vice(prg, wav=wav, warp=False)
    t0 = time.time()
    if keys_at:
        v.go(); time.sleep(keys_at); v.enter(); v.keybuf(' ')
    v.run_for(max(0.1, seconds - (time.time() - t0)))
    v.quit()
    return load_wav(wav)

print('# sound/sid_music')
prg, L = snippet('sound/sid_music.asm')
a, rate = record('sid_music', prg, 6, keys_at=4)
T = len(a) / rate
check('sid_music: the tune plays', rms(seg(a, rate, T - 4.5, T - 3)) > 300, (T, rms(seg(a, rate, T - 4.5, T - 3))))
check('sid_music: silence after SPACE', rms(seg(a, rate, T - 1.2, T)) < 30, rms(seg(a, rate, T - 1.2, T)))

print('# sound/sid_reset')
prg, L = wrap('sid_reset', """
        lda #15
        sta $d418
        lda #$00
        sta $d405
        lda #$f0                ; sustain full
        sta $d406
        lda #<7451              ; 440 Hz
        sta $d400
        lda #>7451
        sta $d401
        lda #$21                ; sawtooth on
        sta $d404
        jsr waitf
        jsr waitf
        jsr sid_reset
-       jmp -
""" + WAITS, ['sound/sid_reset.asm'])
a, rate = record('sid_reset', prg, 8)
t_on = rms(seg(a, rate, 3.3, 4.5)); t_off = rms(seg(a, rate, 5.8, 7.5))
check('sid_reset: tone before, silence after the reset', t_on > 300 and t_off < 30, (t_on, t_off))
check('sid_reset: the test tone is 440 Hz', abs(peak_freq(seg(a, rate, 3.3, 4.5), rate) - 440) < 8, peak_freq(seg(a, rate, 3.3, 4.5), rate))

print('# sound/sound_effects')
prg, L = wrap('sound_effects', """
        jsr sfx_init
        jsr waitf
        jsr sfx_shot
        jsr waitf
        jsr waitf
        jsr sfx_explosion
        jsr waitf
        jsr waitf
        jsr waitf
        jsr sfx_beep
-       jmp -
""" + WAITS, ['sound/sound_effects.asm'])
a, rate = record('sound_effects', prg, 12)
env = [rms(seg(a, rate, t / 10, t / 10 + 0.1)) for t in range(0, 120)]
loud = [t / 10 for t, e in enumerate(env) if e > 200]
# find the three onsets
on = [loud[0]] + [t for p, t in zip(loud, loud[1:]) if t - p > 0.35] if loud else []
on = on[-3:]          # (the first click is sfx_init switching the volume on)
check('sound_effects: three sounds 1 s, 3 s and 6 s after the start', len(on) == 3 and abs(on[1] - on[0] - 2) < 0.3 and abs(on[2] - on[1] - 3) < 0.3, [on, [round(e) for e in env]])
if len(on) == 3:
    s1, s2, s3 = on
    shot = seg(a, rate, s1, s1 + 0.15); expl = seg(a, rate, s2, s2 + 0.3); beep = seg(a, rate, s3, s3 + 0.15)
    d1 = sum(1 for t in range(int(s1 * 10), int(s2 * 10)) if env[t] > 200) / 10
    d2 = sum(1 for t in range(int(s2 * 10), int(s3 * 10)) if env[t] > 200) / 10
    check('sound_effects: shot = noise (flat spectrum), short; beep = tone', flat(shot, rate) > 20 * flat(beep, rate) and flat(expl, rate) > 5 * flat(beep, rate) and d1 <= 0.6, (flat(shot, rate), flat(expl, rate), flat(beep, rate), d1))
    check('sound_effects: explosion = lower noise, longer', centroid(expl, rate) < centroid(shot, rate) and d2 > d1, (centroid(expl, rate), centroid(shot, rate), d1, d2))
    check('sound_effects: beep = 1 kHz tone', abs(peak_freq(beep, rate) - 1000) < 20, peak_freq(beep, rate))

print('# sound/sid_random')
prg, L = wrap('sid_random', """
        jsr sid_random_init
        ldx #0
-       lda $d41b
        sta buf,x
        ldy #20                 ; a little delay between the values
--      dey
        bne --
        inx
        bne -
        ldx #0
-       jsr random_column
        sta cols,x
        inx
        bne -
        inc done
-       jmp -
done    !byte 0
buf     !fill 256, 0
cols    !fill 256, 0
""", ['sound/sid_random.asm'])
v = Vice(prg, wav=BUILD + '/sid_random.wav', warp=False); v.run_for(2)   # (VICE emulates the SID only with a sound device)
buf = v.mem(L['buf'], L['buf'] + 255); cols = v.mem(L['cols'], L['cols'] + 255)
check('sid_random: $d41b gives many different values', v.mem(L['done'], L['done'])[0] == 1 and len(set(buf)) > 120, len(set(buf)))
check('sid_random: random_column gives 0-39', max(cols) < 40 and len(set(cols)) > 30, (max(cols), len(set(cols))))
v.quit()

print('# sound/drone')
prg, L = snippet('sound/drone.asm')
a, rate = record('drone', prg, 11, keys_at=9)
T = len(a) / rate
body = seg(a, rate, T - 9, T - 2.5)
check('drone: continuous sound', min(rms(seg(a, rate, t, t + 0.5)) for t in np.arange(T - 9, T - 3, 0.5)) > 300, [round(rms(seg(a, rate, t, t + 0.5))) for t in np.arange(T - 9, T - 3, 0.5)])
pf = peak_freq(body, rate, 30, 400)
check('drone: low base tone (55 Hz or its harmonics)', min(abs(pf - 55 * k) for k in (1, 2, 3, 4)) < 3 or abs(pf - 82.4) < 3, pf)
cents = [centroid(seg(a, rate, t, t + 0.25), rate) for t in np.arange(T - 9, T - 3, 0.25)]
check('drone: the filter moves (sound colour changes)', max(cents) > 1.6 * min(cents), [round(c) for c in cents])
check('drone: silence after SPACE', rms(seg(a, rate, T - 1.2, T)) < 30, rms(seg(a, rate, T - 1.2, T)))
report()
