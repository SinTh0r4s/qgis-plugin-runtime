from __future__ import annotations

from pathlib import Path

from pydantic import AnyUrl

from qgis_plugin_runtime._version import Version
from qgis_plugin_runtime._windows._models import (
    CacheStatus,
    DistributionOption,
    DistributionOptions,
    ProvidedCustom,
    ProvidedDefault,
    custom_distribution_hash,
)

QGIS = Version(major=4, minor=2, micro=0)
PYTHON = Version(major=3, minor=12, micro=0)
URI = AnyUrl("https://example.com/qgis.msi")


def test_distribution_options_are_stored_by_version() -> None:
    option = DistributionOption(qgis_version=QGIS, python_version=PYTHON, uri=URI)
    options = DistributionOptions.model_validate({"comment": "", "qgis_options": [option]})

    assert options.qgis_options == {QGIS: option}


def test_custom_installs_are_stored_by_version_and_uri() -> None:
    install = ProvidedCustom(qgis_version=QGIS, uri=URI, path=Path("qgis"))
    status = CacheStatus.model_validate({"custom": [install]})

    assert status.custom == {custom_distribution_hash(QGIS, URI): install}


def test_hash_changes_with_content() -> None:
    install = ProvidedDefault(qgis_version=QGIS, python_version=PYTHON, path=Path("qgis"))

    assert CacheStatus(default={QGIS: install}).hash() == CacheStatus(default={QGIS: install}).hash()
    assert CacheStatus(default={QGIS: install}).hash() != CacheStatus().hash()
