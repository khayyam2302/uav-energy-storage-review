"""Generate every figure of the paper from the model and the screening log.

Output: ../paper/figures/<name>.pdf (vector, fonts embedded) and a 300 dpi PNG
preview. Each figure is drawn at its final printed size (full text width of
the elsarticle preprint layout, 6.46 in), so the LaTeX source includes it
without scaling and the font sizes below are the printed sizes.
"""
import os
import sys
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.patches import FancyBboxPatch, Circle, Rectangle, Ellipse, Polygon, FancyArrowPatch
from matplotlib.colors import to_rgb
import params as P
import model as M
import topsis as T

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "prisma"))
import prisma_counts  # noqa: E402

OUT = os.path.join(HERE, "..", "paper", "figures")
os.makedirs(OUT, exist_ok=True)

W = 6.46  # full text width of the paper (in)

# ---------------------------------------------------------------------------
# Visual identity. One fixed colour per technology, used in every figure.
# Colour follows the technology, never its rank.
# ---------------------------------------------------------------------------
COL = {"LiPo": "#257de0", "HighNi": "#f47230", "SiAnode": "#00b894",
       "Solar": "#f2a600", "PEMFC": "#ee7fac", "SSLM": "#008a17",
       "LFP": "#6a4ce2", "NaIon": "#ec4647", "LiS": "#8a6d3b", "SC": "#7b8794"}
NAME = {"LiPo": "LiPo", "HighNi": "High-Ni Li-ion", "SiAnode": "Si-anode Li-ion",
        "Solar": "Solar + Si-anode", "PEMFC": "PEMFC hybrid", "SSLM": "Solid-state Li-metal*",
        "LFP": "LFP", "NaIon": "Na-ion", "LiS": "Li-S*", "SC": "Supercapacitor"}
CASECOL = {"A": "#1f3a5f", "B": "#4f6d8f", "C": "#9fb3c8"}   # neutral slate scale for aircraft cases
INK, INK2, MUTED, GRID, PANEL = "#1f2933", "#52606d", "#9aa5b1", "#e4e7eb", "#f5f7fa"

for f in ("Carlito-Regular.ttf", "Carlito-Bold.ttf", "Carlito-Italic.ttf", "Carlito-BoldItalic.ttf"):
    p = os.path.join("/usr/share/fonts/truetype/crosextra", f)
    if os.path.exists(p):
        font_manager.fontManager.addfont(p)

plt.rcParams.update({
    "font.family": ["Carlito", "DejaVu Sans"], "font.size": 8.5, "mathtext.fontset": "custom",
    "mathtext.rm": "Carlito", "mathtext.it": "Carlito:italic", "mathtext.bf": "Carlito:bold",
    "axes.edgecolor": MUTED, "axes.labelcolor": INK, "axes.titlesize": 9, "axes.titleweight": "bold",
    "axes.titlecolor": INK, "axes.labelsize": 8.5, "xtick.color": INK2, "ytick.color": INK2,
    "xtick.labelsize": 8, "ytick.labelsize": 8, "axes.spines.top": False, "axes.spines.right": False,
    "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.6, "axes.axisbelow": True,
    "lines.linewidth": 2.0, "legend.frameon": False, "legend.fontsize": 8,
    "pdf.fonttype": 42, "ps.fonttype": 42, "savefig.dpi": 300,
})


def tint(c, f):
    """Mix colour c with white; f = 1 gives c, f = 0 gives white."""
    r, g, b = to_rgb(c)
    return (1 - f + f * r, 1 - f + f * g, 1 - f + f * b)


def save(fig, name):
    fig.savefig(os.path.join(OUT, name + ".pdf"))
    fig.savefig(os.path.join(OUT, name + ".png"), dpi=300)
    plt.close(fig)


def canvas(h):
    """Full-width drawing canvas in inch coordinates (equal aspect)."""
    fig = plt.figure(figsize=(W, h))
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, W); ax.set_ylim(0, h); ax.set_axis_off()
    return fig, ax


# ---------------------------------------------------------------------------
# Drawing primitives: rounded cards with a soft shadow, arrows and icons.
# ---------------------------------------------------------------------------
def card(ax, x, y, w, h, fc="white", ec=None, r=0.07, lw=0.9, shadow=True, z=2):
    if shadow:
        for d, a in ((0.035, 0.05), (0.022, 0.07)):
            ax.add_patch(FancyBboxPatch((x + d * 0.6, y - d), w, h, boxstyle=f"round,pad=0,rounding_size={r}",
                                        fc="black", ec="none", alpha=a, zorder=z - 0.2))
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle=f"round,pad=0,rounding_size={r}",
                                fc=fc, ec=ec or "none", lw=lw, zorder=z))


def header_card(ax, x, y, w, h, title, color, body=None, fs=8.5, bfs=7.6, hh=0.27, z=2):
    """Card with a coloured title band (PowerPoint 'title + content' look)."""
    card(ax, x, y, w, h, fc="white", ec=tint(color, 0.45), z=z)
    ax.add_patch(FancyBboxPatch((x, y + h - hh), w, hh, boxstyle="round,pad=0,rounding_size=0.07",
                                fc=color, ec="none", zorder=z + 0.1))
    ax.add_patch(Rectangle((x, y + h - hh), w, hh * 0.5, fc=color, ec="none", zorder=z + 0.1))
    ax.text(x + w / 2, y + h - hh / 2, title, ha="center", va="center", fontsize=fs, color="white",
            fontweight="bold", zorder=z + 0.2, linespacing=1.1)
    if body:
        ax.text(x + w / 2, y + (h - hh) / 2, body, ha="center", va="center", fontsize=bfs, color=INK,
                linespacing=1.25, zorder=z + 0.2)


def arrow(ax, x0, y0, x1, y1, color=MUTED, lw=1.4, z=1.5, style="-|>", ms=9, rad=0.0):
    ax.add_patch(FancyArrowPatch((x0, y0), (x1, y1), arrowstyle=style, mutation_scale=ms, color=color, lw=lw,
                                 zorder=z, shrinkA=0, shrinkB=0, connectionstyle=f"arc3,rad={rad}"))


def pill(ax, x, y, text, color, fs=7.5, tc="white", z=4, pad=0.25):
    ax.text(x, y, text, ha="center", va="center", fontsize=fs, color=tc, fontweight="bold", zorder=z,
            bbox=dict(boxstyle=f"round,pad={pad},rounding_size=0.6", fc=color, ec="none"))


