"""BoB brand kit builder. Draws every SVG master from code; text is outlined from OFL fonts.

Use:  python build.py svg      write all SVG masters into this folder's parent (env BOB_KIT)
      python build.py export   PNG + PDF exports (needs Inkscape: env INKSCAPE, else 'inkscape' on PATH)
      (the animated loops are drawn by loops.py)
Fonts: env BOB_FONTS = a folder holding Manrope-Bold.ttf, Manrope-Regular.ttf, NotoSansMono-Regular.ttf
"""
import json, math, os, subprocess, sys, tempfile
import xml.etree.ElementTree as ET
from xml.sax.saxutils import escape

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from ttfpath import Font, text_path  # noqa: E402

KIT = os.environ.get('BOB_KIT', os.path.join(HERE, '..'))
FONTS = os.environ.get('BOB_FONTS', os.path.join(HERE, 'fonts'))
SB = Font(os.path.join(FONTS, 'Manrope-Bold.ttf'))
SR = Font(os.path.join(FONTS, 'Manrope-Regular.ttf'))
MO = Font(os.path.join(FONTS, 'NotoSansMono-Regular.ttf'))

# ---------- tokens ----------
C = dict(blood='#C8102E', ember='#F0444F', clot='#8E0B20', char='#111114', surface='#1B1B20',
         line='#2E2E35', steel='#6B6B76', fog='#A4A4AE', bone='#F3F1EC')
ROLE = dict(
    blood='Primary: a clear crimson, red enough to name Blood at a glance yet calm, not alarm red. The mark\'s diamond, Blood\'s bar, red fills under Bone text (5.21:1).',
    ember='Blood lifted for dark grounds: thin red type and lines need more light than Blood has (5.07:1 on Char). Never a fill behind text.',
    clot='Blood deepened: the seal\'s disc, pressed states, and small red type on Bone (8.38:1), where Blood would be too light.',
    char='Background. Near-black with a cool cast, so the red reads clean, not muddy.',
    surface='One step up from Char, so panels and badge halves separate from the ground without a border.',
    line='Two steps up from Char: visible as structure (dividers, watermark chevrons), too dim to compete with content. Never text.',
    steel='A neutral grey with Char\'s cool cast, so other languages\' bars sit beside Blood\'s red without competing (3.58:1 as graphics); muted text on Bone (4.66:1).',
    fog='The lightest grey that still reads as secondary: captions and fine print on dark (7.63:1 on Char, 6.94:1 on Surface).',
    bone='Off-white: text on dark (16.70:1) and the light background. Warmer than paper white, so it sits calmly next to red.')


def lum(h):
    c = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    c = [x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in c]
    return .2126 * c[0] + .7152 * c[1] + .0722 * c[2]


def cr(a, b):
    a, b = lum(C[a]), lum(C[b])
    return round((max(a, b) + .05) / (min(a, b) + .05), 2)


PAIRS = [('bone', 'char', 'text'), ('fog', 'char', 'text'), ('ember', 'char', 'text'), ('bone', 'blood', 'text'),
         ('char', 'bone', 'text'), ('steel', 'bone', 'text'), ('clot', 'bone', 'text'), ('blood', 'bone', 'text'),
         ('blood', 'char', 'graphics'), ('steel', 'char', 'graphics'), ('bone', 'surface', 'text'),
         ('fog', 'surface', 'text'), ('bone', 'clot', 'text'), ('ember', 'surface', 'text')]

# ---------- text ----------
def width(s, size, f=SB, track=0):
    return text_path(f, s, size, 0, 0, track)[1]


def T(s, size, x, y, f=SB, fill='bone', track=0, anchor='start', weight=0):
    w = width(s, size, f, track)
    if anchor == 'middle': x -= w / 2
    elif anchor == 'end': x -= w
    d, _ = text_path(f, s, size, x, y, track)
    col = C.get(fill, fill)
    st = f' stroke="{col}" stroke-width="{weight}" stroke-linejoin="round"' if weight else ''
    return f'<path d="{d}" fill="{col}"{st}/>'


def wrap(s, size, maxw, f=SR):
    out, cur = [], ''
    for word in s.split():
        t = (cur + ' ' + word).strip()
        if width(t, size, f) <= maxw: cur = t
        else: out.append(cur); cur = word
    return out + [cur]


# ---------- geometry ----------
R2 = math.sqrt(2)


def drop(cx, top, R, fill):
    cy = top + R * R2; t = R / R2
    return (f'<path d="M{cx:.2f} {top:.2f}L{cx + t:.2f} {cy - t:.2f}A{R:.2f} {R:.2f} 0 1 1 {cx - t:.2f} {cy - t:.2f}Z" '
            f'fill="{C.get(fill, fill)}"/>')


