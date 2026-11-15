"""Tiny driver for headless VICE (x64sc) via the text remote monitor."""
import os, re, socket, subprocess, time

# VICE_DIR = install prefix of a (headless) VICE build, see README.md
VICE_DIR = os.environ.get('VICE_DIR', '/usr')
X64 = os.path.join(VICE_DIR, 'bin', 'x64sc')
C1541 = os.path.join(VICE_DIR, 'bin', 'c1541')
_port = [6600]


class Vice:
    def __init__(self, prg=None, args=(), wav=None, d64=None, warp=True, joy2=False, log=None):
        _port[0] += 1
        self.port = _port[0]
        cmd = [X64, '-default', '-remotemonitor', '-remotemonitoraddress', f'ip4://127.0.0.1:{self.port}',
               '-VICIIborders', '1']
        if wav:
            cmd += ['-sound', '-sounddev', 'wav', '-soundarg', wav, '-soundrate', '22050', '-sidenginemodel', '256']
        else:
            cmd += ['-sound', '-sounddev', 'dummy']
        if warp:
            cmd += ['-warp']
        if d64:
            cmd += ['-8', d64, '-drive8truedrive']
        cmd += list(args)
        self.prg = prg
        self.log = open(log or os.devnull, 'w')
        self.p = subprocess.Popen(cmd, stdout=self.log, stderr=subprocess.STDOUT, cwd=os.path.dirname(prg) if prg else None)
        for _ in range(1200):
            try:
                self.s = socket.create_connection(('127.0.0.1', self.port), timeout=60)
                break
            except OSError:
                time.sleep(0.05)
        else:
            raise RuntimeError('no monitor')
        self.buf = b''
        if prg:
            self.start_prg(prg)

    def start_prg(self, prg):
        """like LOAD"PRG",8,1 + RUN, but without VICE autostart (its key
        buffer handling disturbs later typing): wait for READY, put the file
        into memory, set the BASIC pointers, type RUN"""
        self.run_for(2.5 if '-warp' in self.p.args else 3)
        data = open(prg, 'rb').read()
        start = data[0] | data[1] << 8
        end = start + len(data) - 2
        body = data[2:]
        for off in range(0, len(body), 64):
            chunk = body[off:off + 64]
            self.cmd(f'> ${start + off:04x} ' + ' '.join(f'{b:02x}' for b in chunk))
        lo, hi = end & 255, end >> 8
        for ptr in (0x2d, 0x2f, 0x31, 0xae):
            self.cmd(f'> ${ptr:04x} {lo:02x} {hi:02x}')
        self.keybuf('run\r')

    def _read_prompt(self, timeout=120):
        self.s.settimeout(timeout)
        while not re.search(rb'\(C:\$[0-9a-f]{4}\) $', self.buf):
            d = self.s.recv(65536)
            if not d:
                raise RuntimeError('connection closed: ' + self.buf.decode(errors='replace')[-300:])
            self.buf += d
        out, self.buf = self.buf.decode(errors='replace'), b''
        return out

    def drain(self):
        self.s.settimeout(0.15)
        try:
            while True:
                d = self.s.recv(65536)
                if not d:
                    break
        except (socket.timeout, BlockingIOError):
            pass
        self.buf = b''

    def cmd(self, c, timeout=120):
        self.drain()
        self.s.sendall((c + '\n').encode())
        return self._read_prompt(timeout)

    def enter(self):
        """stop the emulation (enter the monitor)"""
        # (an empty line would repeat the last monitor command, e.g. keybuf)
        self.s.sendall(b'r\n')
        out = self._read_prompt()
        self.drain()
        return out

    def go(self):
        self.s.sendall(b'x\n')

    def run_until(self, addr, timeout=180):
        """set a breakpoint, continue and wait until it is hit"""
        self.cmd(f'break ${addr:04x}')
        self.s.sendall(b'x\n')
        out = self._read_prompt(timeout)
        self.drain()
        self.cmd('del')
        return out

    def run_for(self, seconds):
        """let it run for some wall clock time, then stop"""
        self.s.sendall(b'x\n')
        time.sleep(seconds)
        return self.enter()

    def mem(self, start, end):
        out = self.cmd(f'm ${start:04x} ${end:04x}')
        data = []
        for ln in out.splitlines():
            m = re.match(r'>C:([0-9a-f]{4})\s+((?:[0-9a-f]{2}\s+)+)', ln)
            if m:
                a = int(m.group(1), 16)
                bs = [int(x, 16) for x in m.group(2).split()]
                for i, b in enumerate(bs):
                    if a + i <= end:
                        data.append((a + i, b))
        d = dict(data)
        return bytes(d.get(a, 0) for a in range(start, end + 1))

    def io(self, addr):
        """read an I/O register without side effects"""
        out = self.cmd(f'm $' + format(addr, '04x') + ' $' + format(addr, '04x'))
        m = re.search(r'>C:[0-9a-f]{4}\s+([0-9a-f]{2})', out)
        return int(m.group(1), 16)

    def keybuf(self, text):
        # no quotes (they would be typed too); spaces as \x20
        t = ''.join('\\x0d' if c in '\r\n' else '\\x%02x' % ord(c) if (c in ' "\\' or not 33 <= ord(c) < 127) else c for c in text)
        self.cmd('keybuf ' + t)

    def shot(self, path):
        self.cmd(f'screenshot "{path}" 2')

    def regs(self):
        return self.cmd('r')

    def quit(self):
        try:
            self.s.sendall(b'quit\n')
        except OSError:
            pass
        try:
            self.p.wait(10)
        except subprocess.TimeoutExpired:
            self.p.kill()
