"""This file is executed every time the venv is loaded. It provides runtime dependencies to run QGIS plugins standalone"""

import sys

from qgis_plugin_runtime._pyproject import load_config

# TODO: - tests
#       - python version checks


def setup() -> None:
    config = load_config()
    # only import what is required for fast execution. This code is run every single time the venv is set up after all
    if sys.platform == "win32":
        from qgis_plugin_runtime._windows import setup_windows  # noqa: PLC0415

        setup_windows(config)
    else:
        raise NotImplementedError


setup()
