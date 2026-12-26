"""BoB launch thread cards, drawn with the kit's own helpers (build.py).

Use:  python launch.py svg     the two static cards (SVG)
      python launch.py all     + their PNGs (1200 and 2400 wide)
Out:  env BOB_LAUNCH, else <kit>/announce/launch
Needs the same env as build.py (BOB_FONTS, INKSCAPE). The post loops are drawn by loops.py.

Reply 1 · bob-builders-card. Post 3 · bob-shelf-card: each line is from the repo's own description or files,
read 25 Dec 2026: blood-cages/cages/, blood-wasm/playground/README.md, blood-factory/sidecars/mcp-firewall/README.md,
and each repo's GitHub description.
"""
import os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import build as B  # noqa: E402
from build import C, T, SB, SR, MO, mark, drop, pill, width, wrap, svg  # noqa: E402

OUT = os.environ.get('BOB_LAUNCH', os.path.join(B.KIT, 'announce', 'launch'))


# ---------- reply 1: the builders card (1200 x 675) ----------
def builders():
    w, h = 1200, 675
    L = C['line']
    g = [f'<path d="M80 110H250V170H160V505H250V565H80Z" fill="{L}"/>',
         f'<path d="M470 110H300V170H390V505H300V565H470Z" fill="{L}"/>',
         f'<rect x="262" y="276" width="26" height="124" rx="3" fill="{C["bone"]}"/>',   # a text cursor in the slot
         T('caps: [ your idea ]', 26, 275, 630, MO, 'fog', anchor='middle')]
    x = 560
    g += [mark(x, 96, 48 / 512), T('build-on-blood', 24, x + 62, 132, MO, 'fog')]
    p, _ = pill('PRE-ALPHA', w - 64, 102, 'ember', 16, 'end'); g.append(p)
    g += [T('What should we', 74, x, 290, SB, 'bone', -10), T('build next?', 74, x, 376, SB, 'bone', -10),
          T('Open discussions are live in blood-factory.', 30, x, 452, SR, 'fog'),
          T('Show what you are building.', 30, x, 494, SR, 'fog'),
          T('github.com/build-on-blood/', 26, x, 576, MO, 'bone'),
          T('blood-factory/discussions', 26, x, 612, MO, 'bone')]
    return svg(w, h, ''.join(g), bg='char', title='BoB · what should we build next?',
               desc='Invitation to the open discussions in blood-factory.')


# ---------- post 3: the shelf (1200 x 675) ----------
SHELF = [('blood-cages', 'Six zero-capability cages, prompt-guard among them. Callable via C ABI.'),
         ('blood-wasm', 'All six cages in a browser playground. WebAssembly, zero server.'),
         ('blood-factory', 'The MCP firewall sidecar, templates and the binary factory. Discussions open.'),
         ('blood-bench', 'Reproducible, hardware-tagged benchmarks, with receipts.'),
         ('blood-skills', 'A coding-agent skill pack for Blood.'),
         ('awesome-blood', 'A curated list of Blood tools, libraries and resources.')]


def shelf():
    w, h = 1200, 675
    g = [mark(64, 46, 48 / 512), T('build-on-blood', 24, 126, 82, MO, 'fog')]
    p, _ = pill('PRE-ALPHA', w - 64, 52, 'ember', 16, 'end'); g.append(p)
    g.append(T('Live now. Clone it, run it, play with it.', 44, 64, 168, SB, 'bone', -6))
    cw, ch, gap, y0 = (w - 128 - 48) / 3, 188, 24, 204
    for i, (repo, desc) in enumerate(SHELF):
        cx, cy = 64 + (i % 3) * (cw + gap), y0 + (i // 3) * (ch + gap)
        g.append(f'<rect x="{cx:.1f}" y="{cy}" width="{cw:.1f}" height="{ch}" rx="14" fill="{C["surface"]}"/>')
        g.append(drop(cx + 34, cy + 30, 11, 'blood'))          # the Blood accent: one drop per Blood repo name
        assert width(repo, 30, SB, -4) <= cw - 58 - 28, repo
        g.append(T(repo, 30, cx + 58, cy + 62, SB, 'bone', -4))
        assert len(wrap(desc, 22, cw - 56)) <= 3, repo
        for j, line in enumerate(wrap(desc, 22, cw - 56)):
            g.append(T(line, 22, cx + 28, cy + 106 + j * 30, SR, 'fog'))
    g.append(T('github.com/build-on-blood', 24, 64, 638, MO, 'fog'))
    g.append(T('pre-alpha · lab-grade · nothing holds keys yet', 20, w - 64, 636, MO, 'fog', anchor='end'))
    return svg(w, h, ''.join(g), bg='char', title='BoB · the shelf', desc='Six build-on-blood repositories, each with a line from its own description.')


# ---------- output ----------
def write_statics():
    os.makedirs(OUT, exist_ok=True)
    for name, s in (('bob-builders-card', builders()), ('bob-shelf-card', shelf())):
        open(os.path.join(OUT, name + '.svg'), 'w', encoding='utf-8', newline='\n').write(s)


def render_all():
    B.inkscape(['--actions=' + ';'.join(
        f'file-open:{os.path.join(OUT, n)}.svg;export-filename:{os.path.join(OUT, n)}{sfx}.png;export-width:{pw};export-do;file-close'
        for n in ('bob-builders-card', 'bob-shelf-card') for pw, sfx in ((1200, ''), (2400, '-2400')))])


if __name__ == '__main__':
    write_statics()
    if (sys.argv[1] if len(sys.argv) > 1 else 'svg') == 'all':
        render_all()