# The mark (v4): two chevrons, < and >, holding a Blood diamond, drawn pfp-first in the 512 box. Edges 35 degrees
# from vertical; stroke 46, measured square to the edge; the chevrons' ends 36 apart; tips at x 72 and 440 (the
# same width as before, so lockups keep their spacing); the diamond a square on its point, half-diagonal 76,
# centred, about one stroke clear of the chevrons.
CH_E, CH_PHI, CH_T, CH_G, CH_D = 184, 35, 46, 36, 76
AVATAR = 1.04  # the mark's scale in bob-avatar, centred
AVATAR_PADDED = 0.78  # the mark's scale in bob-avatar-padded, centred: 56% of the canvas wide, for platforms that crop wide


def chevrons():
    """The two chevron outlines in the 512 box, as path data, and their half-height."""
    p = math.radians(CH_PHI)
    w = CH_T / math.cos(p)
    a = w + CH_G / 2
    b = (CH_E - a) / math.tan(p)
    left = [(256 - a, 256 - b), (256 - a + w, 256 - b), (256 - CH_E + w, 256), (256 - a + w, 256 + b), (256 - a, 256 + b),
            (256 - CH_E, 256)]
    right = [(512 - px, py) for px, py in left]
    path = lambda pts: 'M' + 'L'.join(f'{px:.2f} {py:.2f}' for px, py in pts) + 'Z'
    return path(left), path(right), b


def diamond(cx, cy, d, fill):
    return (f'<path d="M{cx:.2f} {cy - d:.2f}L{cx + d:.2f} {cy:.2f}L{cx:.2f} {cy + d:.2f}L{cx - d:.2f} {cy:.2f}Z" '
            f'fill="{C.get(fill, fill)}"/>')


def mark(x=0, y=0, s=1.0, ink='bone', red='blood'):
    """The < diamond > mark in a 512 box at (x, y), scale s."""
    ink = C.get(ink, ink)
    L, R, _ = chevrons()
    return (f'<g transform="translate({x} {y}) scale({s})"><path d="{L}" fill="{ink}"/><path d="{R}" fill="{ink}"/>'
            f'{diamond(256, 256, CH_D, red)}</g>')


def small_mark(x=0, y=0, s=1.0, red='blood'):
    """The diamond alone (under 24 px): half-diagonal 192."""
    return f'<g transform="translate({x} {y}) scale({s})">{diamond(256, 256, 192, red)}</g>'


def svg(w, h, inner, bg=None, title='', desc=''):
    b = f'<rect width="{w}" height="{h}" fill="{C.get(bg, bg)}"/>' if bg else ''
    t = f'<title>{escape(title)}</title>' if title else ''
    d = f'<desc>{escape(desc)}</desc>' if desc else ''
    out = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img">'
           f'{t}{d}{b}{inner}</svg>\n')
    ET.fromstring(out)  # every SVG the kit writes must be well-formed XML, or the build stops here
    return out


OUT = []  # (relative path, png widths)


def write(rel, w, h, inner, bg=None, title='', desc='', png=()):
    p = os.path.join(KIT, rel)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    open(p, 'w', encoding='utf-8', newline='\n').write(svg(w, h, inner, bg, title, desc))
    OUT.append((rel, list(png), w, h))
    return inner


# ---------- logo ----------
def wordmark(x, y, cap, ink='bone', sub='fog', subline=True):
    """'BoB' with cap height `cap`, top-left at (x, y). Returns (svg, width, height)."""
    size = cap / 0.72
    base = y + cap
    s = T('BoB', size, x, base, SB, ink, track=-10)
    w = width('BoB', size, SB, -10)
    h = cap
    if subline:
        ss = cap * 0.30
        s += T('BUILD ON BLOOD', ss, x + size * 0.035, base + cap * 0.62, SB, sub, track=210)
        w = max(w, width('BUILD ON BLOOD', ss, SB, 210))
        h = cap * 0.62 + ss * 0.72 + cap
    return s, w, h


def lockup_h(x, y, H, dark=True):
    """Horizontal lockup, mark box height H, at (x, y). Returns (svg, width)."""
    ink, sub = ('bone', 'fog') if dark else ('char', 'steel')
    m = mark(x, y, H / 512, ink)
    cap = H * 0.30
    wm, ww, wh = wordmark(x + H * 0.98, y + H / 2 - (cap + cap * 0.62 + cap * 0.3 * 0.72) / 2, cap, ink, sub)
    return m + wm, H * 0.98 + ww


