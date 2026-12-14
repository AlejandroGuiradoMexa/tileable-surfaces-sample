"""Module C: the Gauss-Bonnet count of Theorem 3, integral of K dA over one tile = 2 pi chi / m."""
import numpy as np

from common import save
from tileable import checks
from tileable.examples import all_examples

ORDERS = [4, 6, 8, 12, 16, 24, 32, 48]   # Gauss-Legendre points per panel direction
PANELS = 4
GRIDS = [8, 16, 32, 64, 128]             # grids for the Gauss-map area
SCAN = 13                                # deformation amplitudes from 0 to 1.5 e0


def main():
    out = {"panels": PANELS, "surfaces": {}}
    for ex in all_examples():
        best, area = checks.curvature_integral(ex.tile, ex.e0, 48, PANELS)
        conv = [{"order": o, "error": abs(checks.curvature_integral(ex.tile, ex.e0, o, PANELS)[0] - ex.expected)} for o in ORDERS]
        gmap = [{"n": n, "error": abs(checks.gauss_map_area(ex.tile, ex.e0, n) - ex.expected)} for n in GRIDS]
        scan = []
        for e in np.linspace(0, 1.5 * ex.e0, SCAN):
            val, _ = checks.curvature_integral(ex.tile, e, 48, PANELS)
            kmin, kmax = checks.curvature_range(ex.tile, e)
            scan.append({"e": float(e), "integral": val, "error": abs(val - ex.expected), "k_min": kmin, "k_max": kmax})
        kmin, kmax = checks.curvature_range(ex.tile, ex.e0)
        out["surfaces"][ex.key] = {
            "title": ex.title, "tiles": ex.m, "chi": ex.chi, "expected": ex.expected, "integral": best,
            "error": abs(best - ex.expected), "total": best * ex.m, "total_over_2pi": best * ex.m / (2 * np.pi),
            "gauss_map": checks.gauss_map_area(ex.tile, ex.e0, 64), "tile_area": area, "k_min": kmin, "k_max": kmax,
            "convergence": conv, "gauss_map_convergence": gmap, "scan": scan,
            "scan_max_error": max(r["error"] for r in scan)}
        r = out["surfaces"][ex.key]
        print(f"{ex.key:6s} 2 pi chi/m = {ex.expected:.12f}  quadrature {best:.12f} (err {r['error']:.1e})  "
              f"Gauss map {r['gauss_map']:.9f}  K in [{kmin:.2f}, {kmax:.2f}]  scan max err {r['scan_max_error']:.1e}")
    # analytic limits at e = 0: the unit sphere and a torus of revolution with radii 1 and 0.4
    ex = {e.key: e for e in all_examples()}
    a_s = checks.curvature_integral(ex["octa"].tile, 0.0, 48, PANELS)[1]
    a_t = checks.curvature_integral(ex["torus"].tile, 0.0, 48, PANELS)[1]
    out["limits"] = {"sphere_tile_area": a_s, "sphere_tile_area_exact": 4 * np.pi / 24,
                     "torus_tile_area": a_t, "torus_tile_area_exact": 4 * np.pi ** 2 * 0.4 / 12,
                     "sphere_k": list(checks.curvature_range(ex["octa"].tile, 0.0, 40))}
    out["worst_error"] = max(s["error"] for s in out["surfaces"].values())
    out["worst_scan_error"] = max(s["scan_max_error"] for s in out["surfaces"].values())
    out["worst_gauss_map_error"] = max(abs(s["gauss_map"] - s["expected"]) for s in out["surfaces"].values())
    save("moduleC", out)


if __name__ == "__main__":
    main()
