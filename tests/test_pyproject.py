from __future__ import annotations

from typing import TYPE_CHECKING

import pytest

from qgis_plugin_runtime._pyproject import (
    PyProjectTable,
    QgisVersionPin,
    find_pyproject_file,
    load_config,
    load_pyproject_table,
)
from qgis_plugin_runtime._version import Version

if TYPE_CHECKING:
    from pathlib import Path


@pytest.fixture
def pyproject(tmp_path: Path) -> Path:
    """Path of a pyproject.toml in an empty folder. Each test writes its own content."""
    return tmp_path / "pyproject.toml"


def test_missing_table_gives_defaults(pyproject: Path) -> None:
    pyproject.write_text("")

    table = load_pyproject_table(pyproject).unwrap()

    assert table.cache_scope == "user"
    assert table.qgis_pin is None


def test_reads_options(pyproject: Path) -> None:
    pyproject.write_text("""
        [tool.qgis-plugin-runtime]
        cache-scope = "venv"
        qgis-pin = "4.2.1"
    """)

    table = load_pyproject_table(pyproject).unwrap()

    assert table.cache_scope == "venv"
    assert table.qgis_pin == Version(major=4, minor=2, micro=1)


def test_reads_pin_with_uri(pyproject: Path) -> None:
    pyproject.write_text("""
        [tool.qgis-plugin-runtime.qgis-pin]
        qgis-version = "4.2.1"
        uri = "https://example.com/qgis.msi"
    """)

    table = load_pyproject_table(pyproject).unwrap()

    assert isinstance(table.qgis_pin, QgisVersionPin)
    assert table.qgis_pin.qgis_version == Version(major=4, minor=2, micro=1)
    assert str(table.qgis_pin.uri) == "https://example.com/qgis.msi"


@pytest.mark.parametrize(
    ("option", "message"),
    [
        ('color = "red"', "color: unknown option (got 'red')"),
        ('cache-scope = "global"', "cache-scope: Input should be 'user' or 'venv'"),
        ('qgis-pin = "4.2"', "must be a version in quotes"),
        ("qgis-pin = {}", "qgis-version: is required"),
    ],
)
def test_explains_invalid_option(pyproject: Path, option: str, message: str) -> None:
    pyproject.write_text(f"[tool.qgis-plugin-runtime]\n{option}")

    error = load_pyproject_table(pyproject).unwrap_err()

    assert message in error.message


def test_reports_broken_toml(pyproject: Path) -> None:
    pyproject.write_text("not toml")

    error = load_pyproject_table(pyproject).unwrap_err()

    assert error.message.startswith("Invalid pyproject.toml:")


def test_finds_file_in_parent_folder(pyproject: Path) -> None:
    pyproject.touch()
    subfolder = pyproject.parent / "src" / "plugin"

    assert find_pyproject_file(subfolder) == pyproject


def test_load_config_reads_file(pyproject: Path) -> None:
    pyproject.write_text('[tool.qgis-plugin-runtime]\ncache-scope = "venv"')

    assert load_config(pyproject.parent).unwrap().cache_scope == "venv"


def test_load_config_without_file_gives_defaults(tmp_path: Path) -> None:
    assert load_config(tmp_path).unwrap() == PyProjectTable()


def test_load_config_passes_on_error(pyproject: Path) -> None:
    pyproject.write_text("not toml")

    error = load_config(pyproject.parent).unwrap_err()

    assert error.message.startswith("Invalid pyproject.toml:")