def lockup_v(cx, y, H, dark=True):
    ink, sub = ('bone', 'fog') if dark else ('char', 'steel')
    m = mark(cx - H / 2, y, H / 512, ink)
    cap = H * 0.26
    size, ss = cap / 0.72, cap * 0.30
    base = y + H * 0.92 + cap
    wm = (T('BoB', size, cx - width('BoB', size, SB, -10) / 2, base, SB, ink, track=-10)
          + T('BUILD ON BLOOD', ss, cx - width('BUILD ON BLOOD', ss, SB, 210) / 2, base + cap * 0.62, SB, sub, track=210))
    wh = cap * 0.62 + ss * 0.72 + cap
    return m + wm, H * 0.92 + wh


def build_logo():
    write('logo/bob-mark.svg', 512, 512, mark(0, 0, 1), title='BoB mark',
          desc='Two Bone chevrons, < and >, holding a Blood-red diamond.', png=(512, 128))
    write('logo/bob-mark-on-light.svg', 512, 512, mark(0, 0, 1, 'char'), title='BoB mark, for light backgrounds', png=(512, 128))
    write('logo/bob-mark-small.svg', 512, 512, small_mark(), title='BoB small mark (under 24 px)', png=(64, 32, 16))
    write('logo/bob-avatar.svg', 512, 512, mark(round(256 * (1 - AVATAR), 2), round(256 * (1 - AVATAR), 2), AVATAR), bg='char', title='BoB avatar (org picture, X and Discord profile)', png=(500,))
    write('logo/bob-avatar-padded.svg', 512, 512, mark(round(256 * (1 - AVATAR_PADDED), 2), round(256 * (1 - AVATAR_PADDED), 2), AVATAR_PADDED), bg='char', title='BoB padded avatar (where a platform crops the picture wide, as in link cards)', png=(1600, 500))
    write('logo/bob-app-icon.svg', 512, 512, f'<rect width="512" height="512" rx="112" fill="{C["char"]}"/>' + mark(64, 64, 0.75),
          title='BoB app icon', png=(512, 180))
    for dark in (True, False):
        k = 'dark' if dark else 'light'; bg = 'char' if dark else 'bone'
        s, w = lockup_h(48, 48, 200, dark)
        write(f'logo/bob-lockup-horizontal-{k}.svg', int(w + 96), 296, s, bg=bg, title=f'BoB horizontal lockup, {k}', png=(1200, 600))
        s, h = lockup_v(260, 48, 240, dark)
        write(f'logo/bob-lockup-stacked-{k}.svg', 520, int(h + 96), s, bg=bg, title=f'BoB stacked lockup, {k}', png=(800, 400))
        wm, ww, wh = wordmark(40, 40, 120, 'bone' if dark else 'char', 'fog' if dark else 'steel')
        write(f'logo/bob-wordmark-{k}.svg', int(ww + 80), int(wh + 80), wm, bg=bg, title=f'BoB wordmark, {k}', png=(800,))


# ---------- seal ----------
def arc_text(s, size, cx, cy, r, f, fill, track, top=True):
    """Glyphs set around a circle; top=True reads along the top, False along the bottom (upright)."""
    adv = [width(ch, size, f) + track * size / 1000 for ch in s]
    total = sum(adv) - track * size / 1000
    out, pos = [], -total / 2
    for ch, a in zip(s, adv):
        mid = pos + (a - track * size / 1000) / 2
        th = mid / r
        gw = width(ch, size, f)
        if top:
            x, y = cx + r * math.sin(th), cy - r * math.cos(th); rot = math.degrees(th)
        else:
            x, y = cx + r * math.sin(th), cy + r * math.cos(th); rot = -math.degrees(th)
        if ch != ' ':
            d, _ = text_path(f, ch, size, -gw / 2, 0)
            out.append(f'<path transform="translate({x:.2f} {y:.2f}) rotate({rot:.2f})" d="{d}" fill="{C[fill]}"/>')
        pos += a
    return ''.join(out)


def seal(x=0, y=0, s=1.0):
    cx = cy = 256
    g = [f'<circle cx="{cx}" cy="{cy}" r="244" fill="{C["clot"]}"/>',
         f'<circle cx="{cx}" cy="{cy}" r="238" fill="none" stroke="{C["blood"]}" stroke-width="5"/>',
         f'<circle cx="{cx}" cy="{cy}" r="227" fill="none" stroke="{C["bone"]}" stroke-width="2"/>',
         f'<circle cx="{cx}" cy="{cy}" r="183" fill="none" stroke="{C["blood"]}" stroke-width="6"/>',
         arc_text('SEALED IN BLOOD', 27, cx, cy, 198, SB, 'bone', 150, top=True),
         arc_text('CAPS · LEAKS · MANIFEST', 19, cx, cy, 213, SB, 'bone', 140, top=False)]
    for side in (-1, 1):
        g.append(f'<circle cx="{cx + side * 207}" cy="{cy}" r="5" fill="{C["bone"]}"/>')
    # the mark: bone chevrons, bone diamond, on the dark red disc
    g.append(mark(cx - 256 * 0.6, cy - 256 * 0.6, 0.6, 'bone', 'bone'))
    return f'<g transform="translate({x} {y}) scale({s})">{"".join(g)}</g>'


