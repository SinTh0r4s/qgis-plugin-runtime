"""This file is executed every time the venv is loaded. It provides runtime dependencies to run QGIS plugins standalone"""

# pragma: exclude file - only platform filter and entry point

from __future__ import annotations

import sys
from pathlib import Path

from typani import Err

from qgis_plugin_runtime._pyproject import load_config


def setup() -> None:
    result = load_config(Path.cwd())
    if isinstance(result, Err):
        print(result.err.message, file=sys.stderr)  # noqa: T201
        return
    config = result.unwrap()
    # only import what is required for fast execution. This code is run every single time the venv is set up after all
    if sys.platform == "win32":
        from qgis_plugin_runtime._windows import setup_windows  # noqa: PLC0415

        setup_windows(config)
    else:
        print("[qgis-plugin-runtime] Unix systems are not supported. QGIS setup skipped.")  # noqa: T201


def _is_uv_query() -> bool:
    """Purely cosmetic: uv inspects new environments with a hidden Python, where nobody would see the progress bar."""
    return any("get_interpreter_info" in argument for argument in sys.orig_argv)


if not _is_uv_query():
    setup()
