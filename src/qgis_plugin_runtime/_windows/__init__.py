"""This file is executed every time the venv is loaded. It provides runtime dependencies to run QGIS plugins standalone"""

import ctypes
import os
import sys
from pathlib import Path
import site
from typing import Literal


def _provide_binaries() -> Path | Literal["failed"]:
    cache = Path(__file__).parent / "binary_cache"
    cache.mkdir(parents=True, exist_ok=True)
    target = cache / "QGIS"
    success_marker = cache / ".qgis_provided"
    failure_marker = cache / ".qgis_provision_failed"

    # Fast returns. Avoid loading modules or acquiring the lock. This is the fast path run almost all the times
    if success_marker.exists():
        return target
    if failure_marker.exists():
        print(
            f"Provision of QGIS binaries failed: {failure_marker.read_text(encoding='utf-8')}",
            file=sys.stderr,
        )  # noqa: T201
        return "failed"

    from qgis_plugin_runtime._windows._binaries import conjure

    conjure(cache, target, success_marker, failure_marker)

    if success_marker.exists():
        return target
    if failure_marker.exists():
        print(
            f"Provision of QGIS binaries failed: {failure_marker.read_text(encoding='utf-8')}",
            file=sys.stderr,
        )  # noqa: T201
        return "failed"
    print(f"Provision of QGIS binaries failed for unknown reasons", file=sys.stderr)  # noqa: T201
    return "failed"


def _extend_path(dll_dirs: list[Path]) -> None:
    """Append the QGIS DLL folders to PATH, where PyQt6 and GDAL look for them.

    They go last so that "python" does not resolve to the interpreter in QGIS's bin.
    Folders with another Qt6 (MiKTeX has one) are dropped, for this process and its
    children only: PyQt6 and qgis search all of PATH and would mix the two versions.
    """
    own = [str(directory) for directory in dll_dirs]
    known = {os.path.normcase(directory) for directory in own}
    others = [
        entry
        for entry in os.environ.get("PATH", "").split(os.pathsep)
        if entry
        and os.path.normcase(entry) not in known
        and not (Path(entry) / "Qt6Core.dll").is_file()
    ]
    os.environ["PATH"] = os.pathsep.join(others + own)


def _set_variables(qgis: Path) -> None:
    """Set what python-qgis.bat sets, except PYTHONHOME, which would break the venv."""
    apps = qgis / "apps"
    qt = (apps / "qt6").as_posix()
    os.environ.update(
        OSGEO4W_ROOT=str(qgis),
        QGIS_PREFIX_PATH=(apps / "qgis").as_posix(),
        QT_PLUGIN_PATH=os.pathsep.join(
            [str(apps / "qgis" / "qtplugins"), str(apps / "qt6" / "plugins")],
        ),
        # The O4W_QT_ variables are read by apps/qt6/bin/qt.conf
        O4W_QT_PREFIX=qt,
        O4W_QT_BINARIES=f"{qt}/bin",
        O4W_QT_PLUGINS=f"{qt}/plugins",
        O4W_QT_LIBRARIES=f"{qt}/lib",
        O4W_QT_TRANSLATIONS=f"{qt}/translations",
        O4W_QT_HEADERS=f"{qt}/include",
        O4W_QT_DOC=f"{qt}/doc",
        QTWEBENGINE_RESOURCES_PATH=str(apps / "qt6" / "resources"),
        GDAL_DATA=str(apps / "gdal" / "share" / "gdal"),
        GDAL_DRIVER_PATH=str(apps / "gdal" / "lib" / "gdalplugins"),
        GDAL_FILENAME_IS_UTF8="YES",
        PROJ_DATA=str(qgis / "share" / "proj"),
        VSI_CACHE="TRUE",
        VSI_CACHE_SIZE="1000000",
    )


def setup_windows() -> None:
    qgis = _provide_binaries()

    if qgis == "failed":
        return

    lib_dirs = [
        qgis / "apps" / "qgis" / "python",
        qgis / "apps" / "Python312" / "Lib" / "site-packages",
    ]
    for folder in lib_dirs:
        site.addsitedir(str(folder.resolve()))

    dll_dirs = [
        qgis / "apps" / "qgis" / "bin",
        qgis / "apps" / "qt6" / "bin",
        qgis / "bin",
    ]
    for directory in dll_dirs:
        os.add_dll_directory(str(directory.resolve()))

    # Windows keeps one sqlite3.dll per process. The one in uv's Python lacks functions
    # QGIS needs, so "import sqlite3" before "import qgis" would fail. Load QGIS's.
    ctypes.WinDLL(str(qgis / "bin" / "sqlite3.dll"))

    _extend_path(dll_dirs)
    _set_variables(qgis)
