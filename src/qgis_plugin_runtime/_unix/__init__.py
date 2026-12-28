"""Link a QGIS that is already installed on Linux or macOS into this Python."""

import json
import os
import subprocess
import sys
from pathlib import Path
from typing import TypedDict, cast, Final

_PROBE: Final[str] = (Path(__file__).parent / "_probe.py").read_text()


class _Install(TypedDict):
    version: str
    folders: list[str]


def _candidates() -> list[tuple[Path, Path]]:
    """Return pairs of QGIS's Python and the QGIS prefix path."""
    if sys.platform == "darwin":
        apps = [app / "Contents" / "MacOS" for app in sorted(Path("/Applications").glob("QGIS*.app"))]
        return [(python, app) for app in apps for python in (app / "bin" / "python3", app / "python3")]
    return [(Path("/usr/bin/python3"), Path("/usr"))]


def _probe(python: Path) -> _Install | None:
    if not python.is_file():
        return None
    result = subprocess.run(  # noqa: S603
        [python, "-I", "-c", _PROBE],
        capture_output=True,
        text=True,
        check=False,
    )
    if result.returncode != 0:
        return None
    install = cast("_Install", json.loads(result.stdout))
    return install if install["folders"] else None


def _error(message: str) -> None:
    # stderr, because uv and basedpyright parse stdout
    print(f"qgis-plugin-sdk: {message}", file=sys.stderr)  # noqa: T201


def link_system_qgis() -> None:
    """Add the installed QGIS to sys.path, or explain what to change."""
    found = ((install, prefix) for python, prefix in _candidates() if (install := _probe(python)))
    install, prefix = next(found, (None, None))
    if install is None or prefix is None:
        _error("No QGIS 4 found. Install it first: https://qgis.org/download")
        return

    current = f"{sys.version_info.major}.{sys.version_info.minor}"
    if install["version"] != current:
        flag = " --no-managed-python" if sys.platform == "linux" else ""
        _error(
            f"QGIS uses Python {install['version']}, but this project runs on {current}. To fix it:\n"
            f"    uv python pin {install['version']}\n"
            f"    uv sync{flag}",
        )
        return

    plugins = [Path(folder) / "plugins" for folder in install["folders"]]
    plugins.append(Path("/usr/share/qgis/python/plugins"))
    existing = [str(path) for path in plugins if path.is_dir()]
    for folder in [*install["folders"], *existing]:
        if folder not in sys.path:
            sys.path.append(folder)  # after the venv's own packages, so those win
    if "QGIS_PREFIX_PATH" not in os.environ:
        os.environ["QGIS_PREFIX_PATH"] = str(prefix)