"""BoB speed loops, drawn in real time from the blood-bench receipts.

Use:  python loops.py svg                  the frame SVG masters only
      python loops.py all [name ...]       + the loops as GIF, MP4 and storyboard
      python loops.py preview NAME OUT.png eight frames of one loop on one sheet
Out:  env BOB_ANNOUNCE, else <kit>/announce   (the post loops go in announce/launch)
Needs build.py's env (BOB_FONTS, INKSCAPE, FFMPEG) and Pillow. Frames go to a fresh folder under env BOB_TMP.

Each column is one implementation. Its light fills once per run and drops back when the run ends, so it
cycles once per measured median. One frame is 40 ms of benchmark time: at 25 fps that is real time. A spark
flies off each finished run, and the counter under a column counts finished runs. A scene ends when Python
finishes its one run: the counters stop there, Python's column bursts, and the loop starts again.
"""
import math, os, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import build as B  # noqa: E402
from build import C, T, SB, SR, MO, mark, pill, width, svg, BENCH  # noqa: E402

ANN = os.environ.get('BOB_ANNOUNCE', os.path.join(B.KIT, 'announce'))
FPS = 25
DT = 1000 / FPS                 # benchmark ms per frame: real time
NFIN, DRAIN, LIFE = 25, 6, 14   # hold after Python lands; Python's drain; a spark's life, in frames

# Medians (ms) and parameters copied from the blood-bench receipts of 25 Dec 2026,
# results/<workload>-x86_64-20261225.json. Every printed figure below is derived from these.
RECEIPTS = dict(
    stream_validate_bench=dict(title='stream validation', bytes=4194304, rounds=4, runs=9, c_port=True,
                               ms=dict(blood=61.467, c=69.073, node=704.287, python=4501.620)),
    token_scan_bench=dict(title='token scan', bytes=1048576, rounds=16, runs=9, c_port=True,
                          ms=dict(blood=33.059, c=51.220, node=1124.425, python=2161.533)),
    checksum_bench=dict(title='checksum', bytes=1048576, rounds=16, runs=9, c_port=False,
                        ms=dict(blood=23.715, c=23.428, python=1501.574)),
)
# c_port: blood-bench's README calls the C 'a straightforward port ... not hand-tuned' for this workload
# (it does for stream validation and token scan, not for checksum). Only then does the footer say so.
assert all(RECEIPTS['stream_validate_bench']['ms'][k] == BENCH[k] for k in ('blood', 'c', 'node', 'python'))
NAMES = dict(blood='Blood', c='C', node='Node', python='Python')


def fmt(v):
    """The kit's one rounding rule (build.ms): one decimal under 100 ms, else whole ms, half-up."""
    return f'{v:.1f} ms' if v < 100 else f'{int(v + 0.5):,} ms'


def mix(a, b, t):
    a, b = C.get(a, a), C.get(b, b)
    t = max(0.0, min(1.0, t))
    return '#' + ''.join(f'{round(int(a[i:i + 2], 16) * (1 - t) + int(b[i:i + 2], 16) * t):02X}' for i in (1, 3, 5))


def fit(s, size, f, maxw, floor=10):
    while width(s, size, f) > maxw and size > floor:
        size -= 1
    return size


def rnd(*k):
    """A fixed pseudo-random number in [0, 1) for a spark, so every render is identical."""
    h = 2166136261
    for v in k:
        h = ((h ^ (v & 0xFFFFFFFF)) * 16777619) & 0xFFFFFFFF
    return h / 2 ** 32


def save(path, text):
    with open(path, 'w', encoding='utf-8', newline='\n') as fh:
        fh.write(text)


# ---------- layouts ----------
PORTRAIT = dict(W=1080, H=1350, gif=(864, 1080), mark=(90, 66, 64), bob=(34, 166, 112), pill=(22, 990, 78),
                kick=(24, 196), l1=(42, 256), l2=(66, 340), one_line=False, clock=(28, 398),
                yt=470, yb=1010, pitch=12, seg=8, cw=150, gapx=100,
                cnt=(44, 1074), name=(36, 1124), msl=(26, 1160), foot=(26, (1222, 1256, 1290, 1324)), maxw=940, rise=5.5)
