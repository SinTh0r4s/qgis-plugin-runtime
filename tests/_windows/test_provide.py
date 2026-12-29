from __future__ import annotations

import tomllib
from contextlib import nullcontext
from typing import TYPE_CHECKING, override

from typani import Ok, Result

from qgis_plugin_runtime._pyproject import PyProjectTable
from qgis_plugin_runtime._windows._cache import CacheABC, UnableToProvide
from qgis_plugin_runtime._windows._provide import provide_binaries

if TYPE_CHECKING:
    from pathlib import Path

    from pydantic import AnyUrl

    from qgis_plugin_runtime._version import Version


class FakeCache(CacheABC):
    """Returns a path that names the cache folder and the call."""

    def __init__(self, path: Path) -> None:
        self._path = path

    @override
    def use_pinned(self, qgis_version: Version) -> Result[Path, UnableToProvide]:
        return Ok(self._path / f"pinned {qgis_version}")

    @override
    def use_latest(self) -> Result[Path, UnableToProvide]:
        return Ok(self._path / "latest")

    @override
    def use_custom_override(self, qgis_version: Version, uri: AnyUrl) -> Result[Path, UnableToProvide]:
        return Ok(self._path / f"custom {qgis_version} from {uri.host}")


def provide(cache_path: Path, pyproject: str) -> Path:
    config = PyProjectTable.model_validate(tomllib.loads(pyproject)["tool"]["qgis-plugin-runtime"])
    return provide_binaries(cache_path, config, cache_provider=lambda path: nullcontext(FakeCache(path))).unwrap()


def test_no_config(tmp_path: Path) -> None:
    pyproject = """
        [tool.qgis-plugin-runtime]
    """

    assert provide(tmp_path, pyproject) == tmp_path / "latest"


def test_simple_pin(tmp_path: Path) -> None:
    pyproject = """
        [tool.qgis-plugin-runtime]
        qgis-pin = "4.2.0"
    """

    assert provide(tmp_path, pyproject) == tmp_path / "pinned 4.2.0"


def test_subtable_pin(tmp_path: Path) -> None:
    pyproject = """
        [tool.qgis-plugin-runtime.qgis-pin]
        qgis-version = "4.2.0"
    """

    assert provide(tmp_path, pyproject) == tmp_path / "pinned 4.2.0"


def test_uri_override(tmp_path: Path) -> None:
    pyproject = """
        [tool.qgis-plugin-runtime.qgis-pin]
        qgis-version = "4.2.0"
        uri = "https://example.com/qgis.msi"
    """

    assert provide(tmp_path, pyproject) == tmp_path / "custom 4.2.0 from example.com"
