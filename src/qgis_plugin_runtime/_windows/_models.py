from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import TYPE_CHECKING, Annotated, Literal

from pydantic import AnyUrl, BaseModel, Field

from qgis_plugin_runtime._dict_stored_as_list import DictStoredAsList, HasPrimaryKey
from qgis_plugin_runtime._version import Version

if TYPE_CHECKING:
    from collections.abc import Hashable


class DistributionOption(BaseModel, HasPrimaryKey):
    qgis_version: Version
    python_version: Version
    uri: AnyUrl

    @property
    def primary_key(self) -> Hashable:
        return self.qgis_version


class DistributionOptions(BaseModel):
    comment: str
    qgis_options: DictStoredAsList[Version, DistributionOption]


def load_distribution_options(path: Path) -> DistributionOptions:  # pragma: no cover - only library configuration
    return DistributionOptions.model_validate(json.loads(path.read_text(encoding="utf-8")))


class _Default(BaseModel, HasPrimaryKey):
    qgis_version: Version
    python_version: Version

    @property
    def primary_key(self) -> Hashable:
        return self.qgis_version


class ProvidedDefault(_Default):
    type: Literal["provided"] = Field(default="provided", init=False)
    path: Path


class FailedDefault(_Default):
    type: Literal["failed"] = Field(default="failed", init=False)
    error_log: Path


def custom_distribution_hash(qgis_version: Version, uri: AnyUrl) -> int:
    return hash((qgis_version, uri))


class _Custom(BaseModel, HasPrimaryKey):
    qgis_version: Version
    # user is responsible to maintain compatible python versions
    uri: AnyUrl

    @property
    def primary_key(self) -> Hashable:
        return custom_distribution_hash(self.qgis_version, self.uri)


class ProvidedCustom(_Custom):
    type: Literal["provided"] = Field(default="provided", init=False)
    path: Path


class FailedCustom(_Custom):
    type: Literal["failed"] = Field(default="failed", init=False)
    error_log: Path


class CacheStatus(BaseModel):
    default: DictStoredAsList[Version, Annotated[ProvidedDefault | FailedDefault, Field(discriminator="type")]] = Field(
        default_factory=dict
    )
    custom: DictStoredAsList[int, Annotated[ProvidedCustom | FailedCustom, Field(discriminator="type")]] = Field(
        default_factory=dict
    )

    def hash(self) -> str:
        data = json.dumps(
            self.model_dump_json(),
            sort_keys=True,
            separators=(",", ":"),
        )
        return hashlib.sha256(data.encode("utf-8")).hexdigest()


def load_cache_status(path: Path) -> CacheStatus:  # pragma: no cover - only library configuration
    return CacheStatus.model_validate(json.loads(path.read_text(encoding="utf-8")))


def write_cache_status(path: Path, status: CacheStatus) -> None:  # pragma: no cover - only library configuration
    path.write_text(status.model_dump_json(indent=4), encoding="utf-8")
