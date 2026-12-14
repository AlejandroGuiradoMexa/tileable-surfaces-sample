"""Parametrised tiles, rigid motions and the numerical checks used in the study.

A tile is a map Y(s, t; e) from the unit square to R^3, given as sympy expressions so that all
derivatives are exact. `e` is one deformation amplitude. A side of the square may collapse to a
point (triangular and two-edge tiles).
"""
from dataclasses import dataclass, field

import numpy as np
import sympy as sp

S, T, E = sp.symbols("s t e", real=True)
SIDES = ("t0", "s1", "t1", "s0")  # anticlockwise: bottom, right, top, left


# ---------------------------------------------------------------- rigid motions
def rotation(axis, angle, point=(0.0, 0.0, 0.0)):
    """Rotation by `angle` about the line through `point` with direction `axis`, as (R, d): x -> R x + d."""
    a = np.asarray(axis, float)
    a = a / np.linalg.norm(a)
    k = np.array([[0, -a[2], a[1]], [a[2], 0, -a[0]], [-a[1], a[0], 0]])
    r = np.eye(3) + np.sin(angle) * k + (1 - np.cos(angle)) * (k @ k)
    p = np.asarray(point, float)
    return r, p - r @ p


def translation(v):
    return np.eye(3), np.asarray(v, float)


def compose(g, h):
    """(g o h)(x) = g(h(x))."""
    return g[0] @ h[0], g[0] @ h[1] + g[1]


def apply(g, x):
    return x @ g[0].T + g[1]


IDENTITY = (np.eye(3), np.zeros(3))


# ---------------------------------------------------------------- tiles
def coons(c0, c1, d0, d1):
    """Transfinite interpolation of four boundary curves in a chart.

    c0(s) is the side t=0, c1(s) the side t=1, d0(t) the side s=0, d1(t) the side s=1; each is a
    sympy 2-vector in the symbol S or T. The corners must agree."""
    c0, c1, d0, d1 = (sp.Matrix(c) for c in (c0, c1, d0, d1))
    p00, p10 = c0.subs(S, 0), c0.subs(S, 1)
    p01, p11 = c1.subs(S, 0), c1.subs(S, 1)
    return ((1 - T) * c0 + T * c1 + (1 - S) * d0 + S * d1
            - ((1 - S) * (1 - T) * p00 + S * (1 - T) * p10 + (1 - S) * T * p01 + S * T * p11))


class Tile:
    """Numerical evaluation of a symbolic tile Y(s, t; e) and its first and second derivatives."""

    def __init__(self, y):
        y = sp.Matrix(y)
        exprs = [y, y.diff(S), y.diff(T), y.diff(S, 2), y.diff(S, T), y.diff(T, 2)]
        self.expr = y
        self._f = sp.lambdify((S, T, E), [c for m in exprs for c in m], "numpy", cse=True)

    def derivs(self, s, t, e):
        """Y, Y_s, Y_t, Y_ss, Y_st, Y_tt as arrays of shape (..., 3)."""
        s, t = np.broadcast_arrays(np.asarray(s, float), np.asarray(t, float))
        flat = [np.broadcast_to(np.asarray(c, float), s.shape) for c in self._f(s, t, e)]
        return [np.stack(flat[3 * i:3 * i + 3], -1) for i in range(6)]

    def point(self, s, t, e):
        return self.derivs(s, t, e)[0]

    def normal(self, s, t, e):
        _, ys, yt, *_ = self.derivs(s, t, e)
        nu = np.cross(ys, yt)
        with np.errstate(invalid="ignore", divide="ignore"):  # undefined where a side is collapsed to a point
            return nu / np.linalg.norm(nu, axis=-1, keepdims=True)

    def k_da(self, s, t, e):
        """Gauss curvature times the area element, K sqrt(EG - F^2), and the area element."""
        _, ys, yt, yss, yst, ytt = self.derivs(s, t, e)
        nu = np.cross(ys, yt)
        w = np.linalg.norm(nu, axis=-1)
        dot = lambda a: np.einsum("...i,...i", a, nu)
        return (dot(yss) * dot(ytt) - dot(yst) ** 2) / w ** 3, w

    def side(self, name, u, e):
        """Points and unit normals on one side; u in (0, 1) follows the side's own parameter (s or t)."""
        u = np.asarray(u, float)
        s, t = {"t0": (u, 0 * u), "t1": (u, 0 * u + 1), "s0": (0 * u, u), "s1": (0 * u + 1, u)}[name]
        return self.point(s, t, e), self.normal(s, t, e)


@dataclass
class Example:
    """One monotiled surface: the prototile, the motions giving every tile, and how the sides are glued."""
    key: str
    title: str
    tile: Tile
    e0: float                     # deformation amplitude used for the figures
    motions: list                 # rigid motions g_i; tile i is g_i(prototile); motions[0] is the identity
    glue: list                    # (side, motion g, neighbour's side, reversed): g(nb side) = this side
    chi: int                      # Euler characteristic of the (quotient) surface
    edge_type: str                # the paper's notation, sides listed anticlockwise
    lattice: tuple = ()           # translation periods, for doubly periodic surfaces
    sides: tuple = SIDES          # the sides that are not collapsed to a point
    notes: str = ""
    extra: dict = field(default_factory=dict)

    @property
    def m(self):
        return len(self.motions)

    @property
    def expected(self):
        return 2 * np.pi * self.chi / self.m
