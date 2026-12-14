"""Static figures (matplotlib, Latin Modern fonts) for modules A-C: PDF with embedded fonts and SVG.

Reads results/*.json and rebuilds the surfaces from src/tileable; writes to results/figures/.
"""
import logging
import pathlib

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib import font_manager
from mpl_toolkits.mplot3d.art3d import Poly3DCollection

from common import load
from tileable import checks
from tileable.examples import all_examples
from tileable.geometry import apply

logging.getLogger("fontTools").setLevel(logging.ERROR)
BASE = pathlib.Path(__file__).resolve().parents[1]
FIG = BASE / "results" / "figures"
for f in (BASE / "site" / "fonts").glob("lmroman10-*.otf"):
    font_manager.fontManager.addfont(str(f))
plt.rcParams.update({
    "font.family": "Latin Modern Roman", "mathtext.fontset": "cm", "font.size": 9, "axes.labelsize": 9,
    "legend.fontsize": 7, "xtick.labelsize": 8, "ytick.labelsize": 8, "xtick.direction": "in", "ytick.direction": "in",
    "xtick.top": True, "ytick.right": True, "axes.linewidth": 0.7, "lines.linewidth": 1.2, "legend.frameon": False,
    "pdf.fonttype": 42, "svg.fonttype": "path", "savefig.bbox": "tight", "savefig.pad_inches": 0.03,
})
COL = {"plane": "#1f5fa8", "octa": "#c0392b", "lune": "#2e8b57", "torus": "#d4820a"}
LBL = {"plane": "periodic (p4)", "octa": "octahedral", "lune": "5-fold axis", "torus": r"torus ($D_6$)"}
PAL = ["#274c77", "#6096ba", "#a3cef1", "#e7ecef", "#8b8c89", "#c9ada7", "#f2e9e4", "#9a8c98"]
MATH = {"a b b̄ ā": r"$a\,b\,\bar b\,\bar a$", "a ā β": r"$a\,\bar a\,\beta$", "a ā": r"$a\,\bar a$", "α a β ā": r"$\alpha\,a\,\beta\,\bar a$"}
VIEW = {"plane": (38, -60), "octa": (24, 32), "lune": (18, 20), "torus": (48, -50)}


def save(fig, name):
    FIG.mkdir(parents=True, exist_ok=True)
    fig.savefig(FIG / f"{name}.pdf")
    fig.savefig(FIG / f"{name}.svg")
    plt.close(fig)
    print("figure", name)


