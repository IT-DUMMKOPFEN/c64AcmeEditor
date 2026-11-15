from common import *
import numpy as np, wave
EX = os.path.join(REPO, 'examples')
src = os.path.join(EX, '21_intro_template.asm')
prg = os.path.join(BUILD, 'intro.prg')
r = subprocess.run([ACME, '-f', 'cbm', '-o', prg, '21_intro_template.asm'], cwd=EX, capture_output=True, text=True)
check('intro_template: assembles', r.returncode == 0, r.stdout + r.stderr)
wav = os.path.join(BUILD, 'intro.wav')
v = Vice(prg, wav=wav, warp=False); v.run_for(4)
ims = [shot_img(v, 'intro_0')]
v.run_for(0.3); ims.append(shot_img(v, 'intro_1'))
W, H = ims[0].size
# picture area: many colours; border area below the picture: the scroller
pic = {ims[0].getpixel((x, y)) for x in range(60, 360, 4) for y in range(60, 230, 4)}
low = [[im.getpixel((x, y)) for y in range(255 - Y0, 271 - Y0) for x in range(30, 380)] for im in ims]
check('intro_template: picture shown (bitmap, many colours)', len(pic) >= 6, len(pic))
check('intro_template: scroller visible in the open lower border', len(set(low[0])) >= 2, len(set(low[0])))
check('intro_template: scroller moves', low[0] != low[1])
v.keybuf(' '); v.run_for(1.5)
check('intro_template: SPACE exits to BASIC', any('READY.' in screen_text(v, k) for k in range(3)) and v.mem(0xd015, 0xd015)[0] == 0)
v.quit()
w = wave.open(wav); a = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(float); rate = w.getframerate()
T = len(a) / rate
def rms(x): return float(np.sqrt(np.mean(x * x)))
check('intro_template: music plays', rms(a[int((T - 3) * rate):int((T - 2) * rate)]) > 300, T)
check('intro_template: silence after exit', rms(a[int((T - 0.8) * rate):]) < 30)
report()
