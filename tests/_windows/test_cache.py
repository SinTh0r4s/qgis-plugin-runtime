from __future__ import annotations

from collections.abc import Callable
from pathlib import Path
from typing import Literal

import pytest
from pydantic import AnyUrl
from typani import Err, Ok, Result

from qgis_plugin_runtime._version import Version
from qgis_plugin_runtime._windows._binaries import BinaryError, BinaryProvider
from qgis_plugin_runtime._windows._cache import Cache, UnableToProvide
from qgis_plugin_runtime._windows._models import DistributionOption, DistributionOptions

QGIS_4_2 = Version(major=4, minor=2, micro=0)
QGIS_4_3 = Version(major=4, minor=3, micro=0)
QGIS_4_4 = Version(major=4, minor=4, micro=0)
PYTHON = Version(major=3, minor=12, micro=0)
URI = AnyUrl("https://example.com/qgis.msi")

type Use = Callable[[Cache], Result[Path, UnableToProvide]]


def installing_provider(_uri: AnyUrl, _target: Path) -> Result[Literal["stored-in-target"], BinaryError]:
    return Ok("stored-in-target")


def failing_provider(_uri: AnyUrl, _target: Path) -> Result[Literal["stored-in-target"], BinaryError]:
    return Err(BinaryError(summary="Broken", details="Some details"))


def create_cache(path: Path, provider: BinaryProvider, *versions: Version) -> Cache:
    options = {v: DistributionOption(qgis_version=v, python_version=PYTHON, uri=URI) for v in versions}
    return Cache(
        path, binary_provider=provider, distribution_options=DistributionOptions(comment="", qgis_options=options)
    )


def use_pinned(cache: Cache) -> Result[Path, UnableToProvide]:
    return cache.use_pinned(QGIS_4_2)


def use_custom(cache: Cache) -> Result[Path, UnableToProvide]:
    return cache.use_custom_override(QGIS_4_2, URI)


@pytest.mark.parametrize("use", [use_pinned, use_custom, Cache.use_latest])
def test_installs_only_once(tmp_path: Path, use: Use) -> None:
    with create_cache(tmp_path, installing_provider, QGIS_4_2) as cache:
        installed = use(cache).unwrap()

    with create_cache(tmp_path, failing_provider, QGIS_4_2) as cache:
        assert use(cache).unwrap() == installed


@pytest.mark.parametrize("use", [use_pinned, use_custom, Cache.use_latest])
def test_failed_install_writes_log(tmp_path: Path, use: Use) -> None:
    error = use(create_cache(tmp_path, failing_provider, QGIS_4_2)).unwrap_err()

    [log] = tmp_path.rglob("setup_error.log")
    assert log.read_text() == "Broken\nSome details"
    assert str(log) in error.message


@pytest.mark.parametrize("use", [use_pinned, use_custom])
def test_failed_install_is_not_retried(tmp_path: Path, use: Use) -> None:
    with create_cache(tmp_path, failing_provider, QGIS_4_2) as cache:
        use(cache)

    with create_cache(tmp_path, installing_provider, QGIS_4_2) as cache:
        assert "Install failed" in use(cache).unwrap_err().message


def test_pinned_version_must_be_available(tmp_path: Path) -> None:
    error = create_cache(tmp_path, installing_provider, QGIS_4_4).use_pinned(QGIS_4_2).unwrap_err()

    assert "4.2.0 not available" in error.message


def test_latest_installs_newest_version(tmp_path: Path) -> None:
    cache = create_cache(tmp_path, installing_provider, QGIS_4_2, QGIS_4_4, QGIS_4_3)

    assert cache.use_latest().unwrap() == tmp_path / "QGIS-4.4.0"


def test_latest_prefers_newest_installed_version(tmp_path: Path) -> None:
    cache = create_cache(tmp_path, installing_provider, QGIS_4_2, QGIS_4_3, QGIS_4_4)
    cache.use_pinned(QGIS_4_3)
    cache.use_pinned(QGIS_4_2)

    assert cache.use_latest().unwrap() == tmp_path / "QGIS-4.3.0"


def test_latest_needs_a_configured_version(tmp_path: Path) -> None:
    assert (
        create_cache(tmp_path, installing_provider).use_latest().unwrap_err().message
        == "No QGIS distribution configured"
    )


def test_unchanged_cache_is_not_written(tmp_path: Path) -> None:
    with create_cache(tmp_path, installing_provider, QGIS_4_2):
        pass

    assert not list(tmp_path.iterdir())
