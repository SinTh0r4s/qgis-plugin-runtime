"""
this code is executed with the python interpreter of the system-wide QGIS installation to acquire necessary information
"""

import json, sys
from importlib.util import find_spec
from pathlib import Path


# find_spec only locates packages, so this stays fast
specs = [find_spec(name) for name in ("qgis", "PyQt6", "osgeo")]
folders = [str(Path(spec.origin).parent.parent) for spec in specs if spec and spec.origin]
print(json.dumps({
    "version": f"{sys.version_info.major}.{sys.version_info.minor}",
    "folders": folders if specs[0] and specs[1] else [],
}))
