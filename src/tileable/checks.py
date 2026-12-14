"""The three numerical checks: edge matching, the Gauss-Bonnet count, and the topology of the assembled tiling."""
import numpy as np

from .geometry import apply


# ---------------------------------------------------------------- edges
def edge_check(ex, e=None, n=400, bump=0.0):
    """For every glued side: largest position gap and largest angle between the normals of the two tiles.

    Positions and normals are evaluated separately in each tile's own parametrisation, then the
    neighbour's are moved by its rigid motion. With `bump` > 0 the prototile is displaced along its
    normal by bump * sin(pi s) sin(pi t): the boundary does not move but the tangent planes along it
    do, which gives a C0 tiling that is not C1 (the negative control)."""
    e = ex.e0 if e is None else e
    u = (np.arange(n) + 0.5) / n
    rows = []
    for side, g, nb_side, rev in ex.glue:
        p, nrm = _side(ex.tile, side, u, e, bump)
        q, nq = _side(ex.tile, nb_side, (1 - u) if rev else u, e, bump)
        q, nq = apply(g, q), nq @ g[0].T
        gap = np.linalg.norm(p - q, axis=-1)
        ang = np.degrees(np.arctan2(np.linalg.norm(np.cross(nrm, nq), axis=-1), np.einsum("ij,ij->i", nrm, nq)))
        rows.append({"side": side, "nb_side": nb_side, "reversed": bool(rev), "max_gap": float(gap.max()),
                     "max_angle_deg": float(ang.max()), "u": u.tolist(), "angle_deg": ang.tolist()})
    return rows


def _side(tile, name, u, e, bump):
    s, t = {"t0": (u, 0 * u), "t1": (u, 0 * u + 1), "s0": (0 * u, u), "s1": (0 * u + 1, u)}[name]
    y, ys, yt, *_ = tile.derivs(s, t, e)
    nu = np.cross(ys, yt)
    n = nu / np.linalg.norm(nu, axis=-1, keepdims=True)
    if bump:
        # b = sin(pi s) sin(pi t) vanishes on the boundary, so Y is unchanged there and
        # Y_s -> Y_s + bump b_s n, Y_t -> Y_t + bump b_t n.
        bs = np.pi * np.cos(np.pi * s) * np.sin(np.pi * t)
        bt = np.pi * np.sin(np.pi * s) * np.cos(np.pi * t)
        nu = np.cross(ys + bump * bs[:, None] * n, yt + bump * bt[:, None] * n)
        n = nu / np.linalg.norm(nu, axis=-1, keepdims=True)
    return y, n


# ---------------------------------------------------------------- curvature
def curvature_integral(tile, e, order=40, panels=1):
    """Integral of K dA over the tile, and the tile's area, by Gauss-Legendre quadrature on panels^2 squares."""
    x, w = np.polynomial.legendre.leggauss(order)
    x, w = (x + 1) / 2, w / 2
    nodes = np.concatenate([(x + i) / panels for i in range(panels)])
    wts = np.concatenate([w / panels for _ in range(panels)])
    s, t = np.meshgrid(nodes, nodes, indexing="ij")
    ww = np.outer(wts, wts)
    kda, da = tile.k_da(s, t, e)
    return float((kda * ww).sum()), float((da * ww).sum())


def curvature_range(tile, e, n=120):
    """Smallest and largest Gauss curvature on an interior grid of the tile."""
    u = (np.arange(n) + 0.5) / n
    s, t = np.meshgrid(u, u, indexing="ij")
    kda, da = tile.k_da(s, t, e)
    k = kda / da
    return float(k.min()), float(k.max())


def gauss_map_area(tile, e, n=64):
    """Signed area of the image of the Gauss map of the tile, from the unit normals on an n x n grid.

    Uses only first derivatives: each mesh triangle contributes the signed solid angle of its three
    normals (Van Oosterom and Strackee, 1983). It converges to the integral of K dA as n grows."""
    eps = 1e-9
    u = np.linspace(eps, 1 - eps, n + 1)
    s, t = np.meshgrid(u, u, indexing="ij")
    nrm = tile.normal(s, t, e)
    a, b, c, d = nrm[:-1, :-1], nrm[1:, :-1], nrm[1:, 1:], nrm[:-1, 1:]
    return float(_solid(a, b, c).sum() + _solid(a, c, d).sum())