WIDE = dict(W=1200, H=675, gif=(1200, 675), mark=(56, 34, 44), bob=(26, 108, 68), pill=(16, 1144, 40),
            kick=(18, 116), l1=(34, 160), l2=(34, 160), one_line=True, clock=(20, 66),
            yt=212, yb=452, pitch=10, seg=7, cw=120, gapx=110,
            cnt=(30, 496), name=(24, 532), msl=(18, 558), foot=(18, (604, 630, 656)), maxw=1100, rise=3.4)


class Scene:
    def __init__(s, wl):
        s.wl, s.r = wl, RECEIPTS[wl]
        s.keys = [k for k in ('blood', 'c', 'node', 'python') if k in s.r['ms']]
        s.m = s.r['ms']
        s.S = s.m['python']                       # the slowest: its one run sets the scene
        s.NR = math.ceil(s.S / DT)                # race frames: t = f * DT < S for f < NR
        s.n = {k: int(s.S / s.m[k] + 1e-9) for k in s.keys}   # runs finished while Python runs once
        s.N = s.NR + NFIN

    def headline(s):
        if s.wl == 'checksum_bench':
            return 'While Python finishes one run,', f"Blood finishes {s.n['blood']}, C finishes {s.n['c']}."
        return 'While Python finishes one run,', f"Blood finishes {s.n['blood']}."

    def foot(s):
        r = s.r
        return [f"blood-bench · {s.wl} · MEASURED · median of {r['runs']} runs",
                f"same {r['bytes'] / 2 ** 20:g} MB input, {r['rounds']} rounds · identical outputs · real time, incl. process start",
                'one workload, one machine' + (' · C: straightforward port, not hand-tuned' if r['c_port'] else ''),
                'not a general language ranking']

    def states(s):
        """Per frame: clock ms, and per lane p (fill 0..1), prev, count, fired (runs ended this frame), peak."""
        out, peak, prev = [], {k: 0.0 for k in s.keys}, {k: 0.0 for k in s.keys}
        for f in range(s.N):
            t, h = f * DT, f - s.NR
            st = dict(f=f, t=min(t, s.S), fin=h >= 0, h=h, lanes={})
            for k in s.keys:
                m = s.m[k]
                if k == 'python' and h >= 0:
                    p = 1.0 if h < NFIN - DRAIN else max(0.0, 1 - (h - (NFIN - DRAIN) + 1) / DRAIN)
                    fired = 1 if h == 0 else 0
                    cnt = 1
                else:
                    p = (t % m) / m
                    fired = int(t / m + 1e-9) - (int((t - DT) / m + 1e-9) if f else 0)
                    cnt = s.n[k] if h >= 0 else int(t / m + 1e-9)
                peak[k] = max(peak[k] - .06, 1.0 if fired else p)
                st['lanes'][k] = dict(p=p, prev=prev[k], cnt=cnt, fired=fired, peak=peak[k])
                prev[k] = p
            out.append(st)
        return out


def cols(sc, L):
    n = len(sc.keys)
    x0 = (L['W'] - (n * L['cw'] + (n - 1) * L['gapx'])) / 2
    return {k: x0 + i * (L['cw'] + L['gapx']) for i, k in enumerate(sc.keys)}


GLOW = ('<defs><filter id="gl" x="-80%" y="-80%" width="260%" height="260%"><feGaussianBlur stdDeviation="14"/></filter>'
        '<filter id="gs" x="-200%" y="-200%" width="500%" height="500%"><feGaussianBlur stdDeviation="5"/></filter></defs>')


