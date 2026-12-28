"""This file is executed every time the venv is loaded. It provides runtime dependencies to run QGIS plugins standalone"""

import ctypes
import os
import site
import sys
from pathlib import Path
from typing import Literal

from platformdirs import user_cache_path
from pydantic import AnyUrl

from qgis_plugin_runtime._pyproject import PyProjectTable, QgisVersionPin
from qgis_plugin_runtime._version import Version
from qgis_plugin_runtime._windows._cache import Cache
from qgis_plugin_runtime._windows._models import (
    DistributionOptions,
    load_distribution_options,
)


def _load_distribution_options() -> DistributionOptions:
    return load_distribution_options(
        Path(__file__).parent / "distribution_options.json"
    )


def _provide_binaries(config: PyProjectTable) -> Path | Literal["failed"]:  # noqa: C901
    def use_pinned(cache: Cache, qgis_version: Version) -> Path | Literal["failed"]:
        path_result = cache.use_pinned_version(qgis_version)
        if (err := path_result.err()) is not None:
            print(err.message, file=sys.stderr)  # noqa: T201
            return "failed"
        path = path_result.unwrap()
        if path == "not-installed":
            options = _load_distribution_options()
            if qgis_version not in options.qgis_options:
                print(  # noqa: T201
                    f"Requested QGIS version {qgis_version} not available (yet). Consider a URI override",
                    file=sys.stderr,
                )
                return "failed"
            path_result = cache.install_default(options.qgis_options[qgis_version])
            if (err := path_result.err()) is not None:
                print(err.message, file=sys.stderr)  # noqa: T201
                return "failed"
            path = path_result.unwrap()
        return path

    def use_custom(
        cache: Cache, qgis_version: Version, uri: AnyUrl
    ) -> Path | Literal["failed"]:
        path_result = cache.use_custom_override(qgis_version, uri)
        if (err := path_result.err()) is not None:
            print(err.message, file=sys.stderr)  # noqa: T201
            return "failed"
        path = path_result.unwrap()
        if path == "not-installed":
            path_result = cache.install_custom(qgis_version, uri)
            if (err := path_result.err()) is not None:
                print(err.message, file=sys.stderr)  # noqa: T201
                return "failed"
            path = path_result.unwrap()
        return path

    def use_latest(cache: Cache) -> Path | Literal["failed"]:
        path_result = cache.use_latest()
        if (err := path_result.err()) is not None:
            print(err.message, file=sys.stderr)  # noqa: T201
            return "failed"
        path = path_result.unwrap()
        if path == "not-installed":
            options = _load_distribution_options()
            if len(options.qgis_options) == 0:
                print("No QGIS distribution configured")  # noqa: T201
                return "failed"
            selected_qgis_version = max(
                option.qgis_version for option in options.qgis_options.values()
            )
            path_result = cache.install_default(
                options.qgis_options[selected_qgis_version]
            )
            if (err := path_result.err()) is not None:
                print(err.message, file=sys.stderr)  # noqa: T201
                return "failed"
            path = path_result.unwrap()
        return path

    cache_path = (
        Path(__file__).parent / "qgis_cache"
        if config.cache_scope == "venv"
        else user_cache_path("qgis-plugin-runtime", appauthor=False)
    )
    cache_path.mkdir(parents=True, exist_ok=True)
    with Cache(cache_path) as cache:
        if isinstance(config.qgis_pin, Version):
            return use_pinned(cache, config.qgis_pin)
        if isinstance(config.qgis_pin, QgisVersionPin):
            if config.qgis_pin.uri is None:
                return use_pinned(cache, config.qgis_pin.qgis_version)
            return use_custom(
                cache, config.qgis_pin.qgis_version, config.qgis_pin.uri
            )
        return use_latest(cache)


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


def setup_windows(config: PyProjectTable) -> None:
    qgis = _provide_binaries(config)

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
