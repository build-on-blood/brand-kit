"""Minimal TrueType outliner: text -> SVG path data, no dependencies.

Reads cmap (format 4 or 12), head, hhea, hmtx, loca, glyf (simple and composite glyphs)
and the legacy 'kern' table if present. GPOS kerning is not applied; use the
`track` argument for letter spacing. Static fonts only: a variable font gives its
default master.
Use: text_path(font, text, size, x, y, track=0) -> (d, advance_width)
"""
import struct


class Font:
    def __init__(self, path):
        self.b = open(path, 'rb').read()
        n = struct.unpack('>H', self.b[4:6])[0]
        self.t = {}
        for i in range(n):
            tag, _, off, ln = struct.unpack('>4sIII', self.b[12 + 16 * i:28 + 16 * i])
            self.t[tag.decode('latin1')] = (off, ln)
        h = self.t['head'][0]
        self.upm = struct.unpack('>H', self.b[h + 18:h + 20])[0]
        self.locfmt = struct.unpack('>h', self.b[h + 50:h + 52])[0]
        hh = self.t['hhea'][0]
        self.asc, self.desc = struct.unpack('>hh', self.b[hh + 4:hh + 8])
        self.nhm = struct.unpack('>H', self.b[hh + 34:hh + 36])[0]
        mp = self.t['maxp'][0]
        self.ng = struct.unpack('>H', self.b[mp + 4:mp + 6])[0]
        self.variable = 'fvar' in self.t
        self._cmap()
        self._kern()

    def _cmap(self):
        c = self.t['cmap'][0]
        n = struct.unpack('>H', self.b[c + 2:c + 4])[0]
        best = None
        for i in range(n):
            pid, eid, off = struct.unpack('>HHI', self.b[c + 4 + 8 * i:c + 12 + 8 * i])
            fmt = struct.unpack('>H', self.b[c + off:c + off + 2])[0]
            if fmt == 12 and (best is None or best[0] != 12):
                best = (12, c + off)
            if fmt == 4 and pid in (0, 3) and (best is None or best[0] != 12):
                best = (4, c + off)
        self.map = {}
        fmt, o = best
        if fmt == 4:
            segx2 = struct.unpack('>H', self.b[o + 6:o + 8])[0]
            seg = segx2 // 2
            ends = struct.unpack('>%dH' % seg, self.b[o + 14:o + 14 + segx2])
            starts = struct.unpack('>%dH' % seg, self.b[o + 16 + segx2:o + 16 + 2 * segx2])
            deltas = struct.unpack('>%dh' % seg, self.b[o + 16 + 2 * segx2:o + 16 + 3 * segx2])
            ro = o + 16 + 3 * segx2
            ranges = struct.unpack('>%dH' % seg, self.b[ro:ro + segx2])
            for s in range(seg):
                for ch in range(starts[s], ends[s] + 1):
                    if ch == 0xFFFF:
                        continue
                    if ranges[s] == 0:
                        g = (ch + deltas[s]) & 0xFFFF
                    else:
                        a = ro + 2 * s + ranges[s] + 2 * (ch - starts[s])
                        g = struct.unpack('>H', self.b[a:a + 2])[0]
                        if g:
                            g = (g + deltas[s]) & 0xFFFF
                    self.map[ch] = g
        else:
            ng = struct.unpack('>I', self.b[o + 12:o + 16])[0]
            for i in range(ng):
                s, e, g = struct.unpack('>III', self.b[o + 16 + 12 * i:o + 28 + 12 * i])
                for ch in range(s, e + 1):
                    self.map[ch] = g + ch - s

    def _kern(self):
        self.kp = {}
        if 'kern' not in self.t:
            return
        k = self.t['kern'][0]
        n = struct.unpack('>H', self.b[k + 2:k + 4])[0]
        o = k + 4
        for _ in range(n):
            ln, cov = struct.unpack('>HH', self.b[o + 2:o + 6])
            if cov >> 8 == 0:
                np_ = struct.unpack('>H', self.b[o + 6:o + 8])[0]
                for i in range(np_):
                    l, r, v = struct.unpack('>HHh', self.b[o + 14 + 6 * i:o + 20 + 6 * i])
                    self.kp[(l, r)] = v
            o += ln

    def adv(self, g):
        h = self.t['hmtx'][0]
        i = min(g, self.nhm - 1)
        return struct.unpack('>H', self.b[h + 4 * i:h + 4 * i + 2])[0]

    def _loc(self, g):
        l = self.t['loca'][0]
        if self.locfmt == 0:
            a, b = struct.unpack('>HH', self.b[l + 2 * g:l + 2 * g + 4])
            return a * 2, b * 2
        return struct.unpack('>II', self.b[l + 4 * g:l + 4 * g + 8])

    def contours(self, g, dx=0, dy=0, depth=0, m=(1, 0, 0, 1)):
        """Contours of glyph g; points mapped by matrix m (a, b, c, d) then offset (dx, dy)."""
        a, e = self._loc(g)
        if a == e:
            return []
        o = self.t['glyf'][0] + a
        nc = struct.unpack('>h', self.b[o:o + 2])[0]
        if nc < 0:  # composite
            out, p = [], o + 10
            f2 = lambda q: struct.unpack('>h', self.b[q:q + 2])[0] / 16384
            more = True
            while more:
                flags, gi = struct.unpack('>HH', self.b[p:p + 4]); p += 4
                if flags & 1:
                    x, y = struct.unpack('>hh', self.b[p:p + 4]); p += 4
                else:
                    x, y = struct.unpack('>bb', self.b[p:p + 2]); p += 2
                if not flags & 2:
                    x = y = 0  # point-matched placement: not supported, place at origin
                ca, cb, cc, cd = 1, 0, 0, 1
                if flags & 8: ca = cd = f2(p); p += 2
                elif flags & 0x40: ca, cd = f2(p), f2(p + 2); p += 4
                elif flags & 0x80: ca, cb, cc, cd = f2(p), f2(p + 2), f2(p + 4), f2(p + 6); p += 8
                # child matrix = parent m * component matrix; offset = parent m * (x, y) + parent offset
                ma, mb, mc, md = m
                nm = (ma * ca + mc * cb, mb * ca + md * cb, ma * cc + mc * cd, mb * cc + md * cd)
                ox, oy = ma * x + mc * y + dx, mb * x + md * y + dy
                out += self.contours(gi, ox, oy, depth + 1, nm)
                more = bool(flags & 0x20)  # another component follows
            return out
        ends = struct.unpack('>%dH' % nc, self.b[o + 10:o + 10 + 2 * nc])
        npts = ends[-1] + 1
        p = o + 10 + 2 * nc
        il = struct.unpack('>H', self.b[p:p + 2])[0]
        p += 2 + il
        flags = []
        while len(flags) < npts:
            f = self.b[p]; p += 1
            flags.append(f)
            if f & 8:
                r = self.b[p]; p += 1
                flags += [f] * r
        xs, ys = [], []
        for arr, short, same in ((xs, 2, 16), (ys, 4, 32)):
            v = 0
            for f in flags:
                if f & short:
                    d = self.b[p]; p += 1
                    v += d if f & same else -d
                elif not f & same:
                    v += struct.unpack('>h', self.b[p:p + 2])[0]; p += 2
                arr.append(v)
        out, s = [], 0
        for e_ in ends:
            ma, mb, mc, md = m
            out.append([(ma * xs[i] + mc * ys[i] + dx, mb * xs[i] + md * ys[i] + dy, flags[i] & 1) for i in range(s, e_ + 1)])
            s = e_ + 1
        return out