def badge(ax, x, y, text, color, r=0.13, fs=8.5, z=5):
    ax.add_patch(Circle((x, y), r, fc=color, ec="white", lw=1.2, zorder=z))
    ax.text(x, y, text, ha="center", va="center", fontsize=fs, color="white", fontweight="bold", zorder=z + 0.1)


# Icons, drawn in inch coordinates around a centre (cx, cy) with size s.
def ic_battery(ax, cx, cy, s, c, z=4):
    w, h = s, 0.56 * s
    ax.add_patch(FancyBboxPatch((cx - w / 2, cy - h / 2), w * 0.9, h, boxstyle=f"round,pad=0,rounding_size={0.1*s}",
                                fc="white", ec=c, lw=1.3, zorder=z))
    ax.add_patch(FancyBboxPatch((cx + w * 0.42, cy - h * 0.18), w * 0.08, h * 0.36, boxstyle=f"round,pad=0,rounding_size={0.02*s}",
                                fc=c, ec="none", zorder=z))
    for i in range(3):
        ax.add_patch(Rectangle((cx - w * 0.38 + i * w * 0.26, cy - h * 0.28), w * 0.2, h * 0.56, fc=c, ec="none", zorder=z + 0.1))


def ic_tank(ax, cx, cy, s, c, z=4):
    w, h = s, 0.5 * s
    ax.add_patch(FancyBboxPatch((cx - w / 2, cy - h / 2), w, h, boxstyle=f"round,pad=0,rounding_size={h/2}",
                                fc=tint(c, 0.3), ec=c, lw=1.3, zorder=z))
    ax.add_patch(Rectangle((cx - w * 0.07, cy + h / 2), w * 0.14, h * 0.25, fc=c, ec="none", zorder=z))


def ic_stack(ax, cx, cy, s, c, z=4):
    n = 5; w = s; h = 0.62 * s
    ax.add_patch(FancyBboxPatch((cx - w / 2, cy - h / 2), w, h, boxstyle=f"round,pad=0,rounding_size={0.08*s}",
                                fc="white", ec=c, lw=1.3, zorder=z))
    for i in range(n):
        x = cx - w * 0.34 + i * w * 0.17
        ax.add_patch(Rectangle((x - w * 0.045, cy - h * 0.32), w * 0.09, h * 0.64, fc=c if i % 2 == 0 else tint(c, 0.45),
                               ec="none", zorder=z + 0.1))


def ic_sun(ax, cx, cy, s, c, z=4):
    r = 0.22 * s
    for k in range(8):
        a = k * np.pi / 4
        ax.plot([cx + 1.45 * r * np.cos(a), cx + 2.0 * r * np.cos(a)], [cy + 1.45 * r * np.sin(a), cy + 2.0 * r * np.sin(a)],
                color=c, lw=1.5, solid_capstyle="round", zorder=z)
    ax.add_patch(Circle((cx, cy), r, fc=c, ec="none", zorder=z))


def ic_pv(ax, cx, cy, s, c, z=4):
    w, h, sk = s, 0.5 * s, 0.16 * s
    pts = [(cx - w / 2 + sk, cy + h / 2), (cx + w / 2, cy + h / 2), (cx + w / 2 - sk, cy - h / 2), (cx - w / 2, cy - h / 2)]
    ax.add_patch(Polygon(pts, closed=True, fc=tint(c, 0.4), ec=c, lw=1.2, zorder=z))
    for t in (1 / 3, 2 / 3):
        x0 = pts[3][0] + t * (pts[2][0] - pts[3][0]); x1 = pts[0][0] + t * (pts[1][0] - pts[0][0])
        ax.plot([x0, x1], [cy - h / 2, cy + h / 2], color=c, lw=0.8, zorder=z + 0.1)
    ax.plot([cx - w / 2 + sk / 2, cx + w / 2 - sk / 2], [cy, cy], color=c, lw=0.8, zorder=z + 0.1)


def ic_supercap(ax, cx, cy, s, c, z=4):
    g = 0.09 * s; h = 0.6 * s
    for sgn in (-1, 1):
        ax.plot([cx + sgn * g, cx + sgn * g], [cy - h / 2, cy + h / 2], color=c, lw=2.6, solid_capstyle="round", zorder=z)
        ax.plot([cx + sgn * g, cx + sgn * 0.45 * s], [cy, cy], color=c, lw=1.3, zorder=z)


def ic_rotor(ax, cx, cy, s, c, z=4):
    for a in (20, 200):
        ax.add_patch(Ellipse((cx + 0.22 * s * np.cos(np.radians(a)), cy + 0.22 * s * np.sin(np.radians(a))), 0.46 * s, 0.14 * s,
                             angle=a, fc=tint(c, 0.45), ec=c, lw=0.9, zorder=z))
    ax.add_patch(Circle((cx, cy), 0.09 * s, fc=c, ec="white", lw=0.8, zorder=z + 0.1))


def ic_chip(ax, cx, cy, s, c, z=4):
    w = 0.5 * s
    for k in (-1, 0, 1):
        o = k * w * 0.28
        ax.plot([cx + o, cx + o], [cy - 0.78 * w, cy + 0.78 * w], color=c, lw=1.0, zorder=z)
        ax.plot([cx - 0.78 * w, cx + 0.78 * w], [cy + o, cy + o], color=c, lw=1.0, zorder=z)
    ax.add_patch(FancyBboxPatch((cx - w / 2, cy - w / 2), w, w, boxstyle=f"round,pad=0,rounding_size={0.08*s}",
                                fc=c, ec="none", zorder=z + 0.1))


def ic_doc(ax, cx, cy, s, c, z=4):
    w, h = 0.62 * s, 0.8 * s
    ax.add_patch(FancyBboxPatch((cx - w / 2, cy - h / 2), w, h, boxstyle=f"round,pad=0,rounding_size={0.06*s}",
                                fc="white", ec=c, lw=1.2, zorder=z))
    for k in range(4):
        ax.plot([cx - w * 0.3, cx + w * (0.3 if k < 3 else 0.05)], [cy + h * 0.25 - k * h * 0.17] * 2, color=c, lw=0.9, zorder=z + 0.1)


def ic_code(ax, cx, cy, s, c, z=4):
    ax.add_patch(FancyBboxPatch((cx - 0.5 * s, cy - 0.36 * s), s, 0.72 * s, boxstyle=f"round,pad=0,rounding_size={0.08*s}",
                                fc=c, ec="none", zorder=z))
    ax.text(cx, cy, "</>", ha="center", va="center", fontsize=6.5, color="white", fontweight="bold", zorder=z + 0.1)