def fig_surfaces():
    fig = plt.figure(figsize=(7.0, 6.4))
    n = 14
    u = np.linspace(0, 1, n + 1)
    s, t = np.meshgrid(u, u, indexing="ij")
    light = np.array([0.3, -0.4, 0.86])
    for k, ex in enumerate(all_examples()):
        ax = fig.add_subplot(2, 2, k + 1, projection="3d")
        pts = ex.tile.point(s, t, ex.e0)
        nrm = ex.tile.normal(np.clip(s, 1e-6, 1 - 1e-6), np.clip(t, 1e-6, 1 - 1e-6), ex.e0)
        motions = ex.extra.get("window", ex.motions)
        if ex.key == "plane":
            motions = [g for g in motions if -1.01 < g[1][0] < 0.01 and -1.01 < g[1][1] < 0.01]
        cols = checks.tile_colours(ex, motions)
        el, az = np.radians(VIEW[ex.key])
        eye = np.array([np.cos(el) * np.cos(az), np.cos(el) * np.sin(az), np.sin(el)])
        sgn = 1.0 if ex.key == "plane" else np.sign(np.sum(nrm[n // 2, n // 2] * pts[n // 2, n // 2]))  # outward normal
        polys, fc = [], []
        for g, c in zip(motions, cols):
            p, q = apply(g, pts), sgn * nrm @ g[0].T
            quad = np.stack([p[:-1, :-1], p[1:, :-1], p[1:, 1:], p[:-1, 1:]], 2).reshape(-1, 4, 3)
            qc = (q[:-1, :-1] + q[1:, 1:]).reshape(-1, 3)
            front = (qc @ eye) > -0.05                      # back faces are not drawn
            shade = 0.55 + 0.45 * np.abs(qc @ light / 2)
            rgb = np.array(matplotlib.colors.to_rgb(PAL[c]))
            polys.append(quad[front])
            fc.append(np.clip(shade[front, None] * rgb, 0, 1))
        ax.add_collection3d(Poly3DCollection(np.concatenate(polys), facecolors=np.concatenate(fc), edgecolors=np.concatenate(fc),
                                             linewidths=0.3, antialiased=True))
        ub = np.linspace(0, 1, 60)
        for g in motions:
            for sd in ex.sides:
                e, en = ex.tile.side(sd, np.clip(ub, 1e-6, 1 - 1e-6), ex.e0)
                e = apply(g, e)
                e[(sgn * en @ g[0].T) @ eye < 0] = np.nan  # hidden part of the edge
                ax.plot(*e.T, color="black", lw=0.5, zorder=10)
        allp = np.concatenate([apply(g, pts).reshape(-1, 3) for g in motions])
        c0, r = (allp.max(0) + allp.min(0)) / 2, (allp.max(0) - allp.min(0)).max() / 2
        for setlim, c in zip((ax.set_xlim, ax.set_ylim, ax.set_zlim), c0):
            setlim(c - r, c + r)
        ax.set_box_aspect((1, 1, 1))
        ax.view_init(*VIEW[ex.key])
        ax.set_axis_off()
        ax.set_title(f"({'abcd'[k]}) {LBL[ex.key]}: {len(ex.motions)} tiles{' per cell' if ex.lattice else ''}, type {MATH[ex.edge_type]}",
                     fontsize=9, y=0.97)
    fig.subplots_adjust(left=0, right=1, bottom=0, top=0.97, wspace=-0.05, hspace=0.0)
    save(fig, "A_surfaces")


def fig_edges():
    b = load("moduleB")
    fig, axes = plt.subplots(1, 2, figsize=(7.0, 2.6), sharey=True)
    for ax, which, title in zip(axes, ("edges", "control"), ("tiles as constructed", "control: tile displaced along its normal")):
        for key, sdata in b["surfaces"].items():
            for i, r in enumerate(sdata[which]):
                ax.semilogy(r["u"], np.maximum(r["angle_deg"], 1e-16), color=COL[key], lw=0.8, label=LBL[key] if i == 0 else None)
        ax.set_xlabel("position along the edge")
        ax.set_title(title, fontsize=9)
        ax.set_xlim(0, 1)
    axes[0].set_ylabel("angle between normals (deg)")
    axes[0].set_ylim(1e-16, 1e3)
    axes[0].legend(ncol=2, loc="upper center")
    fig.subplots_adjust(wspace=0.06)
    save(fig, "B_normals")


def fig_convergence():
    c = load("moduleC")
    fig, axes = plt.subplots(1, 2, figsize=(7.0, 2.6))
    for key, sdata in c["surfaces"].items():
        axes[0].semilogy([r["order"] for r in sdata["convergence"]], [max(r["error"], 1e-17) for r in sdata["convergence"]],
                         "o-", ms=3, color=COL[key], label=LBL[key])
        axes[1].plot([r["e"] / sdata["scan"][-1]["e"] * 1.5 for r in sdata["scan"]],
                     [r["integral"] / np.pi for r in sdata["scan"]], "o-", ms=3, color=COL[key], label=LBL[key])
    axes[0].set_xlabel("Gauss–Legendre points per direction and panel")
    axes[0].set_ylabel(r"$|\int_T K\,dA - 2\pi\chi/m|$")
    axes[0].legend()
    axes[1].set_xlabel(r"deformation amplitude $e/e_0$")
    axes[1].set_ylabel(r"$\int_T K\,dA\;/\;\pi$")
    axes[1].set_ylim(-0.1, 0.95)
    fig.subplots_adjust(wspace=0.28)
    save(fig, "C_gauss_bonnet")


def fig_curvature_range():
    c = load("moduleC")
    fig, ax = plt.subplots(figsize=(3.4, 2.6))
    for key, sdata in c["surfaces"].items():
        x = [r["e"] / sdata["scan"][-1]["e"] * 1.5 for r in sdata["scan"]]
        ax.fill_between(x, [r["k_min"] for r in sdata["scan"]], [r["k_max"] for r in sdata["scan"]], color=COL[key], alpha=0.25, lw=0)
        ax.plot(x, [r["k_max"] for r in sdata["scan"]], color=COL[key], lw=0.9, label=LBL[key])
        ax.plot(x, [r["k_min"] for r in sdata["scan"]], color=COL[key], lw=0.9)
    ax.set_xlabel(r"deformation amplitude $e/e_0$")
    ax.set_ylabel(r"range of the Gauss curvature $K$ on the tile")
    ax.legend(loc="upper left")
    save(fig, "C_curvature_range")


if __name__ == "__main__":
    fig_surfaces(); fig_edges(); fig_convergence(); fig_curvature_range()
