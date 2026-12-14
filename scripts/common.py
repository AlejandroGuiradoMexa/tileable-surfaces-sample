import json
import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[1]
RES = ROOT / "results"


def save(name, data):
    RES.mkdir(exist_ok=True)
    path = RES / f"{name}.json"
    path.write_text(json.dumps(data, indent=1))
    print(f"wrote {path.relative_to(ROOT)} ({path.stat().st_size / 1024:.0f} kB)")


def load(name):
    return json.loads((RES / f"{name}.json").read_text())
