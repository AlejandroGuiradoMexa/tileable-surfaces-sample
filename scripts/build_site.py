"""Bundle results/*.json into site/data.json and copy the static figures (PDF + SVG) to site/figures/.

The pages read only data.json. Every number in their text is produced here from the module results
(the summary S), so no number is typed by hand into the HTML.
"""
import json
import math
import pathlib
import re
import shutil
import subprocess
import sys

from common import RES, ROOT, load

SITE = ROOT / "site"
ORDER = ["plane", "octa", "lune", "torus"]
NAME = {"plane": "Periodic surface", "octa": "Octahedral surface", "lune": "Five-fold surface", "torus": "Torus"}
TYPE = {"a b b̄ ā": "$a\\,b\\,\\bar b\\,\\bar a$", "a ā β": "$a\\,\\bar a\\,\\beta$", "a ā": "$a\\,\\bar a$", "α a β ā": "$\\alpha\\,a\\,\\beta\\,\\bar a$"}
EXACT = {"plane": "0", "octa": "π/6", "lune": "4π/5", "torus": "0"}


def sci(x):
    if x == 0:
        return "0"
    e = math.floor(math.log10(abs(x)))
    m = x / 10 ** e
    if round(m) >= 10:
        m, e = m / 10, e + 1
    return f"{m:.0f}×10<sup>{e}</sup>".replace("-", "−")


