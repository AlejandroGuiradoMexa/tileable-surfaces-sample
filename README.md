# Smooth surfaces built from one tile

Work sample for the application to the PhD scholarship in Mathematics at DTU Compute, project
*Smooth Tileable Surfaces* (job 8647).

Project page: https://tileable.alejandroguirado.com (`site/`, Cloudflare Worker `tileable-surfaces-sample`).

A surface is monotileable if it is a union of rigid-motion copies of one tile that meet with a common
tangent plane (D. Brander and J. Gravesen, "Tileable surfaces", Adv. Geom. 26, 181 (2026),
arXiv:2507.11281). This repository generates four such surfaces and checks them numerically.

## Modules
| Module | Vacancy task | What is done here |
|---|---|---|
| A | (c) methods for generating examples | Four surfaces invariant under a group of rigid motions, the prototile as a fundamental domain with curved edges, the graph of each tiling, and a welded mesh to check that the tiles close up |
| B | a theoretical property, checked numerically | Position gap and angle between normals along every glued side, with a control tile that keeps the boundary and changes the tangent planes |
| C | a theoretical property, checked numerically | Theorem 3 of the paper: the Gauss curvature integrated over one tile equals 2πχ/m, by quadrature and by the area of the Gauss map |

Tasks (a) classification and (b) relations with graph theory of the call are proofs and are not attempted.

## Main results
The numbers are in `results/*.json` and on the page. In short: positions agree to rounding error and normals to
better than 1e-12 degrees on all 13 glued sides; the control gives 15 to 53 degrees; the curvature integral matches
2πχ/m to about 1e-14 on all four tiles and for 13 deformation amplitudes each.

These are educational results from simplified tools. No theorem is proved here, and the page is not affiliated
with any research group.

## Layout
```
src/tileable/   geometry.py (tiles, rigid motions), examples.py (the four surfaces), checks.py (the checks)
scripts/        run_moduleA.py, run_moduleB.py, run_moduleC.py, plots.py, build_site.py
tests/          pytest, run in CI on every push
results/        moduleX.json and figures/ (PDF, SVG)
site/           index.html (Web), paper.html (Paper), viewer.js (3D), plots.js, page.js, data.json
```

## Reproduce
```
python -m venv .venv && .venv/bin/pip install -e . pytest
cd scripts
../.venv/bin/python run_moduleA.py
../.venv/bin/python run_moduleB.py
../.venv/bin/python run_moduleC.py
../.venv/bin/python plots.py && ../.venv/bin/python build_site.py
../.venv/bin/pytest ../tests
```

## Simplifications
- All four surfaces are invariant under a symmetry group chosen in advance; the tiles are found by construction,
  not by solving the matching conditions.
- The surfaces are analytic, smoother than the tangent continuity the paper requires.
- Whether the tiles are of finite edge type (Definition 7 of the paper) was not checked.
- The constructions follow the paper's definitions; they are not reproductions of its figures.

The code was written with an AI assistant under my direction; the unit tests and the checks above decide what stays.
