from __future__ import annotations

import pytest
from pydantic import ValidationError

from qgis_plugin_runtime._version import Version


def test_parses_string() -> None:
    assert Version.model_validate("4.2.1") == Version(major=4, minor=2, micro=1)


@pytest.mark.parametrize("value", ["", "4.2", "4.2.1.0", "4.2.x", 4.2])
def test_rejects_invalid_value(value: object) -> None:
    with pytest.raises(ValidationError, match="must be a version in quotes"):
        Version.model_validate(value)


def test_converts_to_string() -> None:
    assert str(Version(major=4, minor=2, micro=1)) == "4.2.1"


def test_serializes_to_string() -> None:
    assert Version(major=4, minor=2, micro=1).model_dump() == "4.2.1"


@pytest.mark.parametrize(
    ("older", "newer"),
    [
        ("3.9.9", "4.0.0"),
        ("4.2.9", "4.3.0"),
        ("4.2.1", "4.2.2"),
        ("4.9.0", "4.10.0"),  # compared as numbers, not as text
    ],
)
def test_orders_versions_as_numbers(older: str, newer: str) -> None:
    assert Version.model_validate(older) < Version.model_validate(newer)


def test_rejects_comparison_with_other_types() -> None:
    with pytest.raises(TypeError, match="another Version"):
        _ = Version(major=4, minor=2, micro=1) < "4.2.1"


def test_equal_versions_have_equal_hashes() -> None:
    version = Version(major=4, minor=2, micro=1)
    same_version = Version(major=4, minor=2, micro=1)
    assert hash(version) == hash(same_version)
