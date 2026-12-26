"""Auto-discovery: every optimizations/<name>.py that defines PASS = <class> is registered
under PASS.flag.  No central list to edit -> no merge conflicts."""
import importlib
import pkgutil
from typing import Dict, Type

from .base import OptimizationPass


def discover() -> Dict[str, Type[OptimizationPass]]:
    registry: Dict[str, Type[OptimizationPass]] = {}
    for m in pkgutil.iter_modules(__path__):
        if m.name == "base" or m.name.startswith("_"):
            continue
        cls = getattr(importlib.import_module(f"{__name__}.{m.name}"), "PASS", None)
        if cls is not None:
            registry[cls.flag] = cls
    return registry