def static(sc, L):
    """What does not move: header, headline, the unlit meters, labels, the fine print."""
    W, xs = L['W'], cols(sc, L)
    mx, my, msz = L['mark']
    g = [GLOW, mark(mx, my, msz / 512), T('BoB', L['bob'][0], L['bob'][1], L['bob'][2], SB, 'bone', -8)]
    g.append(pill('PRE-ALPHA', L['pill'][1], L['pill'][2], 'ember', L['pill'][0], 'end')[0])
    kick = f"{sc.r['title'].upper()} · {sc.r['bytes'] / 2 ** 20:g} MB"
    g.append(T(kick, L['kick'][0], W / 2, L['kick'][1], MO, 'ember', 60, anchor='middle'))
    l1, l2 = sc.headline()
    if L['one_line']:
        size = fit(l1 + ' ' + l2, L['l1'][0], SB, L['maxw'])
        w1, w2 = width(l1 + ' ', size, SR), width(l2, size, SB)
        x = W / 2 - (w1 + w2) / 2
        g += [T(l1 + ' ', size, x, L['l1'][1], SR, 'fog'), T(l2, size, x + w1, L['l1'][1], SB, 'bone', -4)]
    else:
        g.append(T(l1, fit(l1, L['l1'][0], SR, L['maxw']), W / 2, L['l1'][1], SR, 'fog', anchor='middle'))
        g.append(T(l2, fit(l2, L['l2'][0], SB, L['maxw']), W / 2, L['l2'][1], SB, 'bone', -8, anchor='middle'))
    for k, x in xs.items():
        g.append(f'<rect x="{x}" y="{L["yt"]}" width="{L["cw"]}" height="{L["yb"] - L["yt"]}" fill="{C["surface"]}"/>')
        cx = x + L['cw'] / 2
        g.append(T(NAMES[k], L['name'][0], cx, L['name'][1], SB, 'bone', -4, anchor='middle'))
        g.append(T(fmt(sc.m[k]), L['msl'][0], cx, L['msl'][1], MO, 'fog', anchor='middle'))
    lines = sc.foot()
    if len(L['foot'][1]) == 3:
        lines = lines[:2] + [lines[2] + ' · ' + lines[3]]
    size = min(fit(s, L['foot'][0], SR, L['maxw']) for s in lines)
    g += [T(s, size, W / 2, y, SR, 'fog', anchor='middle') for s, y in zip(lines, L['foot'][1])]
    return ''.join(g)


def mask(sc, L):
    """Char-coloured gaps laid over the meters, so each column reads as a stack of light segments."""
    g, nseg = [], int((L['yb'] - L['yt']) / L['pitch'])
    for k, x in cols(sc, L).items():
        for j in range(nseg):
            y = L['yb'] - j * L['pitch'] - L['pitch']
            g.append(f'<rect x="{x - 1}" y="{y}" width="{L["cw"] + 2}" height="{L["pitch"] - L["seg"]}" fill="{C["char"]}"/>')
    return ''.join(g)


def sparks(sc, L, sts, f):
    """Sparks alive at frame f: one per finished run, rising from the top of its column; Python lands in a burst."""
    xs, glow, core = cols(sc, L), [], []
    for g0 in range(max(0, f - 30), f + 1):
        for i, k in enumerate(sc.keys):
            ln = sts[g0]['lanes'][k]
            if not ln['fired']:
                continue
            burst = k == 'python'
            for q in range(18 if burst else ln['fired']):
                age = f - g0
                life = 24 if burst else LIFE
                if age >= life:
                    continue
                a = rnd(i, g0, q)
                cx = xs[k] + L['cw'] / 2
                if burst:
                    ang = math.radians(-165 + 150 * rnd(q, 7))
                    v = L['rise'] * (1.2 + 1.4 * rnd(q, 11))
                    x = cx + math.cos(ang) * v * age
                    y = L['yt'] + math.sin(ang) * v * age + .18 * age * age
                else:
                    x = cx + (a - .5) * L['cw'] * .8 + (rnd(i, g0, q, 3) - .5) * 1.2 * age
                    y = L['yt'] - 4 - L['rise'] * (.7 + .6 * rnd(i, g0, q, 5)) * age
                fade_ = 1 - age / life
                r = (1.5 + 4.5 * fade_) * L['cw'] / 150
                red = k == 'blood'
                col = mix('bone', 'ember', .35) if red else C['bone'] if burst else C['fog']
                core.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r:.1f}" fill="{col}" opacity="{fade_ * (1 if red or burst else .7):.2f}"/>')
                if red or burst:
                    glow.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r * 2.4:.1f}" fill="{C["blood"] if red else C["bone"]}" '
                                f'opacity="{fade_ * .8:.2f}"/>')
    return f'<g filter="url(#gs)">{"".join(glow)}</g>' + ''.join(core)


