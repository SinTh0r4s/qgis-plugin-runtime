from __future__ import annotations

import subprocess
import tempfile

# import urllib.request
from pathlib import Path
from typing import TYPE_CHECKING, Final, Literal

from poltergeist import Err, Ok, Result

if TYPE_CHECKING:
    from pydantic import AnyUrl

# TODO: use twdm instead. no spinner needed
# from rich.console import Console
# from rich.progress import wrap_file


# def _real_download(uri: str, target: Path) -> None:
#    target.parent.mkdir(parents=True, exist_ok=True)
#    partial = target.with_name(target.name + ".part")

#    with urllib.request.urlopen(uri) as response:
#        size = int(response.headers.get("Content-Length", 0))
#        with (
#            wrap_file(
#                response,
#                total=size,
#                description="Downloading QGIS",
#                console=Console(stderr=True),
#            ) as source,
#            partial.open("wb") as file,
#        ):
#            shutil.copyfileobj(source, file, length=1024 * 1024)

#    partial.replace(target)


def _download(uri: AnyUrl) -> Result[Path, Exception]:
    # TODO: implement actual download into tempfile
    target = Path(r"C:\Users\Sinthoras\Downloads\QGIS-OSGeo4W-4.4.0-1.msi")
    print(f"Ignoring {uri} and using {target} instead")  # noqa: T201
    return Ok(target)


class _UnpackCanceledError(Exception):
    message: Final[str] = "QGIS setup was cancelled"


class _UnpackError(Exception):
    def __init__(self, log_file: Path) -> None:
        self.log_file_content: Final[str] = log_file.read_text(encoding="utf-8")


def _unpack(
    msi: Path, target: Path
) -> Result[None, _UnpackCanceledError | _UnpackError | NotImplementedError]:
    with tempfile.TemporaryDirectory() as tmpdir:
        # MSI has a hard path length limit. tempfile always works as it is short enough so we unpack it there and move
        # the resulting files into the final location after
        unpack_cache = Path(tmpdir)
        log_file = unpack_cache / "qgis-unpack.log"
        result = subprocess.run(  # noqa: S603
            f'msiexec /a "{msi.resolve()}" /qb- TARGETDIR="{unpack_cache.resolve()}" /l*v "{log_file.resolve()}"',
            check=False,
        )
        if result.returncode == 1602:  # noqa: PLR2004
            return Err(_UnpackCanceledError())
        if result.returncode != 0:
            return Err(_UnpackError(log_file))

        # select the version folder prefix
        folders = [entry for entry in unpack_cache.iterdir() if entry.is_dir()]
        if len(folders) != 1:
            msg = 'QGIS installs one "QGIS <VERSION>" prefix folder. If multiple are detected, they probably changed their setup. This is not supported!'
            return Err(NotImplementedError(msg))
        prefixed_target = folders[0]

        target.mkdir(parents=True, exist_ok=True)
        for entry in prefixed_target.iterdir():
            entry.rename(target / entry.name)
        return Ok(None)


class DownloadFailedError(Exception):
    pass


class UnpackingFailedError(Exception):
    def __init__(self, message: str, log_file_content: str | None = None) -> None:
        self.message: Final[str] = message
        self.log_file_content: Final[str | None] = log_file_content


def binaries_from_msi(
    uri: AnyUrl, target: Path
) -> Result[Literal["stored-in-target"], DownloadFailedError | UnpackingFailedError]:
    msi = _download(uri)
    if msi.err():
        return Err(DownloadFailedError(str(msi.err())))
    result_error = _unpack(msi.unwrap(), target).err()
    match result_error:
        case _UnpackCanceledError():
            return Err(UnpackingFailedError(result_error.message))
        case _UnpackError():
            return Err(UnpackingFailedError("", result_error.log_file_content))
        case NotImplementedError():
            return Err(UnpackingFailedError(result_error.args[0]))
        case None:
            pass
    # msi.unlink(missing_ok=True)  # TODO: add again once actual download happens
    return Ok("stored-in-target")