# The attestation line that sits beside the seal: the tool's name, the date and the three gates. Its wording will
# follow the published attestation format; change ATTEST here (or edit the live-text template) and rebuild.
ATTEST = dict(tool='tool-name', date='YYYY-MM-DD',
              gates='caps honest · leak controls pass · manifest verifies')


def attest(live=False, a=ATTEST):
    W, d = 1200, 200
    x = 40 + d + 40
    l2 = f"{a['date']} · {a['gates']}"
    assert width(a['tool'], 44, SB) <= W - 40 - x and width(l2, 22, MO) <= W - 40 - x, 'attestation line too long'
    g = [seal(40, 40, d / 512)]
    if live:
        g.append(f'<text x="{x}" y="132" font-family="Manrope, sans-serif" font-weight="700" font-size="44" '
                 f'fill="{C["bone"]}">{a["tool"]}</text>')
        g.append(f'<text x="{x}" y="180" font-family="Noto Sans Mono, monospace" font-size="22" '
                 f'fill="{C["fog"]}">{l2}</text>')
    else:
        g.append(T(a['tool'], 44, x, 132, SB, 'bone'))
        g.append(T(l2, 22, x, 180, MO, 'fog'))
    return ''.join(g)


def build_seal():
    write('seal/sealed-in-blood.svg', 512, 512, seal(), title='Sealed in Blood',
          desc='The verification seal: declared capabilities honest, leak controls pass, manifest verified.', png=(1024, 512, 256))
    write('seal/sealed-in-blood-attestation.svg', 1200, 280, attest(), bg='char', title='Sealed in Blood · attestation lockup',
          desc='The seal beside its attestation line: tool name, date and the three gates. Example text; set ATTEST in build.py.',
          png=(1200, 2400))
    write('seal/sealed-in-blood-attestation-template.svg', 1200, 280, attest(live=True), bg='char',
          title='Sealed in Blood · attestation lockup template', desc='Live text: edit the tool name, the date and the gates.')


# ---------- badges ----------
BADGE_N = [0]


def badge(label, value, vbg, vfg, icon=False):
    """Flat 20 px badge. Returns (inner svg, width)."""
    BADGE_N[0] += 1
    sz, pad = 11, 7
    iw = 14 + 4 if icon else 0
    lw = pad + iw + width(label, sz, SB, 40) + pad
    vw = pad + width(value, sz, SB, 40) + pad
    W = math.ceil(lw + vw)
    cid = f'r{BADGE_N[0]}'
    s = [f'<clipPath id="{cid}"><rect width="{W}" height="20" rx="3"/></clipPath><g clip-path="url(#{cid})">',
         f'<rect width="{lw:.2f}" height="20" fill="{C["surface"]}"/>',
         f'<rect x="{lw:.2f}" width="{W - lw:.2f}" height="20" fill="{C[vbg]}"/></g>']
    if icon:
        s.append(f'<g transform="translate({pad} 3)"><circle cx="7" cy="7" r="7" fill="{C["blood"]}"/>'
                 f'{drop(7, 2.2, 3.25, "bone")}</g>')
    s.append(T(label, sz, pad + iw, 14, SB, 'bone', 40))
    s.append(T(value, sz, lw + pad, 14, SB, vfg, 40))
    return ''.join(s), W


def build_badges():
    for name, args, alt in (('written-in-blood', ('written in', 'Blood', 'blood', 'bone'), 'written in Blood'),
                            ('caps-none', ('caps', 'none', 'bone', 'char'), 'caps: none'),
                            ('sealed-in-blood', ('sealed in', 'Blood', 'blood', 'bone', True), 'Sealed in Blood')):
        s, w = badge(*args)
        write(f'badges/{name}.svg', w, 20, s, title=alt, png=(w * 4,))


# ---------- GitHub ----------
REPOS = [('blood-factory', 'Spec-to-verified-Blood binary factory: capability-gated, fuzz-tested, reproducible Blood tools and templates.'),
         ('blood-cages', 'Zero-capability (caps: []) Blood security and policy cages callable via C ABI.'),
         ('blood-bench', 'Reproducible, hardware-tagged cross-language benchmarks for the Blood programming language.'),
         ('blood-skills', 'Open-source coding-agent skill pack for the Blood programming language.'),
         ('blood-wasm', 'WebAssembly target probes, starter templates, and runtime checks for the Blood programming language.'),
         ('awesome-blood', 'Curated list of Blood programming language tools, libraries, cages, benchmarks, and learning resources.')]