def frame(sc, L, sts, f, stat, msk):
    st, xs = sts[f], cols(sc, L)
    nseg = int((L['yb'] - L['yt']) / L['pitch'])
    yb, pitch, cw = L['yb'], L['pitch'], L['cw']
    under, over = [], []
    for k in sc.keys:
        ln, x = st['lanes'][k], xs[k]
        col = 'blood' if k == 'blood' else 'steel'
        dim = .5 if (st['fin'] and k != 'python') else 1.0
        c = round(ln['p'] * nseg)
        cp = round(ln['prev'] * nseg)
        top = yb - c * pitch
        g = []
        # light behind the meter: steady for the fast ones, a flash on every finished run
        base = {'blood': .42, 'c': .14}.get(k, .10)
        flash = .38 if ln['fired'] else 0
        if k == 'python' and st['fin']:
            flash = .7 * max(0.0, 1 - st['h'] / 12)
        gc = C['blood'] if k == 'blood' else C['bone']
        if c:
            g.append(f'<rect x="{x - 8}" y="{top}" width="{cw + 16}" height="{c * pitch}" fill="{gc}" '
                     f'opacity="{base * dim:.2f}" filter="url(#gl)"/>')
        if flash:
            g.append(f'<ellipse cx="{x + cw / 2}" cy="{L["yt"] + 6}" rx="{cw * .75:.0f}" ry="{pitch * 3}" fill="{gc}" '
                     f'opacity="{flash * dim:.2f}" filter="url(#gl)"/>')
        # the ghost of the last frame's height: the swing reads as motion, not a jump
        if cp > c:
            g.append(f'<rect x="{x}" y="{yb - cp * pitch}" width="{cw}" height="{(cp - c) * pitch}" fill="{C[col]}" opacity="{.32 * dim:.2f}"/>')
        if c:
            g.append(f'<rect x="{x}" y="{top}" width="{cw}" height="{c * pitch}" fill="{C[col]}" opacity="{dim}"/>')
            g.append(f'<rect x="{x}" y="{top}" width="{cw}" height="{pitch}" fill="{C["bone"]}" opacity="{.95 * dim:.2f}"/>')
        pk = round(ln['peak'] * nseg)
        if pk > c:  # the peak marker falls slowly, like a level meter's
            g.append(f'<rect x="{x}" y="{yb - pk * pitch}" width="{cw}" height="{pitch}" fill="{C["bone"]}" opacity="{.75 * dim:.2f}"/>')
        under.append(''.join(g))
        cx = x + cw / 2
        over.append(T(f"×{ln['cnt']}", L['cnt'][0], cx, L['cnt'][1], MO, 'bone', anchor='middle', weight=.6))
        if k == 'python' and not st['fin']:
            over.append(T(f"{int(ln['p'] * 100)}%", L['msl'][0], cx, top - pitch, MO, 'fog', anchor='middle'))
    clock = T(f"real time · {st['t'] / 1000:.2f} s", L['clock'][0], L['W'] / 2, L['clock'][1], MO, 'fog', anchor='middle')
    inner = stat + ''.join(under) + msk + sparks(sc, L, sts, f) + ''.join(over) + clock
    return svg(L['W'], L['H'], inner, bg='char', title=f"BoB · {sc.r['title']} in real time")


def fade(a, b, t):
    """Cross-fade two whole SVG frames (same size): b over a at opacity t."""
    k = 'role="img">'
    ia, ib = a[a.index(k) + len(k):a.rindex('</svg>')], b[b.index(k) + len(k):b.rindex('</svg>')]
    return f'{a[:a.index(k) + len(k)]}{ia}<g opacity="{t:.3f}">{ib}</g></svg>\n'


def scene_frames(wl, L):
    sc = Scene(wl)
    sts, stat, msk = sc.states(), static(sc, L), mask(sc, L)
    return sc, [frame(sc, L, sts, f, stat, msk) for f in range(sc.N)]


# ---------- the capability loop (portrait) ----------
# Source: blood-factory sidecars/mcp-firewall/README.md: "It declares only `.Stdio`, so network, filesystem,
# and environment access are rejected at compile time". A probe leaves caps: [] three times and hits the wall.
CAPS_T = [('network', 150, 700, 354), ('files', 930, 790, 726), ('env', 150, 900, 354)]   # label x, y; wall face x
CYC, TRAVEL, TAIL = 32, 14, 20
LBR = 'M300 560H420V614H354V966H420V1020H300Z'
RBR = 'M780 560H660V614H726V966H660V1020H780Z'


