"""Module B: position gap and angle between surface normals along every shared edge, with a C0 control."""
from common import save
from tileable import checks
from tileable.examples import all_examples

BUMP = 0.05  # amplitude of the normal displacement in the control (it vanishes on the tile boundary)
N = 400      # sample points per edge


def summary(rows):
    return {"max_gap": max(r["max_gap"] for r in rows), "max_angle_deg": max(r["max_angle_deg"] for r in rows)}


def main():
    out = {"samples_per_edge": N, "bump": BUMP, "surfaces": {}}
    for ex in all_examples():
        ok, bad = checks.edge_check(ex, n=N), checks.edge_check(ex, n=N, bump=BUMP)
        out["surfaces"][ex.key] = {"edges": ok, "control": bad, "tiling": summary(ok), "control_summary": summary(bad)}
        print(f"{ex.key:6s} tiling: gap {summary(ok)['max_gap']:.1e}, angle {summary(ok)['max_angle_deg']:.1e} deg | "
              f"control: gap {summary(bad)['max_gap']:.1e}, angle {summary(bad)['max_angle_deg']:.2f} deg")
    worst = lambda k, which: max(s[which][k] for s in out["surfaces"].values())
    out["worst"] = {"gap": worst("max_gap", "tiling"), "angle_deg": worst("max_angle_deg", "tiling"),
                    "control_gap": worst("max_gap", "control_summary"),
                    "control_angle_min_deg": min(s["control_summary"]["max_angle_deg"] for s in out["surfaces"].values())}
    save("moduleB", out)


if __name__ == "__main__":
    main()
