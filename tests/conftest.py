"""Load the integration modules without Home Assistant installed (small stubs only)."""
import importlib.util
import sys
import types
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent / "custom_components" / "stove_tpi"
CLOCK = {"now": datetime(2026, 12, 5, 12, 0, tzinfo=timezone.utc)}


def _install_stubs():
    for name in ("homeassistant", "homeassistant.util", "homeassistant.util.dt"):
        sys.modules.setdefault(name, types.ModuleType(name))
    dt = sys.modules["homeassistant.util.dt"]
    dt.utcnow = lambda: CLOCK["now"]
    dt.parse_datetime = lambda s: datetime.fromisoformat(s) if s else None
    dt.start_of_local_day = lambda: CLOCK["now"].replace(hour=0, minute=0, second=0, microsecond=0)
    sys.modules["homeassistant.util"].dt = dt


def load(name):
    _install_stubs()
    if "stove" not in sys.modules:
        pkg = types.ModuleType("stove")
        pkg.__path__ = [str(ROOT)]
        sys.modules["stove"] = pkg
    full = f"stove.{name}"
    if full not in sys.modules:
        spec = importlib.util.spec_from_file_location(full, ROOT / f"{name}.py")
        mod = importlib.util.module_from_spec(spec)
        sys.modules[full] = mod
        spec.loader.exec_module(mod)
    return sys.modules[full]


def advance(seconds):
    CLOCK["now"] += timedelta(seconds=seconds)
