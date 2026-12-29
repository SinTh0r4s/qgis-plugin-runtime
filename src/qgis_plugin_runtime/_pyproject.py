from __future__ import annotations

import tomllib
from typing import TYPE_CHECKING, ClassVar, Literal

from pydantic import AnyUrl, BaseModel, ConfigDict, Field, ValidationError
from typani import Err, Ok, Result, propagate

from qgis_plugin_runtime._version import Version

if TYPE_CHECKING:
    from pathlib import Path


class QgisVersionPin(BaseModel):
    model_config: ClassVar[ConfigDict] = ConfigDict(
        alias_generator=lambda name: name.replace("_", "-"),  # qgis_version <-> qgis-version
        extra="forbid",
        frozen=True,
    )

    qgis_version: Version
    uri: AnyUrl | None = None


class PyProjectTable(BaseModel):
    model_config: ClassVar[ConfigDict] = ConfigDict(
        alias_generator=lambda name: name.replace("_", "-"),  # qgis_version <-> qgis-version
        extra="forbid",
        frozen=True,
    )

    cache_scope: Literal["user", "venv"] = Field(default="user")
    qgis_pin: QgisVersionPin | Version | None = None


class PyProjectError(BaseModel):
    message: str


def load_pyproject_table(path: Path) -> Result[PyProjectTable, PyProjectError]:
    try:
        return Ok(
            PyProjectTable.model_validate(
                tomllib.loads(path.read_text(encoding="utf-8")).get("tool", {}).get("qgis-plugin-runtime", {})
            )
        )
    except ValidationError as error:
        _messages_map = {
            "extra_forbidden": "unknown option",
            "missing": "is required",
        }

        lines = ["Invalid [tool.qgis-plugin-runtime] in pyproject.toml:"]
        for item in error.errors():
            option = ".".join(str(part) for part in item["loc"])
            message = _messages_map.get(item["type"], item["msg"])
            lines.append(f"  {option}: {message} (got {item['input']!r})")
        return Err(PyProjectError(message="\n".join(lines)))
    except Exception as error:  # noqa: BLE001# typani: ignore[TYP007]
        return Err(PyProjectError(message=f"Invalid pyproject.toml: {error}"))


def find_pyproject_file(cwd: Path) -> Path | None:
    for folder in (cwd, *cwd.parents):
        file = folder / "pyproject.toml"
        if not file.is_file():
            continue
        return file
    return None


@propagate
def load_config(cwd: Path) -> Result[PyProjectTable, PyProjectError]:
    pyproject = find_pyproject_file(cwd)
    if pyproject is not None:
        return load_pyproject_table(pyproject)
    return Ok(PyProjectTable())