# ---------------------------------------------------------------------------
# Figure 1. The integrated assessment framework (simplified).
# ---------------------------------------------------------------------------
def fig_framework():
    H = 1.75
    fig, ax = canvas(H)
    steps = [
        ("1  Evidence", "Seven evidence tiers\nseparate claims from\nflight data", "#257de0", "Sec. 2-3"),
        ("2  Boundary", "CAAI: cell to installed\nspecific energy", "#00936f", "Sec. 2-3"),
        ("3  Aircraft", "Reference-aircraft model\nwith mass feedback ($\\eta_{\\mathrm{end}}$)", "#d6457f", "Sec. 4-5"),
        ("4  Confidence", "Validation, Monte Carlo,\nsensitivity, TOPSIS", "#6a4ce2", "Sec. 5"),
        ("5  Footprint", "Screening LCA per\nflight hour", "#f47230", "Sec. 6"),
    ]
    n = len(steps); gap = 0.2; x0 = 0.06
    cw = (W - 2 * x0 - (n - 1) * gap) / n
    y0, ch = 0.42, 1.0
    for i, (t, b, c, sec) in enumerate(steps):
        x = x0 + i * (cw + gap)
        header_card(ax, x, y0, cw, ch, t, c, body=b, fs=8.6, bfs=7.6, hh=0.34)
        pill(ax, x + cw / 2, y0 - 0.2, sec, tint(c, 0.18), tc=c, fs=7.2, pad=0.2)
        if i < n - 1:
            arrow(ax, x + cw + 0.03, y0 + ch * 0.45, x + cw + gap - 0.03, y0 + ch * 0.45, color=INK2, lw=1.4, ms=8)
    ax.text(W / 2, H - 0.12, "Question carried through every step: how much of a reported gain reaches the aircraft as flight time?",
            ha="center", va="center", fontsize=8.2, color=INK, fontweight="bold")
    save(fig, "fig01_framework")


# ---------------------------------------------------------------------------
# Figure 2. PRISMA 2020 flow diagram; every count is computed.
# ---------------------------------------------------------------------------
def fig_prisma():
    c = prisma_counts.counts()
    H = 4.6
    fig, ax = canvas(H)
    blue, grey, green = "#257de0", "#7b8794", "#00936f"
    for s, ya, yb in (("Identification", 3.3, 4.25), ("Screening", 1.4, 3.05), ("Included", 0.12, 0.88)):
        ax.add_patch(FancyBboxPatch((0.05, ya), 0.26, yb - ya, boxstyle="round,pad=0,rounding_size=0.08", fc="#3e4c59", ec="none"))
        ax.text(0.18, (ya + yb) / 2, s, rotation=90, ha="center", va="center", color="white", fontsize=8.3, fontweight="bold")

    def bx(x, y, w, h, txt, col, fs=7.6):
        card(ax, x, y, w, h, fc="white", ec=tint(col, 0.55), r=0.06)
        ax.add_patch(FancyBboxPatch((x, y), 0.07, h, boxstyle="round,pad=0,rounding_size=0.035", fc=col, ec="none", zorder=2.2))
        ax.text(x + 0.16, y + h / 2, txt, ha="left", va="center", fontsize=fs, color=INK, linespacing=1.25, zorder=3)

    L, Wl = 0.45, 2.2
    E, We = 2.85, 1.35
    R, Wr = 4.4, 1.98
    ax.text(L + (E + We - L) / 2, 4.43, "Identification via database search (PubMed)", ha="center", fontsize=8.5,
            fontweight="bold", color=blue)
    ax.text(R + Wr / 2, 4.43, "Identification via other routes", ha="center", fontsize=8.5, fontweight="bold", color=grey)
    q = c["db_q"]
    bx(L, 3.3, Wl, 0.95, f"Records identified, searched 6 Dec 2026\nQ1 UAV energy and endurance: {q['Q1']}\n"
                         f"Q2 high-energy cells (reviews): {q['Q2']}\nQ3 battery LCA and recycling: {q['Q3']}\n"
                         f"Total: n = {c['db_identified']}", blue)
    bx(E, 3.53, We, 0.5, f"Duplicates removed\nn = {c['db_duplicates']}", grey)
    bx(L, 2.45, Wl, 0.55, f"Records screened on title and abstract\nn = {c['db_screened']}", blue)
    bx(E, 2.45, We, 0.55, f"Excluded, outside\nscope: n = {c['db_excluded_ta']}", grey)
    bx(L, 1.42, Wl, 0.66, f"Records assessed for eligibility\n(abstract and full metadata)\nn = {c['db_assessed']}", blue)
    bx(E, 1.42, We, 0.66, f"Excluded, no UAV\nsystem evaluated\nn = {c['db_excluded_elig']}", grey)
    bx(R, 3.3, Wr, 0.95, f"Records from other routes:\noriginal manuscript, citation\ntracking, targeted searches: {c['ot_literature']}\n"
                         f"methods and textbooks: {c['ot_methods']}\nmanufacturer releases: {c['ot_industry']}", grey)
    bx(R, 2.45, Wr, 0.55, f"Records checked against an index\nor publisher page: n = {c['ot_identified']}", grey)
    bx(R + 0.5, 1.42, Wr - 0.5, 0.66, f"Excluded, details\ncould not be confirmed\nn = {c['ot_excluded_unverified']}", grey)
    bx(L, 0.12, W - L - 0.1, 0.76, f"Records included and cited in the review: n = {c['total_included']}\n"
                                   f"{c['db_included']} from the database search and {c['ot_included']} from other routes", green, fs=8.3)
    mx = L + Wl / 2
    for y0, y1 in ((3.3, 3.0), (2.45, 2.08), (1.42, 0.88)):
        arrow(ax, mx, y0, mx, y1)
    arrow(ax, R + 1.0, 3.3, R + 1.0, 3.0); arrow(ax, R + 1.25, 2.45, R + 1.25, 2.08)
    arrow(ax, R + 0.25, 2.45, R + 0.25, 0.88)
    arrow(ax, L + Wl, 3.78, E, 3.78); arrow(ax, L + Wl, 2.72, E, 2.72); arrow(ax, L + Wl, 1.75, E, 1.75)
    save(fig, "fig02_prisma")


