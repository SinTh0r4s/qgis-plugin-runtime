import sys
from contextlib import AbstractContextManager
from pathlib import Path
from types import TracebackType
from typing import Final, Literal, Self, override

from filelock import FileLock
from poltergeist import Err, Ok, Result
from pydantic import AnyUrl

from qgis_plugin_runtime._version import Version
from qgis_plugin_runtime._windows._binaries import (
    DownloadFailedError,
    UnpackingFailedError,
    binaries_from_msi,
)
from qgis_plugin_runtime._windows._models import (
    CacheStatus,
    DistributionOption,
    FailedCustom,
    FailedDefault,
    ProvidedCustom,
    ProvidedDefault,
    custom_distribution_hash,
    load_cache_status,
    write_cache_status,
)

_CACHE_STATUS_FILENAME: Final[str] = ".qgis-cache"


class UnableToProvideError(Exception):
    def __init__(self, message: str) -> None:
        self.message = message


class VersionNotInstalledError(Exception):
    pass


class AlreadyInstalledError(Exception):
    pass


class NotUsedAsContextManagerError(Exception):
    def __init__(self) -> None:
        super().__init__("Class Cache MUST be used as context manager!")


class Cache(AbstractContextManager["Cache"]):
    def __init__(
        self,
        path: Path,
        python_version: Version | Literal["auto-detect"] = "auto-detect",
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
        self._path: Final[Path] = path
        self._lock: Final[FileLock] = FileLock(path / "qgis_cache.lock")
        self._cache_status: CacheStatus | None = None
        self._initial_cache_hash: str = ""

    @override
    def __enter__(self) -> Self:
        self._lock.acquire()
        status_file = self._path / _CACHE_STATUS_FILENAME
        self._cache_status = (
            load_cache_status(status_file) if status_file.exists() else CacheStatus()
        )
        self._initial_cache_hash = self._cache_status.hash()
        return self

    @override
    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc_value: BaseException | None,
        traceback: TracebackType | None,
    ) -> None:
        if self._cache_status is None:
            raise NotUsedAsContextManagerError
        if self._initial_cache_hash != self._cache_status.hash():
            write_cache_status(self._path / _CACHE_STATUS_FILENAME, self._cache_status)
        self._lock.release()

    def use_custom_override(
        self, qgis_version: Version, uri: AnyUrl
    ) -> Result[Path | Literal["not-installed"], UnableToProvideError]:
        if self._cache_status is None:
            raise NotUsedAsContextManagerError
        key = custom_distribution_hash(qgis_version, uri)
        if key in self._cache_status.custom:
            distro = self._cache_status.custom[key]
            if distro.type == "provided":
                return Ok(distro.path)
            return Err(
                UnableToProvideError(f"Install failed. See log: {distro.error_log}")
            )
        return Ok("not-installed")

    def use_pinned_version(
        self, qgis_version: Version
    ) -> Result[Path | Literal["not-installed"], UnableToProvideError]:
        if self._cache_status is None:
            raise NotUsedAsContextManagerError
        if qgis_version in self._cache_status.default:
            distro = self._cache_status.default[qgis_version]
            if distro.type == "provided":
                return Ok(distro.path)
            return Err(
                UnableToProvideError(f"Install failed. See log: {distro.error_log}")
            )
        return Ok("not-installed")

    def use_latest(
        self,
    ) -> Result[Path | Literal["not-installed"], UnableToProvideError]:
        if self._cache_status is None:
            raise NotUsedAsContextManagerError
        provided = {
            distro.qgis_version: distro
            for distro in self._cache_status.default.values()
            if distro.type == "provided"
        }
        if len(provided) == 0:
            return Ok("not-installed")
        selected = max(distro.qgis_version for distro in provided.values())
        return Ok(provided[selected].path)

    def install_default(
        self, option: DistributionOption
    ) -> Result[Path, UnableToProvideError]:
        if self._cache_status is None:
            raise NotUsedAsContextManagerError

        target = self._path / f"QGIS-{option.qgis_version}"
        result_error = binaries_from_msi(option.uri, target).err()
        match result_error:
            case DownloadFailedError():
                error_log = target / "setup_error.log"
                error_log.write_text(
                    f"Download failed: {result_error.args[0]}", encoding="utf-8"
                )
                self._cache_status.default[option.qgis_version] = FailedDefault(
                    qgis_version=option.qgis_version,
                    python_version=option.python_version,
                    error_log=error_log,
                )
                return Err(
                    UnableToProvideError(f"Download failed. See log: {error_log}")
                )
            case UnpackingFailedError():
                error_log = target / "setup_error.log"
                log = f"Unpacking failed: {result_error.message}"
                if result_error.log_file_content:
                    log += f"\n\nMSI unpacking log:\n{result_error.log_file_content}"
                error_log.write_text(log, encoding="utf-8")
                self._cache_status.default[option.qgis_version] = FailedDefault(
                    qgis_version=option.qgis_version,
                    python_version=option.python_version,
                    error_log=error_log,
                )
                return Err(
                    UnableToProvideError(f"MSI unpacking failed. See log: {error_log}")
                )
            case None:
                self._cache_status.default[option.qgis_version] = ProvidedDefault(
                    qgis_version=option.qgis_version,
                    python_version=option.python_version,
                    path=target,
                )
                return Ok(target)

    def install_custom(
        self, qgis_version: Version, uri: AnyUrl
    ) -> Result[Path, UnableToProvideError]:
        if self._cache_status is None:
            raise NotUsedAsContextManagerError

        key = custom_distribution_hash(qgis_version, uri)
        # There is an incredibly unlike chance that collisions will mess with existing other installs, but the chance is
        # so low I accept it. Most users won't even install a single custom distro.
        target = self._path / f"QGIS-{hex(key)[0:8]}"
        result_error = binaries_from_msi(uri, target).err()
        match result_error:
            case DownloadFailedError():
                error_log = target / "setup_error.log"
                error_log.write_text(
                    f"Download failed: {result_error.args[0]}", encoding="utf-8"
                )
                self._cache_status.custom[key] = FailedCustom(
                    qgis_version=qgis_version, uri=uri, error_log=error_log
                )
                return Err(
                    UnableToProvideError(f"Download failed. See log: {error_log}")
                )
            case UnpackingFailedError():
                error_log = target / "setup_error.log"
                log = f"Unpacking failed: {result_error.message}"
                if result_error.log_file_content:
                    log += f"\n\nMSI unpacking log:\n{result_error.log_file_content}"
                error_log.write_text(log, encoding="utf-8")
                self._cache_status.custom[key] = FailedCustom(
                    qgis_version=qgis_version, uri=uri, error_log=error_log
                )
                return Err(
                    UnableToProvideError(f"MSI unpacking failed. See log: {error_log}")
                )
            case None:
                self._cache_status.custom[key] = ProvidedCustom(
                    qgis_version=qgis_version, uri=uri, path=target
                )
                return Ok(target)