def caps_static(L):
    W = L['W']
    mx, my, msz = L['mark']
    g = [GLOW, mark(mx, my, msz / 512), T('BoB', L['bob'][0], L['bob'][1], L['bob'][2], SB, 'bone', -8),
         pill('PRE-ALPHA', L['pill'][1], L['pill'][2], 'ember', L['pill'][0], 'end')[0],
         T('CAPABILITIES · CHECKED AT COMPILE TIME', L['kick'][0], W / 2, L['kick'][1], MO, 'ember', 60, anchor='middle')]
    l1, l2 = 'Declare what a tool may touch.', 'Undeclared access does not compile.'
    g.append(T(l1, fit(l1, L['l1'][0], SR, L['maxw']), W / 2, L['l1'][1], SR, 'fog', anchor='middle'))
    g.append(T(l2, fit(l2, 60, SB, L['maxw']), W / 2, L['l2'][1], SB, 'bone', -8, anchor='middle'))
    lines = ['Undeclared network, filesystem and environment access is rejected at compile time.',
             'Source: blood-factory · sidecars/mcp-firewall/README.md',
             'caps: [] declares none · pre-alpha · lab-grade · nothing holds keys yet']
    size = min(fit(s, 26, SR, L['maxw']) for s in lines)
    g += [T(s, size, W / 2, y, SR, 'fog', anchor='middle') for s, y in zip(lines, (1240, 1276, 1312))]
    return ''.join(g)


def caps_frame(L, f, stat):
    """Frame f of the capability loop: three cycles (probe out, hit, sparks back), then a tail with all three refused."""
    cx, cy = 540, 790
    cyc, j = divmod(f, CYC)
    wall = {'L': 0.0, 'R': 0.0}
    probe, spk, labels = [], [], []
    if cyc < 3:
        name, lx, ly, wx = CAPS_T[cyc]
        if j < TRAVEL:  # out from the edge of the text, speeding up, with a short trail
            sx = cx + (-125 if wx < cx else 125)
            for back in range(5, -1, -1):
                s = max(0.0, (j - back * .8) / TRAVEL) ** 2
                x, y = sx + (wx - sx) * s, cy + (ly - cy) * s
                op = (1 - back / 6) * (1 if back == 0 else .45)
                probe.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{10 - back}" fill="{C["bone"]}" opacity="{op:.2f}"/>')
            probe.insert(0, f'<circle cx="{sx + (wx - sx) * (j / TRAVEL) ** 2:.1f}" cy="{cy + (ly - cy) * (j / TRAVEL) ** 2:.1f}" '
                            f'r="26" fill="{C["bone"]}" opacity=".5" filter="url(#gs)"/>')
        else:            # the hit: the wall lights, the probe bursts into red sparks that fall back inside
            age = j - TRAVEL
            wall['L' if wx < cx else 'R'] = max(0.0, 1 - age / 14)
            away = 1 if wx < cx else -1
            for q in range(10):
                life = 16
                if age >= life:
                    continue
                ang = math.radians(away * 0 + (-70 + 140 * rnd(cyc, q, 1)))
                v = 6 + 7 * rnd(cyc, q, 2)
                x = wx + away * math.cos(ang) * v * age
                y = ly + math.sin(ang) * v * age + .25 * age * age
                fd = 1 - age / life
                spk.append((x, y, (2 + 4 * fd), fd))
    for i, (name, lx, ly, wx) in enumerate(CAPS_T):
        hit = cyc > i or (cyc == i and j >= TRAVEL)
        if hit:
            age = (f - (i * CYC + TRAVEL))
            k = min(1.0, (age + 1) / 4) if cyc == i else 1.0
            labels.append(T(name, 36, lx, ly + 12, MO, 'bone', anchor='middle'))
            w = width(name, 36, MO)
            labels.append(f'<rect x="{lx - w / 2 - 6:.1f}" y="{ly - 1}" width="{(w + 12) * k:.1f}" height="4" fill="{C["ember"]}"/>')
            labels.append(f'<g opacity="{k:.2f}">' + T('rejected at', 22, lx, ly + 50, MO, 'ember', anchor='middle')
                          + T('compile time', 22, lx, ly + 78, MO, 'ember', anchor='middle') + '</g>')
        else:
            labels.append(T(name, 36, lx, ly + 12, MO, 'fog', anchor='middle'))
    g = [stat]
    for side, path in (('L', LBR), ('R', RBR)):
        a = wall[side]
        if a:
            g.append(f'<path d="{path}" fill="{C["blood"]}" opacity="{.9 * a:.2f}" filter="url(#gl)"/>')
        g.append(f'<path d="{path}" fill="{mix("line", "ember", a)}"/>')
    pulse = .18 + .12 * math.sin(f / 116 * 2 * math.pi * 2) if cyc >= 3 else .18
    g.append(f'<ellipse cx="{cx}" cy="{cy}" rx="150" ry="70" fill="{C["blood"]}" opacity="{pulse:.2f}" filter="url(#gl)"/>')
    g.append(T('caps: []', 54, cx, cy + 18, MO, 'bone', anchor='middle', weight=.8))
    g += probe
    if spk:
        g.append('<g filter="url(#gs)">' + ''.join(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r * 2.2:.1f}" fill="{C["blood"]}" '
                                                    f'opacity="{fd * .8:.2f}"/>' for x, y, r, fd in spk) + '</g>')
        g += [f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r:.1f}" fill="{mix("bone", "ember", .35)}" opacity="{fd:.2f}"/>'
              for x, y, r, fd in spk]
    g += labels
    return svg(L['W'], L['H'], ''.join(g), bg='char', title='BoB · capabilities are checked at compile time')