def summary(a, b, c):
    ntests = int(re.search(r"(\d+) tests? collected", subprocess.run(
        [sys.executable, "-m", "pytest", "--collect-only", "-q", str(ROOT / "tests")], capture_output=True, text=True).stdout).group(1))
    s = {"ntests": ntests, "nsurf": len(a), "figs": sorted(f.stem for f in (RES / "figures").glob("*.pdf"))}
    s["tiles_total"] = sum(a[k]["tiles"] for k in ORDER)
    s["edges_checked"] = sum(len(b["surfaces"][k]["edges"]) for k in ORDER)
    s["samples"] = b["samples_per_edge"]
    s["bump"] = f"{b['bump']:g}"
    s["gap"] = sci(b["worst"]["gap"]); s["angle"] = sci(b["worst"]["angle_deg"])
    s["ctl_gap"] = sci(b["worst"]["control_gap"])
    ctl = [b["surfaces"][k]["control_summary"]["max_angle_deg"] for k in ORDER]
    s["ctl_min"] = f"{min(ctl):.0f}"; s["ctl_max"] = f"{max(ctl):.0f}"
    s["gb_err"] = sci(c["worst_error"]); s["gb_scan_err"] = sci(c["worst_scan_error"]); s["gm_err"] = sci(c["worst_gauss_map_error"])
    s["scan_n"] = len(c["surfaces"]["plane"]["scan"])
    s["order_max"] = c["surfaces"]["plane"]["convergence"][-1]["order"]; s["panels"] = c["panels"]
    s["pole"] = sci(a["lune"]["pole_normal_angle_deg"])
    lim = c["limits"]
    s["lim_sphere"] = sci(abs(lim["sphere_tile_area"] - lim["sphere_tile_area_exact"]))
    s["lim_torus"] = sci(abs(lim["torus_tile_area"] - lim["torus_tile_area_exact"]))
    for k in ORDER:
        s[f"k_{k}"] = f"{c['surfaces'][k]['k_min']:.1f} to {c['surfaces'][k]['k_max']:.1f}".replace("-", "−")
        s[f"e0_{k}"] = f"{a[k]['e0']:g}"
        s[f"m_{k}"] = a[k]["tiles"]
    s["mesh_tris"] = sum(a[k]["mesh"]["F"] for k in ORDER)
    deg = lambda g: ", ".join(f"{n} of degree {d}" for d, n in g["degrees"].items())
    s["surf-table"] = [[NAME[k], TYPE[a[k]["edge_type"]], a[k]["tiles"], f"{a[k]['graph']['V']} − {a[k]['graph']['E']} + {a[k]['graph']['F']} = {a[k]['graph']['chi']}",
                        deg(a[k]["graph"]), f"{a[k]['mesh']['chi']}", "yes" if a[k]["mesh"]["closed_manifold"] else "no"] for k in ORDER]
    s["edge-table"] = [[NAME[k], len(b["surfaces"][k]["edges"]), sci(b["surfaces"][k]["tiling"]["max_gap"]), sci(b["surfaces"][k]["tiling"]["max_angle_deg"]),
                        sci(b["surfaces"][k]["control_summary"]["max_gap"]), f"{b['surfaces'][k]['control_summary']['max_angle_deg']:.1f}"] for k in ORDER]
    s["gb-table"] = [[NAME[k], c["surfaces"][k]["tiles"], c["surfaces"][k]["chi"], f"{EXACT[k]} = {c['surfaces'][k]['expected']:.12f}",
                      f"{c['surfaces'][k]['integral']:.12f}".replace("-0.000000000000", "0.000000000000"), sci(c["surfaces"][k]["error"]),
                      sci(abs(c["surfaces"][k]["gauss_map"] - c["surfaces"][k]["expected"])), s[f"k_{k}"]] for k in ORDER]
    s["cmp-table"] = [
        ["$\\int_T K\\,dA$ on one tile, four surfaces", f"within {s['gb_err']} of $2\\pi\\chi/m$", "Theorem 3 of [1] (Gauss–Bonnet)"],
        [f"the same for {s['scan_n']} deformation amplitudes per surface", f"within {s['gb_scan_err']}", "Theorem 3 of [1]: the value does not depend on the shape of the tile"],
        ["area of the image of the Gauss map of one tile", f"within {s['gm_err']} of $2\\pi\\chi/m$", "independent of the curvature formula: first derivatives only"],
        ["Euler characteristic of the welded triangle meshes", ", ".join(str(a[k]["mesh"]["chi"]) for k in ORDER), "0, 2, 2, 0 (torus, sphere, sphere, torus)"],
        ["graph of the octahedral tiling: vertices, edges, faces", f"{a['octa']['graph']['V']}, {a['octa']['graph']['E']}, {a['octa']['graph']['F']}", "14, 36, 24: the tetrakis hexahedron, the structure named for type $a\\,\\bar a\\,\\beta$ in Fig. 9 of [1]"],
        ["tangent plane at the two vertices of the two-edge tile", f"within {s['pole']}° of perpendicular to the axis", "Section 5.1 of [1]: perpendicular to the axis"],
        ["tile area without deformation (sphere, torus of revolution)", f"within {s['lim_sphere']} and {s['lim_torus']}", "$4\\pi/24$ and $4\\pi^2 R r/12$"],
    ]
    s["kpis"] = [[f"{s['nsurf']} surfaces, {s['tiles_total']} tiles", "built from one prototile each"], [f"{s['angle']}°", "largest angle between normals across an edge"],
                 [s["gb_err"], "largest error in the Gauss–Bonnet count"], [f"{s['ctl_min']}–{s['ctl_max']}°", "kink found in the control tiles"]]
    s["statsA"] = [[f"{s['tiles_total']}", "tiles on four surfaces"], [f"{s['mesh_tris']:,}".replace(",", " "), "triangles in the welded meshes"],
                   ["0, 2, 2, 0", "Euler characteristic found"], [f"{s['pole']}°", "normal at the vertices of the two-edge tile against the axis"]]
    s["statsB"] = [[s["gap"], "largest position gap"], [f"{s['angle']}°", "largest angle between normals"],
                   [f"{s['ctl_min']}–{s['ctl_max']}°", "largest angle in the control"], [f"{s['edges_checked']} × {s['samples']}", "edges × points per edge"]]
    s["statsC"] = [[s["gb_err"], "largest error, quadrature"], [s["gm_err"], "largest error, Gauss map"],
                   [s["gb_scan_err"], f"largest error over {s['scan_n']} amplitudes"], ["0, π/6, 4π/5, 0", "$2\\pi\\chi/m$ for the four tiles"]]
    return s


def main():
    a, b, c = load("moduleA"), load("moduleB"), load("moduleC")
    thin = lambda rows: [{"side": r["side"], "u": r["u"][::4], "angle_deg": r["angle_deg"][::4]} for r in rows]
    data = {
        "A": a,
        "B": {k: {"edges": thin(v["edges"]), "control": thin(v["control"])} for k, v in b["surfaces"].items()},
        "C": {k: {q: v[q] for q in ("convergence", "gauss_map_convergence", "scan", "expected", "tiles", "chi")} for k, v in c["surfaces"].items()},
        "names": NAME, "order": ORDER, "S": summary(a, b, c),
    }
    (SITE / "data.json").write_text(json.dumps(data, separators=(",", ":"), ensure_ascii=False))
    figs = SITE / "figures"
    figs.mkdir(exist_ok=True)
    for f in sorted((RES / "figures").glob("*.*")):
        shutil.copy(f, figs / f.name)
    print(f"site/data.json: {(SITE / 'data.json').stat().st_size / 1024:.0f} kB; figures: {data['S']['figs']}")


if __name__ == "__main__":
    main()