def _contour_d(pts, sx, ox, oy):
    # TrueType quadratic contour -> SVG (y flipped). sx = scale.
    P = lambda x, y: (ox + x * sx, oy - y * sx)
    n = len(pts)
    if not n:
        return ''
    # start on an on-curve point (or the midpoint of two offs)
    st = next((i for i in range(n) if pts[i][2]), None)
    if st is None:
        x0 = (pts[0][0] + pts[1][0]) / 2; y0 = (pts[0][1] + pts[1][1]) / 2
        seq = pts + [pts[0]]; start = (x0, y0); seq = pts[1:] + pts[:1]
    else:
        seq = pts[st + 1:] + pts[:st + 1]; start = pts[st][:2]
    f = lambda v: ('%.2f' % v).rstrip('0').rstrip('.')
    d = 'M%s %s' % tuple(map(f, P(*start)))
    ctrl = None
    for x, y, on in seq:
        if on:
            if ctrl:
                d += 'Q%s %s %s %s' % (*map(f, P(*ctrl)), *map(f, P(x, y)))
                ctrl = None
            else:
                d += 'L%s %s' % tuple(map(f, P(x, y)))
        else:
            if ctrl:
                mx, my = (ctrl[0] + x) / 2, (ctrl[1] + y) / 2
                d += 'Q%s %s %s %s' % (*map(f, P(*ctrl)), *map(f, P(mx, my)))
            ctrl = (x, y)
    if ctrl:
        d += 'Q%s %s %s %s' % (*map(f, P(*ctrl)), *map(f, P(*start)))
    return d + 'Z'


def text_path(font, text, size, x=0.0, y=0.0, track=0.0):
    """Path for `text` with baseline at y, starting at x. track in em/1000."""
    sx = size / font.upm
    d, pen, prev = [], 0.0, None
    for ch in text:
        g = font.map.get(ord(ch), 0)
        if prev is not None:
            pen += font.kp.get((prev, g), 0)
        for c in font.contours(g):
            d.append(_contour_d(c, sx, x + pen * sx, y))
        pen += font.adv(g) + track * font.upm / 1000
        prev = g
    width = (pen - track * font.upm / 1000) * sx
    return ''.join(d), width


if __name__ == '__main__':
    import sys
    f = Font(sys.argv[1])
    print('upm', f.upm, 'variable', f.variable, 'glyphs', f.ng, 'kern pairs', len(f.kp))
    d, w = text_path(f, sys.argv[2] if len(sys.argv) > 2 else 'BoB', 100, 0, 0)
    print('width', round(w, 2)); print(d[:300])
