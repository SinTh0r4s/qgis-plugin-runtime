from __future__ import annotations

import contextlib
import sys
from abc import ABC, abstractmethod
from collections.abc import Callable
from contextlib import AbstractContextManager
from pathlib import Path
from typing import TYPE_CHECKING, Final, Literal, Self, override

from filelock import FileLock
from pydantic import AnyUrl, BaseModel
from typani import Err, Ok, Result, propagate

from qgis_plugin_runtime._function_interface import implements
from qgis_plugin_runtime._version import Version
from qgis_plugin_runtime._windows._binaries import (
    BinaryError,
    BinaryProvider,
    binaries_from_msi,
)
from qgis_plugin_runtime._windows._models import (
    CacheStatus,
    DistributionOptions,
    FailedCustom,
    FailedDefault,
    ProvidedCustom,
    ProvidedDefault,
    custom_distribution_hash,
    load_cache_status,
    load_distribution_options,
    write_cache_status,
)

if TYPE_CHECKING:
    from collections.abc import Generator
    from types import TracebackType

_CACHE_STATUS_FILENAME: Final[str] = ".qgis-cache"


class UnableToProvide(BaseModel):
    message: str


class CacheABC(ABC):
    @abstractmethod
    def use_pinned(self, qgis_version: Version) -> Result[Path, UnableToProvide]:
        raise NotImplementedError

    @abstractmethod
    def use_latest(self) -> Result[Path, UnableToProvide]:
        raise NotImplementedError

    @abstractmethod
    def use_custom_override(self, qgis_version: Version, uri: AnyUrl) -> Result[Path, UnableToProvide]:
        raise NotImplementedError


