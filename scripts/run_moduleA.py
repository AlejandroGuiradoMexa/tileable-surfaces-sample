"""Module A: build the four monotiled surfaces, check that the tiles close up, and export the meshes."""
import numpy as np

from common import save
from tileable import checks
from tileable.examples import all_examples

N_VIEW = 20  # grid of the prototile mesh shipped to the 3D viewer


def view_mesh(ex):
    u = np.linspace(0, 1, N_VIEW + 1)
    s, t = np.meshgrid(u, u, indexing="ij")
    pts = ex.tile.point(s, t, ex.e0)
    nrm = ex.tile.normal(np.clip(s, 1e-6, 1 - 1e-6), np.clip(t, 1e-6, 1 - 1e-6), ex.e0)
    motions = ex.extra.get("window", ex.motions)
    return {"n": N_VIEW, "points": np.round(pts, 5).reshape(-1, 3).tolist(),
            "normals": np.round(nrm, 4).reshape(-1, 3).tolist(), "sides": list(ex.sides),
            "motions": [{"R": np.round(g[0], 12).tolist(), "d": np.round(g[1], 12).tolist()} for g in motions],
            "colours": checks.tile_colours(ex, motions),
            "corona": [{"R": np.round(g[0], 12).tolist(), "d": np.round(g[1], 12).tolist()} for _, g, _, _ in ex.glue]}


def main():
    out = {}
    for ex in all_examples():
        _, area = checks.curvature_integral(ex.tile, ex.e0, 40, 4)
        out[ex.key] = {
            "title": ex.title, "edge_type": ex.edge_type, "tiles": ex.m, "chi": ex.chi, "e0": ex.e0,
            "n_edges": len(ex.sides), "notes": ex.notes, "tile_area": area,
            "graph": checks.tiling_graph(ex), "mesh": checks.mesh_topology(ex, n=16), "view": view_mesh(ex),
            "tiles_shown": len(ex.extra.get("window", ex.motions)),
        }
        if ex.key == "lune":
            # Section 5.1 of the paper: at the two vertices the tangent plane is perpendicular to the rotation axis
            nrm = ex.tile.normal(np.array([1e-7, 1 - 1e-7]), np.array([0.5, 0.5]), ex.e0)
            out[ex.key]["pole_normal_angle_deg"] = float(np.degrees(np.arccos(np.abs(nrm[:, 2]).min())))
        g, m = out[ex.key]["graph"], out[ex.key]["mesh"]
        print(f"{ex.key:6s} type {ex.edge_type:9s} tiles {ex.m:2d}  graph V-E+F = {g['V']}-{g['E']}+{g['F']} = {g['chi']}"
              f"  degrees {g['degrees']}  mesh chi {m['chi']} closed {m['closed_manifold']}")
    save("moduleA", out)


if __name__ == "__main__":
    main()
