"""Four monotiled surfaces built from the definitions of Brander and Gravesen, "Tileable surfaces" (2026).

Each surface is a smooth surface invariant under a discrete group of rotations and translations; the
prototile is a fundamental domain of that group with curved edges. The constructions are this
study's own; they follow the paper's definitions and edge-type notation, not its figures.
"""
import itertools

import numpy as np
import sympy as sp

from .geometry import E, IDENTITY, S, T, Example, Tile, compose, coons, rotation, translation

PI = sp.pi
Z = (0, 0, 1)


def plane(e0=0.12):
    """Doubly periodic surface z = h(x, y) with the rotations of the wallpaper group p4; 4 tiles per cell."""
    h = lambda x, y: E * (sp.cos(2 * PI * x) + sp.cos(2 * PI * y)) + E / 2 * sp.cos(2 * PI * x) * sp.cos(2 * PI * y)
    w = lambda r: sp.Rational(3, 50) * sp.sin(2 * PI * r)     # wiggle of the sides at the 4-fold centre (0, 0)
    v = lambda r: sp.Rational(1, 20) * sp.sin(PI * r) ** 2    # wiggle of the sides at the 4-fold centre (1/2, 1/2)
    half = sp.Rational(1, 2)
    p = coons(c0=(S / 2, w(S)), c1=(S / 2, half - v(S)), d0=(-w(T), T / 2), d1=(half + v(T), T / 2))
    tile = Tile([p[0], p[1], h(p[0], p[1])])
    r_o, r_c = rotation(Z, np.pi / 2), rotation(Z, np.pi / 2, (0.5, 0.5, 0))
    inv = lambda g: (g[0].T, -g[0].T @ g[1])
    glue = [("s0", r_o, "t0", False), ("t0", inv(r_o), "s0", False),
            ("s1", r_c, "t1", False), ("t1", inv(r_c), "s1", False)]
    cell = [rotation(Z, k * np.pi / 2) for k in range(4)]
    return Example("plane", "Doubly periodic surface (rotations of p4)", tile, e0, cell, glue, chi=0,
                   edge_type="a b b̄ ā", lattice=((0, 1.0), (1, 1.0)),
                   notes="Curvature count on the quotient torus: one lattice cell holds 4 tiles.",
                   extra={"window": [compose(translation((i, j, 0)), g) for i in (-2, -1, 0, 1) for j in (-2, -1, 0, 1) for g in cell]})


def octahedral(e0=0.6):
    """Closed surface r = 1 + e (x^4 + y^4 + z^4 - 3/5) on the unit directions; 24 tiles, type a a-bar beta."""
    def surf(x, y):
        n = sp.sqrt(1 + x ** 2 + y ** 2)
        d = sp.Matrix([x, y, 1]) / n
        return (1 + E * (d[0] ** 4 + d[1] ** 4 + d[2] ** 4 - sp.Rational(3, 5))) * d
    k = sp.Rational(1, 16)
    c1 = (S - k * sp.sin(2 * PI * S), S + k * sp.sin(2 * PI * S))        # 4-fold axis A -> 3-fold axis B
    c0 = (c1[1], -c1[0])                                                 # the same curve turned by -90 deg: A -> B'
    wv = sp.Rational(3, 20) * sp.sin(2 * PI * T)
    d1 = (sp.exp(wv), (2 * T - 1) * sp.exp(wv / 2))                      # B' -> B, symmetric under the 2-fold axis
    p = coons(c0=c0, c1=c1, d0=(0, 0), d1=d1)
    tile = Tile(surf(p[0], p[1]))
    r4, r2 = rotation(Z, np.pi / 2), rotation((1, 0, 1), np.pi)
    glue = [("t1", r4, "t0", False), ("t0", (r4[0].T, np.zeros(3)), "t1", False), ("s1", r2, "s1", True)]
    return Example("octa", "Closed surface with octahedral rotations", tile, e0, _octahedral_group(), glue, chi=2,
                   edge_type="a ā β", sides=("t0", "s1", "t1"),
                   notes="Same graph as the tetrakis hexahedron (14 vertices, 36 edges, 24 faces).")


def _octahedral_group():
    """The 24 rotations of the cube: signed permutation matrices of determinant +1, identity first."""
    out = []
    for perm in itertools.permutations(range(3)):
        for signs in itertools.product((1, -1), repeat=3):
            m = np.zeros((3, 3))
            for i, (j, sg) in enumerate(zip(perm, signs)):
                m[i, j] = sg
            if np.linalg.det(m) > 0:
                out.append((m, np.zeros(3)))
    out.sort(key=lambda g: -np.trace(g[0]))
    return out


def lune(e0=0.25, m=5):
    """Closed pear-shaped surface with an m-fold axis, tiled by m two-edge tiles of type a a-bar."""
    theta = PI * S
    phi = sp.Rational(2, 5) * sp.sin(2 * theta) + 2 * PI * T / m
    d = sp.Matrix([sp.sin(theta) * sp.cos(phi), sp.sin(theta) * sp.sin(phi), sp.cos(theta)])
    rho = 1 + sp.Rational(1, 2) * d[2] ** 2 + sp.Rational(3, 20) * d[2] + E * sp.sin(theta) ** m * sp.cos(m * phi)
    tile = Tile(rho * d)
    step = rotation(Z, 2 * np.pi / m)
    glue = [("t1", step, "t0", False), ("t0", (step[0].T, np.zeros(3)), "t1", False)]
    return Example("lune", f"Closed surface with a {m}-fold axis (two-edge tile)", tile, e0,
                   [rotation(Z, 2 * np.pi * k / m) for k in range(m)], glue, chi=2, edge_type="a ā",
                   sides=("t0", "t1"), notes="Section 5.1 of the paper: the two edges are related by a rotation about the axis through the two vertices.")


def torus(e0=0.15, m=6):
    """Torus with tube radius r(u, v), invariant under the dihedral rotations D_m; 2m four-edge tiles."""
    ww = lambda r, a: a * sp.sin(2 * PI * r)
    p = coons(c0=(2 * PI * S / m, ww(S, sp.Rational(1, 4))), c1=(2 * PI * S / m, PI + ww(S, sp.Rational(1, 5))),
              d0=(ww(T, sp.Rational(1, 12)), PI * T), d1=(2 * PI / m + ww(T, sp.Rational(1, 12)), PI * T))
    u, v = p
    r = sp.Rational(2, 5) * (1 + E * sp.cos(m * u) + sp.Rational(4, 5) * E * sp.sin(m * u) * sp.sin(v))
    tile = Tile([(1 + r * sp.cos(v)) * sp.cos(u), (1 + r * sp.cos(v)) * sp.sin(u), r * sp.sin(v)])
    step = rotation(Z, 2 * np.pi / m)
    flip = rotation((np.cos(np.pi / m), np.sin(np.pi / m), 0), np.pi)
    glue = [("t0", flip, "t0", True), ("t1", flip, "t1", True),
            ("s1", step, "s0", False), ("s0", (step[0].T, np.zeros(3)), "s1", False)]
    rots = [rotation(Z, 2 * np.pi * k / m) for k in range(m)]
    return Example("torus", f"Torus with dihedral rotations D{m}", tile, e0, rots + [compose(g, flip) for g in rots],
                   glue, chi=0, edge_type="α a β ā",
                   notes="The term sin(mu) sin(v) removes the mirror planes, so the tiles are related by rotations only.")


def all_examples():
    return [plane(), octahedral(), lune(), torus()]


__all__ = ["plane", "octahedral", "lune", "torus", "all_examples", "IDENTITY"]