# ---------------------------------------------------------------------------
# Figure 6. Power architectures.
# ---------------------------------------------------------------------------
def fig_architectures():
    H = 4.35
    fig, ax = canvas(H)
    pw, ph = 3.13, 2.08
    orig = [(0.05, 2.2), (3.28, 2.2), (0.05, 0.05), (3.28, 0.05)]
    titles = ["(a) Battery only", "(b) PEMFC + buffer battery", "(c) Solar PV + battery", "(d) PEMFC + battery + supercapacitor"]
    BAT = COL["SiAnode"]

    def comp(px, py, x, y, label, icon, col, w=1.08, h=0.42):
        card(ax, px + x, py + y, w, h, fc="white", ec=tint(col, 0.6), r=0.06, z=3)
        icon(ax, px + x + 0.2, py + y + h / 2, 0.26, col, z=4)
        ax.text(px + x + 0.39, py + y + h / 2, label, va="center", fontsize=7.4, color=INK, zorder=4, linespacing=1.15)

    BUSX = 1.95
    for (px, py), t in zip(orig, titles):
        card(ax, px, py, pw, ph, fc=PANEL, ec="none", r=0.09, shadow=False, z=1)
        ax.text(px + 0.12, py + ph - 0.17, t, fontsize=8.5, fontweight="bold", color=INK, va="center")
        bx = px + BUSX
        ax.add_patch(FancyBboxPatch((bx - 0.035, py + 0.12), 0.07, ph - 0.52, boxstyle="round,pad=0,rounding_size=0.03",
                                    fc="#3e4c59", ec="none", zorder=3))
        ax.text(bx, py + ph - 0.32, "DC bus", ha="center", fontsize=7, color=INK2)
        comp(px, py, 2.1, 1.0, "Motors\nand ESCs", ic_rotor, "#3e4c59", w=0.96)
        comp(px, py, 2.1, 0.35, "Avionics\nand payload", ic_chip, "#3e4c59", w=0.96)
        arrow(ax, bx + 0.04, py + 1.21, px + 2.1, py + 1.21, color=INK2, lw=1.1, ms=7)
        arrow(ax, bx + 0.04, py + 0.56, px + 2.1, py + 0.56, color=INK2, lw=1.1, ms=7)

    def feed(px, py, y, x0=1.23, label=None):
        arrow(ax, px + x0, py + y, px + BUSX - 0.04, py + y, color=INK2, lw=1.2, ms=7)
        if label:
            ax.text(px + (x0 + BUSX) / 2, py + y + 0.06, label, ha="center", va="bottom", fontsize=6.6, color=INK2)

    px, py = orig[0]
    comp(px, py, 0.15, 0.85, "Battery\npack + BMS", ic_battery, BAT)
    feed(px, py, 1.06)
    ax.text(px + 0.15, py + 0.42, "One source sized for both\nenergy and peak power", fontsize=7.2, color=INK2, va="center")

    px, py = orig[1]
    comp(px, py, 0.15, 1.17, "H$_2$ tank,\n300-350 bar", ic_tank, COL["PEMFC"])
    comp(px, py, 0.15, 0.62, "PEMFC stack\n+ BoP", ic_stack, COL["PEMFC"])
    comp(px, py, 0.15, 0.1, "Buffer\nbattery", ic_battery, BAT)
    arrow(ax, px + 0.36, py + 1.17, px + 0.36, py + 1.04, color=COL["PEMFC"], lw=1.3, ms=6)
    feed(px, py, 0.83, label="DC-DC"); feed(px, py, 0.31)

    px, py = orig[2]
    comp(px, py, 0.15, 1.05, "PV array\n+ MPPT", ic_pv, COL["Solar"])
    comp(px, py, 0.15, 0.35, "Battery\npack + BMS", ic_battery, BAT)
    ic_sun(ax, px + 0.55, py + 1.66, 0.28, COL["Solar"])
    feed(px, py, 1.26, label="MPPT"); feed(px, py, 0.56)

    px, py = orig[3]
    comp(px, py, 0.15, 1.17, "H$_2$ tank\n+ PEMFC", ic_stack, COL["PEMFC"])
    comp(px, py, 0.15, 0.62, "Battery", ic_battery, BAT)
    comp(px, py, 0.15, 0.1, "Super-\ncapacitor", ic_supercap, COL["SC"])
    feed(px, py, 1.38, label="base load"); feed(px, py, 0.83, label="mid load"); feed(px, py, 0.31, label="peaks")
    save(fig, "fig06_architectures")


# ---------------------------------------------------------------------------
# Figure 3. Specific energy at three boundaries and CAAI.
# ---------------------------------------------------------------------------
def fig_caai():
    keys = ["LiPo", "HighNi", "SiAnode", "LFP", "NaIon", "LiS", "SSLM"]
    labs = ["LiPo", "High-Ni", "Si-anode", "LFP", "Na-ion", "Li-S\n(proj.)", "Solid-state\n(proj.)"]
    fig, (ax, ax2) = plt.subplots(1, 2, figsize=(W, 3.0), layout="constrained", width_ratios=[2.3, 1.15])
    x = np.arange(len(keys)); wd = 0.26
    levels = [("e_cell", "Cell", 0.35), ("e_pack", "Pack", 0.65), ("e_inst", "Installed", 1.0)]
    for j, k in enumerate(keys):
        b = P.BATTERIES[k]
        for i, (lvl, nm, f) in enumerate(levels):
            ax.bar(j + (i - 1) * wd, b[lvl], wd - 0.03, color=tint(COL[k], f), edgecolor="white", linewidth=0.6)
        caai = 1 - b["e_inst"] / b["e_cell"]
        pill(ax, j, b["e_cell"] + 55, f"{caai:.2f}", COL[k], fs=7.2)
    for lvl, nm, f in levels:
        ax.bar([0], [0], color=tint("#3e4c59", f), label=nm)
    ax.set_xticks(x); ax.set_xticklabels(labs, fontsize=7.6)
    ax.set_ylabel("Specific energy (Wh/kg)")
    ax.set_ylim(0, 720); ax.grid(axis="x", visible=False)
    ax.legend(ncol=3, loc="upper left", fontsize=7.4, title="Bar shade: boundary. Pill: CAAI", title_fontsize=7.4, alignment="left")
    ax.set_title("(a) Specific energy at three boundaries", loc="left", fontsize=8.5)
    # (b) waterfall for one chemistry: where the energy goes
    b = P.BATTERIES["SiAnode"]; c = COL["SiAnode"]
    steps = [("Cell", b["e_cell"], b["e_cell"], 0.35, ""),
             ("Pack", b["e_pack"], b["e_cell"], None, "casing\nBMS\nbusbars"),
             ("Install", b["e_inst"], b["e_pack"], None, "mounts\nwiring\nthermal"),
             ("Installed", b["e_inst"], b["e_inst"], 1.0, "")]
    for i, (nm, lo, hi, f, why) in enumerate(steps):
        if f is not None:
            ax2.bar(i, hi, 0.62, color=tint(c, f))
            ax2.text(i, hi + 8, f"{hi:.0f}", ha="center", va="bottom", fontsize=7.6, color=INK, fontweight="bold")
        else:
            ax2.bar(i, hi - lo, 0.62, bottom=lo, color="white", edgecolor="#ec4647", linewidth=1.1, hatch="////")
            ax2.text(i, hi + 8, f"$-${hi - lo:.0f}", ha="center", va="bottom", fontsize=7.6, color="#c0392b", fontweight="bold")
            ax2.text(i, lo - 10, why, ha="center", va="top", fontsize=6.8, color=INK2, linespacing=1.15)
    ax2.set_xticks(range(4)); ax2.set_xticklabels([s_[0] for s_ in steps], fontsize=7.4)
    ax2.set_ylabel("Wh/kg", fontsize=7.6)
    ax2.set_ylim(0, 380); ax2.grid(axis="x", visible=False)
    ax2.set_title(f"(b) Si-anode losses, CAAI {1 - b['e_inst'] / b['e_cell']:.2f}", loc="left", fontsize=8.5)
    save(fig, "fig03_caai")