def pill(text, x, y, color='ember', size=18, anchor='start'):
    w = width(text, size, SB, 160) + 28
    if anchor == 'end': x -= w
    col = C[color]
    return (f'<rect x="{x:.1f}" y="{y}" width="{w:.1f}" height="{size * 2}" rx="{size}" fill="none" stroke="{col}" stroke-width="2"/>'
            + T(text, size, x + 14, y + size * 1.36, SB, color, 160)), w


def social(repo, desc, live=False):
    W, H = 1280, 640
    g = []
    # watermark: the mark, large, in Line, right side
    g.append(mark(820, 96, 0.94, 'line', 'surface'))
    g.append(mark(72, 64, 64 / 512, 'bone'))
    g.append(T('build-on-blood', 24, 148, 105, MO, 'fog'))
    if live:
        g.append(f'<text x="72" y="300" font-family="Manrope, sans-serif" font-weight="700" font-size="96" fill="{C["bone"]}">repo-name</text>')
        g.append(f'<text x="72" y="370" font-family="Manrope, sans-serif" font-size="34" fill="{C["fog"]}">One-line description of the repository,</text>')
        g.append(f'<text x="72" y="418" font-family="Manrope, sans-serif" font-size="34" fill="{C["fog"]}">at most three lines.</text>')
        g.append(f'<text x="72" y="568" font-family="Noto Sans Mono, monospace" font-size="24" fill="{C["fog"]}">github.com/build-on-blood/repo-name</text>')
    else:
        size = 96
        while width(repo, size, SB, -10) > 760: size -= 4
        g.append(T(repo, size, 72, 300, SB, 'bone', -10))
        for i, line in enumerate(wrap(desc, 34, 740)[:3]):
            g.append(T(line, 34, 72, 370 + 48 * i, SR, 'fog'))
        g.append(T(f'github.com/build-on-blood/{repo}', 24, 72, 568, MO, 'fog'))
    p, _ = pill('PRE-ALPHA', W - 72, 538, 'ember', 18, 'end')
    g.append(p)
    return ''.join(g)


def share_card(head='Build on Blood', sub='The Blood ecosystem, built in the open.', url='github.com/build-on-blood'):
    """The org's link card: social()'s layout and sizes, with the org's headline, subline and URL."""
    W, H = 1280, 640
    g = [mark(820, 96, 0.94, 'line', 'surface'), mark(72, 64, 64 / 512, 'bone'), T('build-on-blood', 24, 148, 105, MO, 'fog')]
    size = 96
    while width(head, size, SB, -10) > 760: size -= 4
    g.append(T(head, size, 72, 300, SB, 'bone', -10))
    for i, line in enumerate(wrap(sub, 34, 740)[:3]):
        g.append(T(line, 34, 72, 370 + 48 * i, SR, 'fog'))
    g.append(T(url, 24, 72, 568, MO, 'fog'))
    p, _ = pill('PRE-ALPHA', W - 72, 538, 'ember', 18, 'end')
    g.append(p)
    return ''.join(g)


def banner(dark=True, repo=None, live=False):
    W, H = 1280, 320
    bg, ink, sub = ('char', 'bone', 'fog') if dark else ('bone', 'char', 'steel')
    s, w = lockup_h(72, 60, 200, dark)
    g = [s]
    x2 = 72 + w + 56
    g.append(f'<rect x="{x2:.0f}" y="96" width="2" height="128" fill="{C["line" if dark else "fog"]}"/>')
    if live:
        g.append(f'<text x="{x2 + 40:.0f}" y="178" font-family="Manrope, sans-serif" font-weight="700" '
                 f'font-size="56" letter-spacing="-0.56" fill="{C[ink]}">repo-name</text>')
    elif repo:
        g.append(T(repo, 56, x2 + 40, 178, SB, ink, -10))
    else:
        g.append(T('Verified tooling for the', 34, x2 + 40, 152, SR, ink))
        g.append(T('Blood programming language', 34, x2 + 40, 198, SR, ink))
    p, _ = pill('PRE-ALPHA', W - 72, 140, 'ember' if dark else 'clot', 16, 'end')
    g.append(p)
    return ''.join(g), bg


