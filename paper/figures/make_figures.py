"""Regenerate the QueryGate preprint figures from figure_data.json.
Usage: python make_figures.py  (writes fig1_pipeline, fig2_catches, fig3_categories as 400-DPI .png, vector .pdf and .svg)"""
import json, os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = json.load(open(os.path.join(HERE, "figure_data.json")))
TEXT, TEXT2, GRID = "#191919", "#666666", "#e5e5e5"
S1, S2, S3, S4 = "#257de0", "#f47230", "#00b894", "#f2a600"   # validated categorical slots 1-4
MISS = "#bdbdbd"
plt.rcParams.update({"pdf.fonttype": 42, "svg.fonttype": "none", "font.family": "serif", "font.serif": ["Liberation Serif", "Times New Roman", "DejaVu Serif"],
                     "font.size": 10, "axes.edgecolor": TEXT2, "axes.labelcolor": TEXT, "xtick.color": TEXT2,
                     "ytick.color": TEXT, "text.color": TEXT})

def save(fig, name):
    for ext in ("png", "pdf", "svg"):
        fig.savefig(os.path.join(HERE, f"{name}.{ext}"), dpi=400, bbox_inches="tight", facecolor="white")
    plt.close(fig)

def box(ax, x, y, w, h, text, fc="#f3f6fb", ec=S1, bold=False):
    ax.add_patch(FancyBboxPatch((x - w / 2, y - h / 2), w, h, boxstyle="round,pad=0.02,rounding_size=0.08",
                                fc=fc, ec=ec, lw=1.2))
    ax.text(x, y, text, ha="center", va="center", fontsize=9, weight="bold" if bold else "normal", wrap=True)

def arrow(ax, x1, y1, x2, y2, label=None, lx=0, ly=0):
    ax.annotate("", xy=(x2, y2), xytext=(x1, y1), arrowprops=dict(arrowstyle="-|>", color=TEXT2, lw=1.1))
    if label:
        ax.text((x1 + x2) / 2 + lx, (y1 + y2) / 2 + ly, label, fontsize=8, color=TEXT2, ha="center", va="center",
                style="italic")

def fig1():
    fig, ax = plt.subplots(figsize=(8.0, 3.4))
    ax.set_xlim(0, 12.4); ax.set_ylim(0.4, 4.7); ax.axis("off")
    top, bot = 3.6, 1.3
    box(ax, 0.95, top, 1.6, 0.85, "Spark SQL\nquery text", fc="white", ec=TEXT2, bold=True)
    box(ax, 3.55, top, 2.0, 0.85, "SQLGlot parse\n(Spark dialect)")
    box(ax, 6.7, top, 2.4, 0.95, "Deterministic rules\n(schema-free, ~0.4 ms)")
    box(ax, 10.6, top, 3.0, 0.95, "LLM model validator\n(+ semantic hazards, v0.4)")
    box(ax, 3.55, bot, 2.4, 1.05, "LLM error interpreter:\ninvalid, explained\nin plain language")
    box(ax, 6.7, bot, 2.4, 0.85, "Invalid\n(no LLM call)", fc="white", ec=TEXT2)
    box(ax, 10.6, bot, 3.0, 1.05, "Verdict: invalid,\nvalid + warning, or valid", fc="white", ec=TEXT2)
    arrow(ax, 1.8, top, 2.5, top)
    arrow(ax, 4.6, top, 5.45, top, "parsed", ly=0.25)
    arrow(ax, 7.95, top, 9.05, top, "no certain\nfailure", ly=0.45)
    ax.text(8.5, top - 0.42, "warnings\npassed on", fontsize=8, color=TEXT2, ha="center", va="center", style="italic")
    arrow(ax, 3.55, top - 0.45, 3.55, bot + 0.45, "parse error", lx=-0.6)
    arrow(ax, 6.7, top - 0.5, 6.7, bot + 0.45, "certain\nfailure", lx=-0.55)
    arrow(ax, 10.6, top - 0.5, 10.6, bot + 0.55, "rule warning wins\nover LLM warning", lx=-0.95)
    save(fig, "fig1_pipeline")

def fig2():
    c = DATA["catches"]; names = list(c["systems"]); cols = [S1, S2, S3, S4]
    fig, ax = plt.subplots(figsize=(7.6, 3.7))
    nsplit, nsys = len(c["n"]), len(names); w = 0.19
    for j, name in enumerate(names):
        vals = c["systems"][name]
        xs = [i + (j - (nsys - 1) / 2) * (w + 0.02) for i in range(nsplit)]
        pct = [100 * v / n for v, n in zip(vals, c["n"])]
        ax.bar(xs, pct, w, color=cols[j], label=name, zorder=3)
        for x, p, v, n in zip(xs, pct, vals, c["n"]):
            ax.text(x, p + 1.5, f"{v}/{n}", ha="center", va="bottom", fontsize=7.5, color=TEXT)
    ax.set_xticks(range(nsplit)); ax.set_xticklabels(c["splits"], fontsize=8.5)
    ax.set_ylabel("Faulty queries flagged (%)"); ax.set_ylim(0, 112)
    ax.yaxis.grid(True, color=GRID, zorder=0); ax.set_axisbelow(True)
    for s in ("top", "right"): ax.spines[s].set_visible(False)
    ax.legend(ncol=4, frameon=False, loc="upper center", bbox_to_anchor=(0.5, 1.13), fontsize=8.5)
    save(fig, "fig2_catches")

def fig3():
    rows = DATA["heldout3_categories"][::-1]
    labels = [r[0] for r in rows]; n = [r[1] for r in rows]; rules = [r[2] for r in rows]
    llm = [r[3] - r[2] for r in rows]; miss = [r[1] - r[3] for r in rows]
    fig, ax = plt.subplots(figsize=(7.2, 4.6))
    y = range(len(rows)); gap = 0.04
    ax.barh(y, rules, 0.62, color=S1, label="Caught by rules", zorder=3)
    # a 2px-style surface gap only between two non-empty segments
    l_left = [r + (gap if r and l else 0) for r, l in zip(rules, llm)]
    m_left = [ll + l + (gap if (r or l) and m else 0) for ll, r, l, m in zip(l_left, rules, llm, miss)]
    ax.barh(y, llm, 0.62, left=l_left, color=S2, label="Caught only by the v0.4 LLM", zorder=3)
    ax.barh(y, miss, 0.62, left=m_left, color=MISS, label="Missed by v0.4", zorder=3)
    for i, (r, l, m) in enumerate(zip(rules, llm, miss)):
        ax.text(r + l + m + 0.12, i, f"{r + l}/{r + l + m}", va="center", fontsize=8, color=TEXT)
    ax.set_yticks(list(y)); ax.set_yticklabels(labels, fontsize=8.5)
    ax.set_xlabel("Faulty queries in category"); ax.set_xlim(0, 3.6); ax.set_xticks([0, 1, 2, 3])
    ax.xaxis.grid(True, color=GRID, zorder=0); ax.set_axisbelow(True)
    for s in ("top", "right"): ax.spines[s].set_visible(False)
    ax.legend(ncol=3, frameon=False, loc="upper center", bbox_to_anchor=(0.45, 1.08), fontsize=8.5)
    save(fig, "fig3_categories")

if __name__ == "__main__":
    fig1(); fig2(); fig3()