# ---------------------------------------------------------------------------
# Figure 4. Mass feedback.
# ---------------------------------------------------------------------------
def fig_mass_feedback():
    fig, axs = plt.subplots(1, 2, figsize=(W, 2.75), layout="constrained")
    fr = np.linspace(0.02, 1.0, 60)
    ends = {}
    for case in "ABC":
        y = [M.eta_endurance(case, "SiAnode", f) for f in fr]
        axs[0].plot(fr * 100, y, color=CASECOL[case], lw=2.2)
        ends[case] = y[-1]
    lab = {"A": "Case A", "B": "Case B", "C": "Case C"}
    ys = sorted(ends.items(), key=lambda kv: kv[1])
    placed = []
    for case, yv in ys:
        yy = yv
        while any(abs(yy - p) < 0.06 for p in placed):
            yy += 0.02
        placed.append(yy)
        axs[0].text(102, yy, lab[case], va="center", fontsize=7.6, color=CASECOL[case], fontweight="bold")
    axs[0].axhline(1, color=MUTED, lw=0.9, ls=(0, (3, 3)))
    axs[0].text(2, 0.97, "Ideal: extra energy costs no extra power", fontsize=7.2, color=INK2, va="top")
    axs[0].set_xlabel("Added battery mass (% of $m_{e,\\max}$)")
    axs[0].set_ylabel("Net Endurance Yield $\\eta_{\\mathrm{end}}$")
    axs[0].set_ylim(0, 1.05); axs[0].set_xlim(0, 118); axs[0].set_xticks([0, 20, 40, 60, 80, 100])
    axs[0].spines["bottom"].set_bounds(0, 100)
    axs[0].set_title("(a) Yield of added Si-anode battery mass", loc="left", fontsize=8.5)
    ea = M.eta_endurance("A", "SiAnode", 0.20)
    axs[0].annotate(f"Case A: +20% battery mass\n= +20% energy, only +{ea*20:.0f}% flight time",
                    (20, ea), xytext=(38, 0.70), fontsize=7.2, color=INK,
                    arrowprops=dict(arrowstyle="-", color=INK2, lw=0.8))
    axs[0].plot(20, ea, "o", color=CASECOL["A"], ms=5, mec="white", mew=1.0, zorder=5)
    c = P.CASES["A"]
    for k in ["LiPo", "SiAnode", "SSLM"]:
        mf = np.linspace(0.05, 0.88, 160)
        m_rest = c["m_af"] + c["m_pl"]
        t = []
        for f in mf:
            m_e = f * m_rest / (1 - f)
            e_use = P.BATTERIES[k]["e_inst"] * m_e * P.ETA_DIST * (1 - P.RESERVE)
            t.append(e_use / M.bus_power("A", m_rest + m_e) * 60)
        t = np.array(t); i = t.argmax()
        axs[1].plot(mf * 100, t, color=COL[k], lw=2.2, label=NAME[k].replace("*", " (proj.)"))
        axs[1].plot(mf[i] * 100, t[i], "o", color=COL[k], ms=6, mec="white", mew=1.4, zorder=5)
        axs[1].annotate(f"{t[i]:.0f} min", (mf[i] * 100, t[i]), xytext=(0, 6), textcoords="offset points",
                        ha="center", va="bottom", fontsize=7.4, color=INK, fontweight="bold")
        opt = mf[i] * 100
    axs[1].axvline(opt, color=MUTED, lw=0.9, ls=(0, (3, 3)), zorder=0)
    axs[1].text(opt + 1.5, 2, f"optimum near {opt:.0f}%", fontsize=7.2, color=INK2, va="bottom")
    axs[1].legend(loc="upper left", fontsize=7.4, handlelength=1.4)
    axs[1].set_xlabel("Battery mass fraction (% of take-off mass)")
    axs[1].set_ylabel("Hover endurance, Case A (min)")
    axs[1].set_ylim(0, axs[1].get_ylim()[1] * 1.15)
    axs[1].set_title("(b) Optimum battery fraction, Case A geometry", loc="left", fontsize=8.5)
    save(fig, "fig04_mass_feedback")


# ---------------------------------------------------------------------------
# Figure 7. Endurance against payload.
# ---------------------------------------------------------------------------
CASE_TITLE = {"A": "Case A: 2 kg multirotor", "B": "Case B: 5 kg fixed-wing", "C": "Case C: 10 kg VTOL"}


def fig_payload():
    fig, axs = plt.subplots(1, 3, figsize=(W, 2.8), layout="constrained")
    for ax, case in zip(axs, "ABC"):
        c = P.CASES[case]
        pl = np.linspace(*c["payload_sweep"], 60)
        sc = 1000 if case == "A" else 1
        for a in M.MAIN:
            if a == "Solar" and not c["wing_area"]:
                continue
            y = [M.endurance(case, a, m_pl=p) for p in pl]
            ax.plot(pl * sc, y, color=COL[a], lw=1.9, ls=(0, (1.5, 1.2)) if a == "SSLM" else "-", label=NAME[a])
        ax.axvline(c["m_pl"] * sc, color=MUTED, lw=0.9, ls=(0, (3, 3)))
        ax.set_title(CASE_TITLE[case], loc="left", fontsize=8.5)
        ax.set_xlabel("Payload (g)" if case == "A" else "Payload (kg)")
        ax.set_ylim(bottom=0)
    axs[0].set_ylabel("Endurance (min)")
    h, l = axs[1].get_legend_handles_labels()
    fig.legend(h, l, loc="outside upper center", ncol=6, fontsize=7.6, handlelength=1.6, columnspacing=1.0)
    save(fig, "fig07_payload")