class CapsInfo:
    wl, n = 'caps', {}

    def __init__(s, mid):
        s.NR = 2 * mid   # masters() takes NR // 2 as the mid frame


def caps_loop(L):
    stat = caps_static(L)
    fr = [caps_frame(L, f, stat) for f in range(3 * CYC + TAIL)]
    fr = fr[:-4] + [fade(fr[-5], fr[0], (j + 1) / 5) for j in range(4)]   # the tail crosses back to the start
    s0 = 3 * CYC + 4                         # the file starts in the tail: all three refused on the poster frame
    return fr, [(0, CapsInfo(CYC + TRAVEL + 2))], s0


# ---------- the loops ----------
LOOPS = {   # name: (folder under ANN, layout, workloads in play order)
    'bob-speed-loop': ('launch', PORTRAIT, ['stream_validate_bench']),
    'bob-speed-loop-wide': ('', WIDE, ['stream_validate_bench']),
    'bob-more-receipts': ('launch', PORTRAIT, ['token_scan_bench', 'checksum_bench']),
    'bob-caps-loop': ('launch', PORTRAIT, 'caps'),
}


def loop(name):
    folder, L, wls = LOOPS[name]
    if wls == 'caps':
        fr, marks, s0 = caps_loop(L)
        return fr[s0:] + fr[:s0], L, folder, marks, s0
    frames, marks = [], []
    for wl in wls:
        sc, fr = scene_frames(wl, L)
        if frames:  # cross from the last scene's empty end into this one's start
            last = frames.pop()
            frames += [fade(last, fr[0], (j + 1) / 6) for j in range(5)]
        marks.append((len(frames), sc))
        frames += fr
    # start the file just after the first scene's landing: the poster frame shows the result
    s0 = marks[0][0] + marks[0][1].NR + 2
    return frames[s0:] + frames[:s0], L, folder, marks, s0