class Cache(AbstractContextManager[CacheABC], CacheABC):
    def __init__(
        self,
        path: Path,
        python_version: Version | Literal["auto-detect"] = "auto-detect",
        binary_provider: BinaryProvider = binaries_from_msi,
        distribution_options: DistributionOptions | None = None,
    ) -> None:
        self._python_version: Final[Version] = (
            Version(
                major=sys.version_info.major,
                minor=sys.version_info.minor,
                micro=sys.version_info.micro,
            )
            if python_version == "auto-detect"
            else python_version
        )
        self._distribution_options: Final[DistributionOptions] = (
            load_distribution_options(Path(__file__).parent / "distribution_options.json")
            if distribution_options is None
            else distribution_options
        )
        self._path: Final[Path] = path
        status_file = self._path / _CACHE_STATUS_FILENAME
        self._status: CacheStatus = load_cache_status(status_file) if status_file.exists() else CacheStatus()
        self._initial_cache_hash: Final[str] = self._status.hash()
        self._binaries_from_msi: Final[BinaryProvider] = binary_provider

    @override
    def __enter__(self) -> Self:
        return self

    @override
    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc_value: BaseException | None,
        traceback: TracebackType | None,
    ) -> None:
        if self._initial_cache_hash != self._status.hash():
            write_cache_status(self._path / _CACHE_STATUS_FILENAME, self._status)

    def select_custom_override(
        self, qgis_version: Version, uri: AnyUrl
    ) -> Result[Path | Literal["not-installed"], UnableToProvide]:
        key = custom_distribution_hash(qgis_version, uri)
        if key in self._status.custom:
            distro = self._status.custom[key]
            if distro.type == "provided":
                return Ok(distro.path)
            return Err(UnableToProvide(message=f"Install failed. See log: {distro.error_log}"))
        return Ok("not-installed")

    def select_pinned_version(self, qgis_version: Version) -> Result[Path | Literal["not-installed"], UnableToProvide]:
        if qgis_version in self._status.default:
            distro = self._status.default[qgis_version]
            if distro.type == "provided":
                return Ok(distro.path)
            return Err(UnableToProvide(message=f"Install failed. See log: {distro.error_log}"))
        return Ok("not-installed")

    def select_latest_installed(
        self,
    ) -> Result[Path | Literal["not-installed"], UnableToProvide]:
        provided = {
            distro.qgis_version: distro for distro in self._status.default.values() if distro.type == "provided"
        }
        if len(provided) == 0:
            return Ok("not-installed")
        selected = max(distro.qgis_version for distro in provided.values())
        return Ok(provided[selected].path)

    def install_default(self, qgis_version: Version) -> Result[Path, UnableToProvide]:
        if qgis_version not in self._distribution_options.qgis_options:
            return Err(
                UnableToProvide(
                    message=f"Requested QGIS version {qgis_version} not available (yet). Consider a URI override"
                )
            )
        option = self._distribution_options.qgis_options[qgis_version]

        target = self._path / f"QGIS-{option.qgis_version}"
        target.mkdir(parents=True, exist_ok=True)
        match self._binaries_from_msi(option.uri, target):
            case Ok("stored-in-target"):
                self._status.default[option.qgis_version] = ProvidedDefault(
                    qgis_version=option.qgis_version,
                    python_version=option.python_version,
                    path=target,
                )
                return Ok(target)
            case Err(BinaryError(summary=summary, details=details)):
                error_log = target / "setup_error.log"
                error_log.write_text(
                    summary if details is None else f"{summary}\n{details}",
                    encoding="utf-8",
                )
                self._status.default[option.qgis_version] = FailedDefault(
                    qgis_version=option.qgis_version,
                    python_version=option.python_version,
                    error_log=error_log,
                )
                return Err(UnableToProvide(message=f"{summary}. See log for details: {error_log}"))
            case _:  # pragma: no cover
                msg = "Not reachable"
                raise AssertionError(msg)

    def install_custom(self, qgis_version: Version, uri: AnyUrl) -> Result[Path, UnableToProvide]:
        key = custom_distribution_hash(qgis_version, uri)
        # There is an incredibly unlike chance that collisions will mess with existing other installs, but the chance is
        # so low I accept it. Most users won't even install a single custom distro.
        target = self._path / f"QGIS-{hex(key)[0:8]}"
        target.mkdir(parents=True, exist_ok=True)
        match self._binaries_from_msi(uri, target):
            case Ok("stored-in-target"):
                self._status.custom[key] = ProvidedCustom(qgis_version=qgis_version, uri=uri, path=target)
                return Ok(target)
            case Err(BinaryError(summary=summary, details=details)):
                error_log = target / "setup_error.log"
                error_log.write_text(
                    summary if details is None else f"{summary}\n{details}",
                    encoding="utf-8",
                )
                self._status.custom[key] = FailedCustom(qgis_version=qgis_version, uri=uri, error_log=error_log)
                return Err(UnableToProvide(message=f"{summary}. See log for details: {error_log}"))
            case _:  # pragma: no cover
                msg = "Not reachable"
                raise AssertionError(msg)

    @propagate
    @override
    def use_pinned(self, qgis_version: Version) -> Result[Path, UnableToProvide]:
        result = self.select_pinned_version(qgis_version).unwrap()
        if isinstance(result, Path):
            return Ok(result)
        return self.install_default(qgis_version)

    @propagate
    @override
    def use_latest(self) -> Result[Path, UnableToProvide]:
        result = self.select_latest_installed().unwrap()
        if isinstance(result, Path):
            return Ok(result)
        if len(self._distribution_options.qgis_options) == 0:
            return Err(UnableToProvide(message="No QGIS distribution configured"))
        selected_qgis_version = max(option.qgis_version for option in self._distribution_options.qgis_options.values())
        return self.install_default(selected_qgis_version)

    @propagate
    @override
    def use_custom_override(self, qgis_version: Version, uri: AnyUrl) -> Result[Path, UnableToProvide]:
        result = self.select_custom_override(qgis_version, uri).unwrap()
        if isinstance(result, Path):
            return Ok(result)
        return self.install_custom(qgis_version, uri)


type CacheProvider = Callable[[Path], AbstractContextManager[CacheABC]]


@implements[CacheProvider]
@contextlib.contextmanager
def locked_cache(path: Path) -> Generator[Cache]:  # pragma: no cover - single path; always executed
    with FileLock(path / "qgis_cache.lock"), Cache(path) as cache:
        yield cache