# ---------------------------------------------------------------------------
# Figure 5. Installed Ragone map.
# ---------------------------------------------------------------------------
def fig_ragone():
    fig, ax = plt.subplots(figsize=(W, 3.5), layout="constrained")
    pts = {k: (v["e_inst"], v["p_inst"], v["tier"]) for k, v in P.BATTERIES.items()}
    pts["SC"] = (P.SUPERCAP["e_inst"], P.SUPERCAP["p_inst"], P.SUPERCAP["tier"])
    tier_mk = {"Flight-tested": "o", "Pack": "s", "Simulation": "D", "Projected": "P"}
    off = {"LiPo": (9, 5, "left"), "HighNi": (0, -16, "center"), "SiAnode": (9, 5, "left"), "LFP": (-10, 6, "right"),
           "NaIon": (-10, -8, "right"), "LiS": (-10, -12, "right"), "SSLM": (10, 3, "left"), "SC": (10, 3, "left")}
    for k, (e, p, tier) in pts.items():
        unc_e = 0.15 if tier == "Projected" else 0.08
        ax.errorbar(e, p, xerr=unc_e * e, yerr=0.25 * p, fmt="none", ecolor=tint(COL[k], 0.6), elinewidth=1.2, zorder=2)
        ax.plot(e, p, tier_mk[tier], color=COL[k], ms=8, mec="white", mew=1.3, zorder=3)
        dx, dy, ha = off[k]
        ax.annotate(NAME[k].replace("*", " (proj.)"), (e, p), xytext=(dx, dy), textcoords="offset points",
                    fontsize=7.6, color=INK, ha=ha, va="center")
    es, ps = [], []
    for case in "BC":
        b = M.pemfc_breakdown(case)
        es.append(b["e_use"] / (1 - P.RESERVE) / P.ETA_DIST / b["m_e"]); ps.append(b["p_fc"] / b["m_e"])
    ax.plot(es, ps, "v", color=COL["PEMFC"], ms=9, mec="white", mew=1.3, zorder=3)
    ax.annotate("PEMFC hybrid, Cases B and C\n(model output, depends on mission)", (max(es), min(ps)), xytext=(10, -2),
                textcoords="offset points", fontsize=7.6, ha="left", va="top", color=INK)
    ax.set_xscale("log"); ax.set_yscale("log")
    ax.set_xlabel("Installed specific energy $e_{\\mathrm{inst}}$ (Wh/kg)")
    ax.set_ylabel("Installed specific power (W/kg)")
    ax.set_xlim(2, 3000); ax.set_ylim(30, 2.5e4)
    used = {v[2] for v in pts.values()}
    for tier, mk in tier_mk.items():
        if tier in used:
            ax.plot([], [], mk, color=INK2, label=tier, ms=6.5, mec="white")
    ax.plot([], [], "v", color=INK2, label="Model output", ms=6.5, mec="white")
    ax.legend(title="Marker: evidence tier", fontsize=7.6, title_fontsize=7.8, loc="upper right", alignment="left")
    save(fig, "fig05_ragone")


# ---------------------------------------------------------------------------
# Figure 8. Monte Carlo uncertainty.
# ---------------------------------------------------------------------------
def fig_uncertainty(mc):
    fig, axs = plt.subplots(1, 3, figsize=(W, 2.95), layout="constrained")
    short = {"LiPo": "LiPo", "HighNi": "High-Ni", "SiAnode": "Si-anode", "Solar": "Solar",
             "PEMFC": "PEMFC", "SSLM": "SS Li-metal*"}
    for ax, case in zip(axs, "ABC"):
        data, labs, cols = [], [], []
        for a in M.MAIN:
            v = mc[case][a]; v = v[np.isfinite(v)]
            if v.size == 0:
                continue
            data.append(v); labs.append(a); cols.append(COL[a])
        pos = np.arange(len(data))
        vp = ax.violinplot(data, positions=pos, orientation="horizontal", widths=0.8, showextrema=False)
        for body, cc in zip(vp["bodies"], cols):
            body.set_facecolor(tint(cc, 0.45)); body.set_edgecolor("none"); body.set_alpha(1)
        for p_, d, cc in zip(pos, data, cols):
            q10, q50, q90 = np.percentile(d, [10, 50, 90])
            ax.plot([q10, q90], [p_, p_], color=cc, lw=2.4, solid_capstyle="round")
            ax.plot(q50, p_, "o", color="white", mec=cc, mew=1.8, ms=5.5, zorder=4)
        ax.set_yticks(pos); ax.set_yticklabels([short[l] for l in labs])
        ax.invert_yaxis(); ax.set_xlim(0, 1.08 * max(np.percentile(d, 99.5) for d in data))
        ax.grid(axis="y", visible=False)
        ax.set_title(CASE_TITLE[case], loc="left", fontsize=8.5)
        ax.set_xlabel("Endurance, 20% reserve kept (min)")
    fig.text(0.995, 0.005, "Shape: density of 5,000 draws (axis cut at the 99.5th percentile). Bar: 10th to 90th percentile. Dot: median. *Projected.",
             ha="right", va="bottom", fontsize=7, color=INK2)
    fig.get_layout_engine().set(h_pad=0.14)
    save(fig, "fig08_uncertainty")