def _solid(a, b, c):
    num = np.einsum("...i,...i", a, np.cross(b, c))
    den = 1 + np.einsum("...i,...i", a, b) + np.einsum("...i,...i", b, c) + np.einsum("...i,...i", c, a)
    return 2 * np.arctan2(num, den)


# ---------------------------------------------------------------- topology
def _keys(pts, lattice, tol):
    q = np.round(pts / tol).astype(np.int64)
    for axis, period in lattice:
        q[:, axis] %= int(round(period / tol))
    return [tuple(r) for r in q]


def assemble(ex, e=None, n=16, tol=1e-6):
    """Mesh every tile on an n x n grid, weld coincident vertices and return the triangle mesh.

    For a doubly periodic surface the vertices are welded modulo the lattice, i.e. on the quotient torus."""
    e = ex.e0 if e is None else e
    u = np.linspace(0, 1, n + 1)
    s, t = np.meshgrid(u, u, indexing="ij")
    base = ex.tile.point(s, t, e).reshape(-1, 3)
    idx = np.arange((n + 1) ** 2).reshape(n + 1, n + 1)
    quads = np.stack([idx[:-1, :-1], idx[1:, :-1], idx[1:, 1:], idx[:-1, 1:]], -1).reshape(-1, 4)
    tris = np.concatenate([quads[:, [0, 1, 2]], quads[:, [0, 2, 3]]])
    index, faces = {}, []
    for g in ex.motions:
        ids = np.array([index.setdefault(k, len(index)) for k in _keys(apply(g, base), ex.lattice, tol)])
        f = ids[tris]
        faces.append(f[(f[:, 0] != f[:, 1]) & (f[:, 1] != f[:, 2]) & (f[:, 0] != f[:, 2])])
    return len(index), np.concatenate(faces)


def mesh_topology(ex, e=None, n=16):
    """V - E + F of the welded triangle mesh, and whether every mesh edge lies in exactly two triangles."""
    nv, faces = assemble(ex, e, n)
    edges = np.sort(np.concatenate([faces[:, [0, 1]], faces[:, [1, 2]], faces[:, [2, 0]]]), axis=1)
    uniq, counts = np.unique(edges, axis=0, return_counts=True)
    used = len(np.unique(faces))
    return {"V": int(used), "E": int(len(uniq)), "F": int(len(faces)), "chi": int(used - len(uniq) + len(faces)),
            "closed_manifold": bool((counts == 2).all()), "welded_all": bool(used == nv)}


def tiling_graph(ex, e=None, tol=1e-6):
    """Vertices, edges and faces of the tiling itself (tiles as faces), and the degrees of its vertices."""
    e = ex.e0 if e is None else e
    ends = {"t0": ((0, 0), (1, 0)), "s1": ((1, 0), (1, 1)), "t1": ((0, 1), (1, 1)), "s0": ((0, 0), (0, 1))}
    corners = sorted({c for sd in ex.sides for c in ends[sd]})
    pts = ex.tile.point(np.array([c[0] for c in corners], float), np.array([c[1] for c in corners], float), e)
    # corners that coincide inside one tile (a collapsed side) count once per tile
    degree = {}
    for g in ex.motions:
        for k in set(_keys(apply(g, pts), ex.lattice, tol)):
            degree[k] = degree.get(k, 0) + 1
    v, f = len(degree), ex.m
    edges = len(ex.sides) * ex.m / 2
    deg = sorted(degree.values())
    return {"V": v, "E": int(edges), "F": f, "chi": int(v - edges + f),
            "degrees": {str(d): deg.count(d) for d in sorted(set(deg))}}


def tile_colours(ex, motions, ncol=8):
    """Greedy colouring of the tiles g_i(T) so that tiles sharing an edge get different colour indices."""
    key = lambda g: tuple(np.round(np.concatenate([g[0].ravel(), g[1]]), 6))
    index = {key(g): i for i, g in enumerate(motions)}
    colour = {}
    for i, g in enumerate(motions):
        nb = {index.get(key((g[0] @ h[0], g[0] @ h[1] + g[1]))) for _, h, _, _ in ex.glue}
        used = {colour[j] for j in nb if j in colour}
        colour[i] = next(c for c in range(ncol) if c not in used)
    return [colour[i] for i in range(len(motions))]