def masters(marks, s0, N):
    """The poster frame (file frame 0) and the first scene mid-race, as indices into the rotated file."""
    return (('result', 0), ('race', (marks[0][0] + marks[0][1].NR // 2 - s0) % N))


def fresh_tmp(tag):
    base = os.environ.get('BOB_TMP', tempfile.gettempdir())
    os.makedirs(base, exist_ok=True)
    return tempfile.mkdtemp(prefix=f'bob-{tag}-', dir=base)   # a new folder each run: nothing is removed


def export(paths, W):
    jobs = [f'file-open:{p};export-filename:{p[:-4]}.png;export-width:{W};export-do;file-close' for p in paths]
    for k in range(0, len(jobs), 12):
        B.inkscape(['--actions=' + ';'.join(jobs[k:k + 12])])


def preview(name, out):
    from PIL import Image
    frames, L, folder, marks, s0 = loop(name)
    N, tmp = len(frames), fresh_tmp('prev-' + name)
    picks = [0, 3, 10, round(N * .3), round(N * .45), round(N * .6), round(N * .75), N - 6]
    ps = []
    for k in picks:
        p = os.path.join(tmp, f'p{k:03d}.svg'); save(p, frames[k]); ps.append(p)
    export(ps, L['W'])
    tw = 432 if L['H'] > L['W'] else 600
    th = round(tw * L['H'] / L['W'])
    sheet = Image.new('RGB', (4 * (tw + 10) + 10, 2 * (th + 10) + 10), C['char'])
    for j, p in enumerate(ps):
        sheet.paste(Image.open(p[:-4] + '.png').convert('RGB').resize((tw, th), Image.Resampling.LANCZOS),
                    (10 + (j % 4) * (tw + 10), 10 + (j // 4) * (th + 10)))
    sheet.save(out)
    print('preview', name, 'frames', N, 'picks', picks)


def render(name):
    from PIL import Image
    frames, L, folder, marks, s0 = loop(name)
    out = os.path.join(ANN, folder) if folder else ANN
    os.makedirs(out, exist_ok=True)
    tmp = fresh_tmp(name)
    paths = []
    for i, s in enumerate(frames):
        p = os.path.join(tmp, f'f{i:03d}.svg'); save(p, s); paths.append(p)
    export(paths, L['W'])
    big = [Image.open(p[:-4] + '.png').convert('RGB') for p in paths]
    gw, gh = L['gif']
    small = [f.resize((gw, gh), Image.Resampling.LANCZOS) if (gw, gh) != f.size else f for f in big]
    N = len(small)
    keys = [small[0], small[N // 3], small[(2 * N) // 3], small[N - 8]]
    strip = Image.new('RGB', (gw, gh * len(keys)))
    for j, f in enumerate(keys):
        strip.paste(f, (0, gh * j))
    pal = strip.quantize(colors=128, method=Image.Quantize.MEDIANCUT)
    q = [f.quantize(palette=pal, dither=Image.Dither.NONE) for f in small]
    gif = os.path.join(out, name + '.gif')
    q[0].save(gif, save_all=True, append_images=q[1:], duration=1000 // FPS, loop=0, optimize=True, disposal=1)
    pad = 'pad=iw:ih+mod(ih\\,2):0:0:color=0x111114,'
    subprocess.run([os.environ.get('FFMPEG', 'ffmpeg'), '-y', '-loglevel', 'error', '-framerate', str(FPS),
                    '-i', os.path.join(tmp, 'f%03d.png'), '-vf', f'loop=loop=2:size={N}:start=0,{pad}format=yuv420p',
                    '-c:v', 'libx264', '-crf', '18', '-preset', 'slow', '-movflags', '+faststart',
                    os.path.join(out, name + '.mp4')], check=True)
    picks = [round(i * N / 8) for i in range(8)]   # storyboard: 8 frames in play order
    tw = 432 if L['H'] > L['W'] else 480
    th = round(tw * L['H'] / L['W'])
    sheet = Image.new('RGB', (4 * (tw + 10) + 10, 2 * (th + 10) + 10), C['char'])
    for j, k in enumerate(picks):
        sheet.paste(big[k].resize((tw, th), Image.Resampling.LANCZOS), (10 + (j % 4) * (tw + 10), 10 + (j // 4) * (th + 10)))
    sheet.save(os.path.join(out, name + '-storyboard.png'))
    for nm, k in masters(marks, s0, N):   # two frames kept as SVG design masters
        save(os.path.join(out, f'{name}-frame-{nm}.svg'), frames[k])
    print(name, 'frames', N, 'gif bytes', os.path.getsize(gif), 'counts', [(m[1].wl, m[1].n) for m in marks])


def write_svgs():
    for name in LOOPS:
        frames, L, folder, marks, s0 = loop(name)
        out = os.path.join(ANN, folder) if folder else ANN
        os.makedirs(out, exist_ok=True)
        for nm, k in masters(marks, s0, len(frames)):
            save(os.path.join(out, f'{name}-frame-{nm}.svg'), frames[k])


if __name__ == '__main__':
    cmd = sys.argv[1] if len(sys.argv) > 1 else 'svg'
    if cmd == 'preview':
        preview(sys.argv[2], sys.argv[3])
    elif cmd == 'all':
        for n in (sys.argv[2:] or list(LOOPS)):
            render(n)
    else:
        write_svgs()