# ---------------------------------------------------------------------------
# Figure 11. TOPSIS ranking and weight robustness.
# ---------------------------------------------------------------------------
def fig_topsis(base):
    fig = plt.figure(figsize=(W, 4.6), layout="constrained")
    gs = fig.add_gridspec(2, 3, height_ratios=[1.9, 1])
    archs = M.ARCHS
    for j, case in enumerate("ABC"):
        ax = fig.add_subplot(gs[0, j])
        r = T.rank_case(base[case])
        y = np.arange(len(archs))
        for yy, a in zip(y, archs):
            if a in r:
                v, rk = r[a]
                ax.barh(yy, v, 0.68, color=COL[a])
                ax.text(v + 0.015, yy, f"{v:.2f}" + ("  first" if rk == 1 else ""), va="center", fontsize=7.2,
                        color=INK, fontweight="bold" if rk == 1 else "normal")
            else:
                ax.text(0.015, yy, "not applicable", va="center", fontsize=7.2, color=MUTED, style="italic")
        ax.set_yticks(y); ax.set_yticklabels([NAME[a] for a in archs] if j == 0 else [], fontsize=7.4)
        if j > 0:
            ax.tick_params(axis="y", length=0)
        ax.invert_yaxis(); ax.set_xlim(0, 0.9); ax.set_xticks([0, 0.2, 0.4, 0.6, 0.8])
        ax.grid(axis="y", visible=False)
        ax.set_title({"A": "(a) Case A, 2 kg multirotor", "B": "(b) Case B, 5 kg fixed-wing", "C": "(c) Case C, 10 kg VTOL"}[case],
                     loc="left", fontsize=8.3)
        ax.set_xlabel("Closeness coefficient $C_i$", fontsize=8)
    ax = fig.add_subplot(gs[1, :])
    for j, case in enumerate("ABC"):
        s = T.weight_sensitivity(base[case])
        left = 0
        for a in archs:
            v = s.get(a, 0)
            if v <= 0:
                continue
            ax.barh(j, v * 100, 0.62, left=left, color=COL[a], edgecolor="white", linewidth=1.5)
            if v >= 0.08:
                ax.text(left + v * 50, j, f"{NAME[a].replace('*', '')} {v*100:.0f}%", ha="center", va="center",
                        fontsize=7.4, color="white", fontweight="bold")
            left += v * 100
        eq = T.rank_case(base[case], np.ones(len(P.TOPSIS_CRITERIA)) / len(P.TOPSIS_CRITERIA))
        best = min(eq, key=lambda a: eq[a][1])
        ax.text(102, j, f"Equal weights: {NAME[best].replace('*', '')} first", va="center", fontsize=7.4, color=INK)

    ax.set_yticks([0, 1, 2]); ax.set_yticklabels(["Case A", "Case B", "Case C"])
    ax.invert_yaxis(); ax.set_xlim(0, 140); ax.set_xticks([0, 25, 50, 75, 100])
    ax.spines["bottom"].set_bounds(0, 100)
    ax.grid(axis="y", visible=False)
    ax.set_xlabel("Share of 2,000 weight draws (each weight varied by $\\pm$30%) in which the option ranks first (%)", fontsize=8)
    ax.set_title("(d) Robustness of the first rank to the criterion weights", loc="left", fontsize=8.3)
    save(fig, "fig11_topsis")


# ---------------------------------------------------------------------------
# Figure 10. Break-even map.
# ---------------------------------------------------------------------------
def fig_sensitivity():
    e = np.linspace(100, 500, 81)
    pl = np.linspace(0.2, 1.6, 71)
    Z = np.array([[M.battery_endurance("B", "SiAnode", m_pl=p, ov={"e_inst": ee}) for ee in e] for p in pl])
    pem = np.array([M.endurance("B", "PEMFC", m_pl=p) for p in pl])
    fig, ax = plt.subplots(figsize=(W, 3.3), layout="constrained")
    cs = ax.contourf(e, pl, Z, levels=np.arange(0, 560, 40), cmap="Blues")
    cl = ax.contour(e, pl, Z, levels=np.arange(80, 560, 80), colors="white", linewidths=0.7)
    ax.clabel(cl, fmt="%d min", fontsize=7)
    be = []
    for p, tp in zip(pl, pem):
        row = np.array([M.battery_endurance("B", "SiAnode", m_pl=p, ov={"e_inst": ee}) for ee in e])
        be.append(np.interp(tp, row, e) if row[-1] >= tp else np.nan)
    be = np.array(be)
    ax.plot(be, pl, color=COL["PEMFC"], lw=3.0, solid_capstyle="round")
    pill(ax, 440, 1.52, "Break-even with PEMFC hybrid", COL["PEMFC"], fs=7)
    for k, yp in (("HighNi", 1.52), ("SiAnode", 1.38), ("SSLM", 1.52)):
        xv = P.BATTERIES[k]["e_inst"]
        ax.axvline(xv, color="white", lw=3.2)
        ax.axvline(xv, color=COL[k], lw=1.6, ls=(0, (3, 2)))
        pill(ax, xv, yp, NAME[k].replace("*", " (proj.)"), COL[k], fs=7)
    ax.set_xlabel("Installed specific energy of the battery, $e_{\\mathrm{inst}}$ (Wh/kg)")
    ax.set_ylabel("Payload, Case B (kg)")
    cb = fig.colorbar(cs, ax=ax, pad=0.01); cb.set_label("Battery-only endurance (min)"); cb.outline.set_visible(False)
    ax.grid(False)
    save(fig, "fig10_sensitivity")


# ---------------------------------------------------------------------------
# Figure 13. Roadmap (author projection).
# ---------------------------------------------------------------------------
ROADMAP = [
    ("High-rate LiPo", 2024, 2030, "9", "130-160 Wh/kg installed", "LiPo"),
    ("High-Ni Li-ion packs", 2024, 2031, "8-9", "200-240 Wh/kg installed", "HighNi"),
    ("Si-anode Li-ion (UAV cells)", 2025, 2032, "7-8", "240-350 Wh/kg installed", "SiAnode"),
    ("Solar-assisted fixed-wing", 2024, 2032, "7", "PV meets 15-25% of cruise power", "Solar"),
    ("PEMFC-battery hybrids", 2026, 2034, "6-7", "BoP below 35% of energy mass", "PEMFC"),
    ("Li-S packs", 2029, 2037, "4-5", "300-400 Wh/kg pack", "LiS"),
    ("Solid-state Li-metal packs", 2030, 2039, "3-5", "350-450 Wh/kg pack", "SSLM"),
]


def fig_roadmap():
    fig, ax = plt.subplots(figsize=(W, 3.05), layout="constrained")
    for i, (nm, a, b, trl, tgt, k) in enumerate(ROADMAP):
        ax.add_patch(FancyBboxPatch((a, i - 0.29), b - a, 0.58, boxstyle="round,pad=0,rounding_size=0.29",
                                    fc=tint(COL[k], 0.9), ec="none", mutation_aspect=1 / 3.2, zorder=2))
        ax.text(a + 0.3, i, f"TRL {trl} now", va="center", fontsize=7.4, color="white", fontweight="bold", zorder=3)
        ax.text(b + 0.3, i, tgt, va="center", fontsize=7.6, color=INK)
    ax.set_yticks(range(len(ROADMAP))); ax.set_yticklabels([x[0] for x in ROADMAP])
    ax.set_ylim(len(ROADMAP) - 0.4, -1.0)
    ax.set_xlim(2024, 2047.5); ax.set_xticks(range(2024, 2042, 2))
    ax.spines["bottom"].set_bounds(2024, 2040)
    ax.axvline(2026.92, color=INK2, lw=1.0, ls=(0, (3, 2)), zorder=1)
    ax.text(2027.1, -0.68, "December 2026", fontsize=7.4, color=INK2, va="center")
    pill(ax, 2044.2, -0.68, "AUTHOR PROJECTION", "#3e4c59", fs=7.2)
    ax.set_xlabel("Projected window for routine use on small UAVs (author judgement from the reviewed evidence)")
    ax.grid(axis="y", visible=False)
    save(fig, "fig13_roadmap")


