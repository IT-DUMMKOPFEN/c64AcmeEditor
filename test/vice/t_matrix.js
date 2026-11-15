// keyboard matrix / joystick tests in the own C64 model (VICE cannot press
// matrix keys from its monitor). Run build_matrix.py first.
const path = require('path'), os = require('os');
const { C64 } = require('../c64.js');
const OUT = process.env.VT_OUT || path.join(os.tmpdir(), 'c64ae_vice_tests');
const ROMS = process.env.C64_ROMS;
const B = require(path.join(OUT, 'build', 'matrix.json'));
let fails = 0;
const check = (n, c, d) => { console.log((c ? '  ok   ' : '  FAIL ') + n + (c ? '' : '  -> ' + JSON.stringify(d))); if (!c) fails++; };
const KEY = { SPACE: '7,4', RETURN: '0,1', Q: '7,6', A: '1,2', Z: '1,4', P: '5,1', W: '1,1', S: '1,5', '1': '7,0', F1: '0,4', F7: '0,3', RUNSTOP: '7,7' };
function boot(prg) { const c = new C64(ROMS); c.boot(); c.loadPrg(prg); c.type('RUN\n'); c.runFrames(30); return c; }

console.log('# input/key_matrix (keyboard matrix)');
{
  const t = B.key_matrix; const c = boot(t.prg);
  const bad = [];
  t.keys.forEach((k, i) => {
    c.keys = new Set([KEY[k]]); c.runFrames(3);
    const res = Array.from(c.ram.slice(t.res, t.res + 12));
    res.forEach((v, j) => { if ((j === i) !== (v !== 0)) bad.push(`${k} pressed: ${t.keys[j]}=${v}`); });
  });
  c.keys = new Set(); c.runFrames(3);
  const none = Array.from(c.ram.slice(t.res, t.res + 12)).every(v => v === 0);
  c.keys = new Set([KEY.SPACE]); c.runFrames(3); const zSpace = (c.ram[t.res + 12] & 2) === 0;
  c.keys = new Set(); c.runFrames(3); const zNone = (c.ram[t.res + 12] & 2) !== 0;
  check('key_matrix: every key of the table is found, and only that key', !bad.length && none, bad.slice(0, 5));
  check('key_matrix: space_pressed sets Z correctly', zSpace && zNone);
}
console.log('# input/joystick (read_joy2 / read_joy1)');
{
  const t = B.joystick; const c = boot(t.prg);
  const r = () => [c.ram[t.r2], c.ram[t.r2 + 1], c.ram[t.r2 + 2], c.ram[t.r1], c.ram[t.r1 + 1]];
  c.joy2 = 4 | 1; c.runFrames(5); const a = r();          // left + up
  c.joy2 = 8 | 2; c.runFrames(5); const b = r();          // right + down
  c.joy2 = 0; c.joy1 = 8; c.runFrames(5); const d = r();  // port 1 right
  c.joy1 = 0; const p0 = c.ram[t.presses2];
  for (let i = 0; i < 3; i++) { c.joy2 = 16; c.runFrames(10); c.joy2 = 0; c.runFrames(10); }
  const p1 = c.ram[t.presses2];
  check('joystick: directions of port 2', JSON.stringify(a.slice(0, 2)) === '[255,255]' && JSON.stringify(b.slice(0, 2)) === '[1,1]', [a, b]);
  check('joystick: port 1', d[3] === 1 && d[4] === 0, d);
  check('joystick: 3 fire presses counted as 3 new presses', p1 - p0 === 3, [p0, p1]);
}
console.log('# input/wait_space');
{
  const t = B.wait_space; const c = boot(t.prg);
  c.runFrames(20); const a = c.ram[t.done];
  c.keys = new Set([KEY.SPACE]); c.runFrames(10); const b = c.ram[t.done];
  c.keys = new Set(); c.runFrames(5); const d = c.ram[t.done];
  check('wait_space: waits, returns only after SPACE is released', a === 0 && b === 0 && d === 1, [a, b, d]);
}
console.log('# sprites/sprite_joystick');
{
  const t = B.sprite_joystick; const c = boot(t.prg);
  const pos = () => [c.ram[t.xpos] | (c.ram[t.xpos + 1] << 8), c.ram[t.ypos]];
  const p0 = pos();
  c.joy2 = 8; c.runFrames(30); const right = pos();
  c.joy2 = 8; c.runFrames(200); const maxr = pos();
  c.joy2 = 4; c.runFrames(300); const maxl = pos();
  c.joy2 = 1; c.runFrames(200); const top = pos();
  c.joy2 = 2; c.runFrames(200); const bottom = pos();
  const col0 = c.vic[0x27] & 15;
  c.joy2 = 16; c.runFrames(10); const col1 = c.vic[0x27] & 15;
  c.runFrames(30); const col2 = c.vic[0x27] & 15;
  c.joy2 = 0; c.runFrames(5); c.joy2 = 16; c.runFrames(5); const col3 = c.vic[0x27] & 15;
  check('sprite_joystick: moves right 2 px per frame', right[0] - p0[0] >= 56 && right[0] - p0[0] <= 62, [p0, right]);
  check('sprite_joystick: stops at the edges (X 24-320, Y 50-229)', maxr[0] >= 318 && maxr[0] <= 320 && maxl[0] >= 24 && maxl[0] <= 26 && top[1] >= 50 && top[1] <= 52 && bottom[1] >= 227 && bottom[1] <= 229, [maxr, maxl, top, bottom]);
  check('sprite_joystick: fire changes the colour once per press', col1 === ((col0 + 1) & 15) && col2 === col1 && col3 === ((col1 + 1) & 15), [col0, col1, col2, col3]);
  check('sprite_joystick: hardware registers follow', (c.vic[0x00] | ((c.vic[0x10] & 1) << 8)) === pos()[0] && c.vic[0x01] === pos()[1]);
  c.joy2 = 0; c.type(' '); c.runFrames(20);
  check('sprite_joystick: SPACE exits (sprite off, READY.)', c.vic[0x15] === 0 && /READY/.test(c.screenText()));
}
for (const name of ['raster_bar', 'vertical_scroller']) {
  console.log('# effects/' + name + ' (exit with SPACE via the keyboard matrix)');
  const t = B[name]; const c = boot(t.prg);
  c.runFrames(100);
  c.keys = new Set([KEY.SPACE]); c.runFrames(20); c.keys = new Set(); c.runFrames(30);
  check(name + ': SPACE returns to BASIC', /READY/.test(c.screenText()) && (c.vic[0x11] & 0x7f) === 0x1b && (c.vic[0x20] & 15) === 14, c.screenText().slice(0, 200));
}
console.log(fails ? `${fails} failed` : 'all ok');
