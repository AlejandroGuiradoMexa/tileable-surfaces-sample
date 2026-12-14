import numpy as np
import pytest

from tileable import checks
from tileable.examples import all_examples
from tileable.geometry import apply, compose, rotation

EXAMPLES = {ex.key: ex for ex in all_examples()}
KEYS = sorted(EXAMPLES)


def test_rotation_about_a_line_fixes_the_line():
    g = rotation((1, 2, 3), 0.7, point=(0.5, -1, 2))
    p = np.array([0.5, -1, 2]) + 1.3 * np.array([1, 2, 3])
    assert np.allclose(apply(g, p), p)
    assert np.allclose(g[0] @ g[0].T, np.eye(3)) and np.isclose(np.linalg.det(g[0]), 1)


def test_compose_matches_successive_application():
    g, h = rotation((0, 0, 1), 0.4, (1, 0, 0)), rotation((1, 0, 1), np.pi)
    x = np.array([0.3, -0.2, 0.9])
    assert np.allclose(apply(compose(g, h), x), apply(g, apply(h, x)))


def test_octahedral_group_is_closed_with_24_elements():
    group = EXAMPLES["octa"].motions
    mats = {tuple(np.round(g[0]).astype(int).ravel()) for g in group}
    assert len(mats) == 24
    assert all(tuple(np.round(a[0] @ b[0]).astype(int).ravel()) in mats for a in group for b in group)


@pytest.mark.parametrize("key", KEYS)
def test_edges_match_in_position_and_normal(key):
    for row in checks.edge_check(EXAMPLES[key], n=100):
        assert row["max_gap"] < 1e-12
        assert row["max_angle_deg"] < 1e-9


@pytest.mark.parametrize("key", KEYS)
def test_control_keeps_positions_but_breaks_normals(key):
    rows = checks.edge_check(EXAMPLES[key], n=100, bump=0.05)
    assert max(r["max_gap"] for r in rows) < 1e-12
    assert max(r["max_angle_deg"] for r in rows) > 5


@pytest.mark.parametrize("key", KEYS)
def test_gauss_bonnet_count(key):
    ex = EXAMPLES[key]
    value, area = checks.curvature_integral(ex.tile, ex.e0, 40, 4)
    assert abs(value - 2 * np.pi * ex.chi / ex.m) < 1e-10
    assert area > 0
    assert abs(checks.gauss_map_area(ex.tile, ex.e0, 32) - ex.expected) < 1e-6


@pytest.mark.parametrize("key", KEYS)
def test_assembled_tiling_is_a_closed_surface_of_the_right_genus(key):
    ex = EXAMPLES[key]
    mesh = checks.mesh_topology(ex, n=8)
    assert mesh["closed_manifold"] and mesh["chi"] == ex.chi
    assert checks.tiling_graph(ex)["chi"] == ex.chi


def test_round_sphere_and_round_torus_limits():
    # e = 0 gives the unit sphere (K = 1) and a torus of revolution
    octa, torus = EXAMPLES["octa"], EXAMPLES["torus"]
    kmin, kmax = checks.curvature_range(octa.tile, 0.0, n=20)
    assert np.isclose(kmin, 1) and np.isclose(kmax, 1)
    _, area = checks.curvature_integral(octa.tile, 0.0, 40, 2)
    assert np.isclose(area, 4 * np.pi / 24)
    _, area = checks.curvature_integral(torus.tile, 0.0, 40, 2)
    assert np.isclose(area, 4 * np.pi ** 2 * 0.4 / 12)


def test_tetrakis_hexahedron_graph():
    g = checks.tiling_graph(EXAMPLES["octa"])
    assert (g["V"], g["E"], g["F"]) == (14, 36, 24) and g["degrees"] == {"4": 6, "6": 8}