# ---------------------------------------------------------------------------
# Graphical abstract.
# ---------------------------------------------------------------------------
def fig_graphical_abstract(base):
    H = 2.6
    fig, ax = canvas(H)
    pc = prisma_counts.counts()
    header_card(ax, 0.08, 0.30, 1.6, 1.95, "Evidence", "#257de0",
                body=f"{pc['total_included']} verified records\nPubMed search and\nother routes\n\nSeven evidence tiers:\ncell, pack, installed", bfs=8.0)
    header_card(ax, 1.98, 0.30, 1.6, 1.95, "Open model", "#d6457f",
                body="Three reference\naircraft\n\nMonte Carlo, 5,000 draws\nTOPSIS with weight\nrobustness, LCA", bfs=8.0)
    arrow(ax, 1.72, 1.3, 1.94, 1.3, color=MUTED, lw=1.6)
    arrow(ax, 3.62, 1.3, 3.86, 1.3, color=MUTED, lw=1.6)
    ins = fig.add_axes([0.655, 0.2, 0.335, 0.66])
    archs = ["LiPo", "SiAnode", "Solar", "PEMFC"]
    x = np.arange(3); wd = 0.2
    for i, a in enumerate(archs):
        vals = [base[c][a] if np.isfinite(base[c][a]) else 0 for c in "ABC"]
        ins.bar(x + (i - 1.5) * wd, vals, wd - 0.03, color=COL[a], label=NAME[a])
    ins.set_xticks(x); ins.set_xticklabels(["2 kg\nmultirotor", "5 kg\nfixed-wing", "10 kg\nVTOL"], fontsize=7.6)
    ins.set_title("Endurance (min), 20% reserve", loc="left", fontsize=8.5)
    ins.legend(fontsize=7.2, ncol=2, loc="upper left", handlelength=1.0, columnspacing=0.8)
    ins.set_ylim(0, 520)
    ins.grid(axis="x", visible=False)
    save(fig, "graphical_abstract")


# ---------------------------------------------------------------------------
# Figure 9. One-at-a-time sensitivity (tornado).
# ---------------------------------------------------------------------------
def fig_tornado():
    def si(case, ov):
        return M.endurance(case, "SiAnode", ov=ov)

    def ratio(case, ov):
        return M.endurance(case, "PEMFC", ov=ov) / M.endurance(case, "SiAnode", ov=ov)
    panels = [("A", si, "(a) Case A, Si-anode (min)", None),
              ("B", ratio, "(b) Case B, PEMFC / Si-anode", None),
              ("C", ratio, "(c) Case C, PEMFC / Si-anode", None)]
    fig, axs = plt.subplots(1, 3, figsize=(W, 3.0), layout="constrained", sharey=True)
    keys = list(P.OAT_RANGES)
    for ax, (case, fn, title, _) in zip(axs, panels):
        base = fn(case, None)
        res = M.oat(case, fn)
        for i, k in enumerate(keys):
            lo, hi = res[k]
            if abs(hi - lo) < 1e-9:
                ax.text(base, i, "  no effect", ha="left", va="center", fontsize=6.6, color=MUTED, style="italic")
                continue
            for v, col in ((lo, "#9fb3c8"), (hi, "#1f3a5f")):
                ax.barh(i, v - base, 0.6, left=base, color=col)
        ax.axvline(base, color=INK, lw=1.0)
        if fn is ratio:
            ax.axvline(1.0, color=COL["PEMFC"], lw=1.4, ls=(0, (3, 2)))
            ax.text(1.03, len(keys) - 0.45, "parity", fontsize=7, color=COL["PEMFC"], va="center")
            ax.set_xlim(0.8, 3.2)
        ax.set_title(title, loc="left", fontsize=8.2)
        ax.grid(axis="y", visible=False)
    axs[0].set_yticks(range(len(keys)))
    axs[0].set_yticklabels([P.OAT_RANGES[k]["label"] for k in keys], fontsize=7.4)
    axs[0].invert_yaxis()
    from matplotlib.patches import Patch
    fig.legend(handles=[Patch(color="#9fb3c8", label="First value of the range"),
                        Patch(color="#1f3a5f", label="Second value of the range")],
               loc="outside lower center", ncol=2, fontsize=7.4)
    save(fig, "fig09_tornado")


# ---------------------------------------------------------------------------
# Figure 12. Screening LCA: emissions per flight hour against grid intensity.
# ---------------------------------------------------------------------------
def fig_lca(base):
    import make_tables as MT
    g = np.linspace(*P.LCA["grid_sweep"], 60)
    fig, ax = plt.subplots(figsize=(W, 2.9), layout="constrained")
    for k in ["LiPo", "SiAnode", "LFP"]:
        y = [MT.lca_rows(base, grid=gi)[k]["total"] for gi in g]
        ax.plot(g, y, color=COL[k], lw=2.0, label=f"{NAME[k]} (manufacture + charging)")
    lo = [MT.lca_rows(base, grid=gi)["PEMFC"]["use"][0] for gi in g]
    hi = [MT.lca_rows(base, grid=gi)["PEMFC"]["use"][1] for gi in g]
    ax.fill_between(g, lo, hi, color=tint(COL["PEMFC"], 0.45), lw=0, label="PEMFC, grid electrolysis 60-70% (use phase only)")
    ax.axvline(P.LCA["grid_intensity"], color=MUTED, lw=0.9, ls=(0, (3, 3)))
    ax.text(P.LCA["grid_intensity"] + 0.01, 0.37, "base case 0.40", fontsize=7.2, color=INK2)
    ax.set_xlabel("Carbon intensity of the electricity used (kg CO$_2$-eq/kWh)")
    ax.set_ylabel("kg CO$_2$-eq per flight hour, Case B")
    ax.set_xlim(0, 0.92); ax.set_ylim(0, 0.42)
    ax.legend(loc="upper left", fontsize=7.4)
    save(fig, "fig12_lca")


def main():
    base = M.baseline_table()
    mc, inp = M.monte_carlo(return_inputs=True)
    fig_framework(); fig_prisma(); fig_architectures(); fig_caai()
    fig_mass_feedback(); fig_payload(); fig_ragone(); fig_uncertainty(mc)
    fig_topsis(base); fig_sensitivity(); fig_roadmap(); fig_tornado(); fig_lca(base)
    fig_graphical_abstract(base)
    return base, mc, inp


if __name__ == "__main__":
    main()
