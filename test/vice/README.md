# Snippet tests on an emulated C64

Every snippet of the snippet library is used like a user would use it
(inserted into a small test program, or run as it is) and checked on an
emulated C64:

* **VICE (x64sc, headless)** via its remote monitor: screen memory and
  registers, screenshots (pictures pixel by pixel, raster bars, open
  borders, sprite positions, stable raster timing), sound recorded as WAV
  and analysed (tone frequency, noise, silence after exit), disk access with
  a true 1541 emulation (load, save with replace, directory).
* **the own C64 model** (`test/c64.js`) for keyboard matrix and joystick
  tests - the VICE monitor cannot press matrix keys.

Build a headless VICE once (no GUI libraries needed):

```sh
./configure --enable-headlessui --disable-html-docs --disable-pdf-docs \
  --without-alsa --without-pulse --without-oss --without-libcurl \
  --without-evdev --disable-realdevice --disable-hardsid --disable-rs232 \
  --prefix=$HOME/vice && make -j8 && make install
```

(flex, an `xa` command and `dos2unix` must exist for configure; `xa` is not
used when the generated files of the release tarball are kept.)

Run:

```sh
VICE_DIR=$HOME/vice C64_ROMS=$HOME/vice/share/vice/C64 sh test/vice/run_all.sh
```