def build_github():
    for repo, desc in REPOS:
        write(f'github/social-preview-{repo}.svg', 1280, 640, social(repo, desc), bg='char',
              title=f'{repo} social preview', png=(1280,))
    write('github/social-preview-template.svg', 1280, 640, social('', '', live=True), bg='char',
          title='Social preview template (live text: edit, then export 1280x640 PNG)')
    write('github/bob-share-card.svg', 1280, 640, share_card(), bg='char', title='BoB share card (link card for the org, 1280x640)', png=(1280,))
    for dark in (True, False):
        s, bg = banner(dark)
        write(f'github/readme-banner-{"dark" if dark else "light"}.svg', 1280, 320, s, bg=bg,
              title='BoB README banner', png=(1280, 2560))
    s, bg = banner(True, live=True)
    write('github/readme-banner-template.svg', 1280, 320, s, bg=bg,
          title='README banner template (live text: edit the repo name, then export 1280x320 PNG)')
    s, bg = banner(True, 'blood-bench')
    write('github/readme-banner-repo-example.svg', 1280, 320, s, bg=bg, title='README banner, per-repo example', png=(1280,))


# ---------- social ----------
BENCH = dict(workload='stream_validate_bench', blood=61.467, c=69.073, node=704.287, python=4501.620,
             receipt='results/stream_validate_bench-x86_64-20261225.json')


def ms(key):
    """A median as printed: one decimal under 100 ms, else whole ms (half-up), from BENCH only."""
    v = BENCH[key]
    return f'{v:.1f} ms' if v < 100 else f'{int(v + 0.5):,} ms'


def x_header():
    W, H = 1500, 500
    g = []
    # the whole header is a cage: the mark's two chevrons, 400 tall, in Line
    L, R, b = chevrons()
    k = 400 / (2 * b)
    g.append(f'<path transform="translate({60 - (256 - CH_E) * k:.2f} {250 - 256 * k:.2f}) scale({k:.5f})" d="{L}" fill="{C["line"]}"/>')
    g.append(f'<path transform="translate({W - 60 - (256 + CH_E) * k:.2f} {250 - 256 * k:.2f}) scale({k:.5f})" d="{R}" fill="{C["line"]}"/>')
    s, w = lockup_h(0, 0, 220)
    g.append(f'<g transform="translate({(W - w) / 2 + 40:.0f} 96)">{s}</g>')
    g.append(T('Verified tooling for the Blood programming language', 30, W / 2 + 40, 382, SR, 'fog', anchor='middle'))
    g.append(T('pre-alpha · lab-grade · nothing holds keys yet', 22, W / 2 + 40, 420, MO, 'fog', anchor='middle'))
    return ''.join(g)


def quote_card(live=False):
    W, H = 1200, 675
    g = [mark(64, 52, 64 / 512), T('build-on-blood', 22, 138, 92, MO, 'fog')]
    p, _ = pill('PRE-ALPHA', W - 64, 58, 'ember', 16, 'end'); g.append(p)
    if live:
        g.append(f'<text x="64" y="232" font-family="Manrope, sans-serif" font-size="34" fill="{C["fog"]}">Workload · what the number is</text>')
        g.append(f'<text x="56" y="420" font-family="Manrope, sans-serif" font-weight="700" font-size="200" fill="{C["bone"]}">00.0<tspan fill="{C["fog"]}" font-size="90"> ms</tspan></text>')
        g.append(f'<text x="64" y="500" font-family="Noto Sans Mono, monospace" font-size="30" fill="{C["fog"]}">comparison figures, same receipt</text>')
        g.append(f'<text x="64" y="618" font-family="Noto Sans Mono, monospace" font-size="20" fill="{C["fog"]}">source · evidence class · conditions</text>')
        return ''.join(g)
    g.append(T('Streaming validation · Blood · median', 34, 64, 232, SR, 'fog'))
    num = ms('blood').split()[0]
    g.append(T(num, 210, 56, 424, SB, 'bone', -20))
    nw = width(num, 210, SB, -20)
    g.append(T('ms', 92, 56 + nw + 22, 424, SB, 'fog'))
    g.append(drop(56 + nw + 22 + width('ms', 92, SB) + 72, 300, 44, 'blood'))
    g.append(T(f"C {ms('c')}   ·   Node {ms('node')}   ·   Python {ms('python')}", 30, 64, 500, MO, 'fog'))
    for j, t in enumerate(('github.com/build-on-blood/blood-bench · stream_validate_bench · MEASURED',
                           'median of 9 runs, incl. process start · Intel Xeon, 8 logical CPUs, Linux',
                           'C is a straightforward port, not hand-tuned · one workload, one machine',
                           'not a general language ranking')):
        g.append(T(t, 20, 64, 552 + 28 * j, MO, 'fog'))
    return ''.join(g)


