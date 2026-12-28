"""This file is executed every time the venv is loaded. It provides runtime dependencies to run QGIS plugins standalone"""

import sys


def setup() -> None:
    # only import what is required for fast execution. This code is run every single time the venv is set up after all
    if sys.platform == "win32":
        from qgis_plugin_runtime._windows import setup_windows

        setup_windows()
    else:
        raise NotImplemented


setup()
