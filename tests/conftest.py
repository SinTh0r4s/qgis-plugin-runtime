"""The .pth file imports the package before coverage starts, so make the tests import it again."""

from __future__ import annotations

import sys

for name in [name for name in sys.modules if name.partition(".")[0] == "qgis_plugin_runtime"]:
    del sys.modules[name]