def build_social():
    write('social/x-header.svg', 1500, 500, x_header(), bg='char', title='BoB X header', png=(1500, 3000))
    write('social/quote-card-stream-validate.svg', 1200, 675, quote_card(), bg='char',
          title='Benchmark quote card: stream_validate_bench, Blood median', png=(1200,))
    write('social/quote-card-template.svg', 1200, 675, quote_card(live=True), bg='char',
          title='Benchmark quote card template (live text)')


# ---------- tokens ----------
def build_tokens():
    os.makedirs(os.path.join(KIT, 'tokens'), exist_ok=True)
    tok = {'name': 'BoB brand tokens', 'version': '1.0.0', 'color_space': 'sRGB',
           'colors': {k: {'hex': v, 'role': ROLE[k]} for k, v in C.items()},
           'contrast_wcag21': [{'fg': a, 'bg': b, 'use': u, 'ratio': cr(a, b),
                                'pass': cr(a, b) >= (4.5 if u == 'text' else 3)} for a, b, u in PAIRS],
           'type': {'headline': {'family': 'Manrope', 'weights': [400, 700], 'license': 'OFL-1.1'},
                    'mono': {'family': 'Noto Sans Mono', 'weights': [400], 'license': 'OFL-1.1'}},
           'mark': {'clear_space': 'one chevron end (56/512 of the mark box) on every side, measured from the mark; the mark files already hold it (72/512 at the sides, 99/512 above and below)',
                    'min_size_px': {'mark': 24, 'small_mark': 12, 'lockup_horizontal_width': 280}}}
    assert all(p['pass'] for p in tok['contrast_wcag21']), 'a pairing fails contrast'
    json.dump(tok, open(os.path.join(KIT, 'tokens/bob-tokens.json'), 'w', newline='\n'), indent=2)
    css = ':root {\n' + ''.join(f'  --bob-{k}: {v};\n' for k, v in C.items()) + \
          "  --bob-font-sans: 'Manrope', system-ui, sans-serif;\n  --bob-font-mono: 'Noto Sans Mono', ui-monospace, monospace;\n}\n"
    open(os.path.join(KIT, 'tokens/bob-tokens.css'), 'w', newline='\n').write(css)


# ---------- brand sheet ----------
def nest(x, y, w, h, vw, vh, inner):
    return f'<svg x="{x}" y="{y}" width="{w}" height="{h}" viewBox="0 0 {vw} {vh}">{inner}</svg>'


