"""I'll be honsest: this file is 100% vibe-coded. Adds all QGIS 4 releases to distribution_options.json"""

# ruff: noqa: T201 - prints its progress

from __future__ import annotations

import re
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import TYPE_CHECKING, Final, cast
from urllib.request import urlopen

from pydantic import AnyUrl
from typani import Err, Ok, Result, propagate

# The package is not installed in the venv, see [tool.uv] in pyproject.toml
sys.path.insert(0, str(Path(__file__).parent / "src"))

from qgis_plugin_runtime._version import Version
from qgis_plugin_runtime._windows._binaries import BinaryError, binaries_from_msi
from qgis_plugin_runtime._windows._models import DistributionOption, DistributionOptions, load_distribution_options

if TYPE_CHECKING:
    from http.client import HTTPResponse

_RELEASES_PAGE: Final[str] = "https://qgis.org/downloads-list/"
_DOWNLOAD_FOLDER: Final[str] = "https://qgis.org/downloads/"
_OPTIONS_FILE: Final[Path] = Path(__file__).parent / "src/qgis_plugin_runtime/_windows/distribution_options.json"

# QGIS-OSGeo4W-<version>-<packaging attempt>.msi. Grids, Qt6 and weekly installers are named differently.
_MSI_PATTERN: Final[re.Pattern[str]] = re.compile(r"QGIS-OSGeo4W-(4\.\d+\.\d+)-(\d+)\.msi")


def find_releases(page: str) -> dict[Version, AnyUrl]:
    """Return the latest packaging attempt of every QGIS 4 version, oldest version first."""
    attempts: dict[Version, int] = {}
    for match in _MSI_PATTERN.finditer(page):
        version = Version.model_validate(match[1])
        attempts[version] = max(int(match[2]), attempts.get(version, 0))
    return {
        version: AnyUrl(f"{_DOWNLOAD_FOLDER}QGIS-OSGeo4W-{version}-{attempts[version]}.msi")
        for version in sorted(attempts)
    }


@propagate
def detect_python_version(uri: AnyUrl) -> Result[Version, BinaryError]:
    """Unpack the .msi into a temporary folder and ask the Python in there for its version."""
    try:
        with tempfile.TemporaryDirectory() as folder:
            qgis = Path(folder) / "QGIS"
            _ = binaries_from_msi(uri, qgis).unwrap()
            [python] = qgis.glob("apps/Python3*/python.exe")
            output = subprocess.run([python, "--version"], check=True, capture_output=True, text=True).stdout  # noqa: S603
            return Ok(Version.model_validate(output.removeprefix("Python ").strip()))
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        return Err(BinaryError(summary="Failed to detect the Python version", details=str(error)))


def save(options: DistributionOptions) -> None:
    options.qgis_options = dict(sorted(options.qgis_options.items()))
    _ = _OPTIONS_FILE.write_text(options.model_dump_json(indent=2) + "\n", encoding="utf-8")


def main() -> int:
    with cast("HTTPResponse", urlopen(_RELEASES_PAGE, timeout=30)) as response:
        releases = find_releases(response.read().decode("utf-8"))
    if not releases:
        print(f"No QGIS 4 installers found on {_RELEASES_PAGE}. Did the page change?", file=sys.stderr)
        return 1

    options = load_distribution_options(_OPTIONS_FILE)
    known = {option.uri for option in options.qgis_options.values()}
    missing = {version: uri for version, uri in releases.items() if uri not in known}
    print(f"{len(missing)} of {len(releases)} QGIS versions are missing or outdated")

    failed: list[Version] = []
    for version, uri in missing.items():
        result = detect_python_version(uri)
        if isinstance(result, Err):
            failed.append(version)
            print(f"Skipped QGIS {version}: {result.err.summary}\n{result.err.details or ''}", file=sys.stderr)
            continue
        python_version = result.unwrap()
        options.qgis_options[version] = DistributionOption(qgis_version=version, python_version=python_version, uri=uri)
        save(options)  # after every version, so that a restart continues here
        print(f"Added QGIS {version} with Python {python_version}")

    if failed:
        print(f"Failed: {', '.join(map(str, failed))}. Start the script again to retry them.", file=sys.stderr)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
