#!/bin/sh
# Runs every snippet (and the intro template) on an emulated C64:
# headless VICE for everything that VICE can check (pictures, raster timing,
# sound recorded as WAV, disk access with a true 1541 emulation), the own
# C64 model for keyboard matrix and joystick tests.
#   VICE_DIR=/path/to/vice-prefix C64_ROMS=/path/to/roms sh test/vice/run_all.sh
cd "$(dirname "$0")" || exit 1
fail=0
for t in t_basics t_irq t_text t_gfx t_spr t_sound t_fx t_maths t_disk t_tpl; do
  echo "=== $t"
  python3 $t.py | tee /tmp/c64ae_vt_$t.log
  grep -q " 0 failed" /tmp/c64ae_vt_$t.log || fail=1
done
echo "=== keyboard matrix / joystick"
python3 build_matrix.py && node t_matrix.js | tee /tmp/c64ae_vt_matrix.log
grep -q "all ok" /tmp/c64ae_vt_matrix.log || fail=1
[ $fail = 0 ] && echo "ALL SNIPPET TESTS PASSED" || echo "SOME SNIPPET TESTS FAILED"
exit $fail