def build_sheet():
    W, H = 1600, 2260
    g = []
    s, w = lockup_h(80, 72, 220); g.append(s)
    g.append(T('Brand kit · v1.0', 30, W - 80, 150, SR, 'fog', anchor='end'))
    g.append(T('pre-alpha · lab-grade · nothing holds keys yet', 22, W - 80, 190, MO, 'fog', anchor='end'))

    def head(y, t):
        g.append(T(t.upper(), 20, 80, y, SB, 'ember', 220))
        g.append(f'<rect x="80" y="{y + 16}" width="{W - 160}" height="2" fill="{C["line"]}"/>')

    head(380, 'Mark')
    g.append(f'<rect x="80" y="420" width="300" height="300" rx="16" fill="{C["surface"]}"/>' + mark(90, 430, 280 / 512))
    g.append(f'<rect x="410" y="420" width="300" height="300" rx="16" fill="{C["bone"]}"/>' + mark(420, 430, 280 / 512, 'char'))
    g.append(f'<rect x="740" y="420" width="300" height="300" rx="16" fill="{C["surface"]}"/>' + seal(760, 440, 260 / 512))
    g.append(f'<rect x="1070" y="420" width="450" height="300" rx="16" fill="{C["surface"]}"/>')
    for i, px in enumerate((96, 48, 24)):
        g.append(mark(1110 + i * 130, 570 - px / 2, px / 512))
    g.append(small_mark(1110 + 3 * 130 - 20, 570 - 8, 16 / 512))
    g.append(T('96 · 48 · 24 px · small mark under 24', 18, 1095, 690, MO, 'fog'))
    labels = ['On dark', 'On light', 'Seal: earned, not a logo', 'Sizes']
    g.append(T('< > — two code chevrons holding Blood', 20, W - 80, 376, MO, 'fog', anchor='end'))
    for i, (lx, t) in enumerate(zip((80, 410, 740, 1070), labels)):
        g.append(T(t, 20, lx, 756, SR, 'fog'))

    head(830, 'Colour')
    keys = list(C)
    for i, k in enumerate(keys):
        cx = 80 + (i % 5) * 292; cy = 870 + (i // 5) * 230
        g.append(f'<rect x="{cx}" y="{cy}" width="272" height="130" rx="12" fill="{C[k]}" stroke="{C["line"]}" stroke-width="2"/>')
        g.append(T(k.capitalize(), 26, cx, cy + 168, SB, 'bone'))
        g.append(T(C[k], 22, cx, cy + 200, MO, 'fog'))
    for j, t in enumerate(('Red marks Blood:', 'the diamond, Blood\'s bar,', 'the seal. Never', 'decoration or body text.')):
        g.append(T(t, 22, 1248, 1130 + 32 * j, SR, 'bone' if j == 0 else 'fog'))

    head(1350, 'Type')
    g.append(T('Manrope Bold — Build on Blood', 64, 80, 1460, SB, 'bone', -10))
    g.append(T('Manrope Regular — Blood in, Blood out. Verified tooling for the Blood programming language.', 30, 80, 1512, SR, 'fog'))
    g.append(T(f"Noto Sans Mono — caps: []   blood build --release --opt 3   {BENCH['blood']:.3f} ms", 28, 80, 1560, MO, 'bone'))

    head(1640, 'Badges, templates')
    bx = 80
    for args in (('written in', 'Blood', 'blood', 'bone'), ('caps', 'none', 'bone', 'char'), ('sealed in', 'Blood', 'blood', 'bone', True)):
        b, bw = badge(*args)
        g.append(f'<g transform="translate({bx} 1690) scale(2)">{b}</g>'); bx += bw * 2 + 32
    g.append(nest(80, 1770, 560, 280, 1280, 640, f'<rect width="1280" height="640" fill="{C["char"]}"/>' + social(*REPOS[2])))
    g.append(nest(680, 1770, 498, 280, 1200, 675, f'<rect width="1200" height="675" fill="{C["char"]}"/>' + quote_card()))
    g.append(f'<rect x="80" y="1770" width="560" height="280" fill="none" stroke="{C["line"]}" stroke-width="2"/>')
    g.append(f'<rect x="680" y="1770" width="498" height="280" fill="none" stroke="{C["line"]}" stroke-width="2"/>')
    donts = ['No gradients, glow, shadows', 'No drips, splatter, gore', 'Diamond: Blood, or one colour',
             'Never stretch or rotate', 'Seal only after all 3 checks', 'Numbers only from MEASURED']
    g.append(T("DON'T", 20, 1218, 1800, SB, 'ember', 220))
    for i, t in enumerate(donts):
        g.append(T('×  ' + t, 20, 1218, 1844 + i * 36, SR, 'fog'))
    g.append(T('Clear space: one chevron end (56/512 of the mark box) on every side. Minimum: mark 24 px, small mark 12 px, lockup 280 px.',
               20, 80, 2140, SR, 'fog'))
    g.append(T('Fonts: Manrope, Noto Sans Mono — SIL Open Font License 1.1. Numbers: blood-bench, MEASURED.', 20, 80, 2180, SR, 'fog'))
    write('sheet/bob-brand-sheet.svg', W, H, ''.join(g), bg='char', title='BoB brand sheet', png=(1600,))


# ---------- export ----------
def inkscape(args):
    exe = os.environ.get('INKSCAPE', 'inkscape')
    subprocess.run([exe] + args, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def export():
    by_w = {}
    for rel, widths, w, h in OUT:
        for pw in widths:
            by_w.setdefault((pw, rel), None)
    jobs = []
    for (pw, rel) in by_w:
        src = os.path.join(KIT, rel)
        base = os.path.splitext(os.path.basename(rel))[0]
        widths = dict((r, ws) for r, ws, _, _ in OUT)[rel]
        name = base + '.png' if pw == widths[0] else f'{base}-{pw}.png'
        dst = os.path.join(KIT, os.path.dirname(rel), 'png', name)
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        jobs.append(f'file-open:{src};export-filename:{dst};export-width:{pw};export-do;file-close')
    for k in range(0, len(jobs), 12):
        inkscape(['--actions=' + ';'.join(jobs[k:k + 12])])
    inkscape(['--export-type=pdf', '--export-filename=' + os.path.join(KIT, 'sheet/bob-brand-sheet.pdf'),
              os.path.join(KIT, 'sheet/bob-brand-sheet.svg')])


def build_all_svg():
    build_tokens(); build_logo(); build_seal(); build_badges(); build_github(); build_social(); build_sheet()
    json.dump([{'svg': r, 'png_widths': w, 'size': [a, b]} for r, w, a, b in OUT],
              open(os.path.join(tempfile.gettempdir(), 'bob-exports.json'), 'w'), indent=1)  # a listing, outside the kit
    print('svg masters', len(OUT))


if __name__ == '__main__':
    cmd = sys.argv[1] if len(sys.argv) > 1 else 'svg'
    build_all_svg()
    if cmd in ('export', 'all'): export()
