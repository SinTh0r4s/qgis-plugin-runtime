from __future__ import annotations

import shutil
import subprocess
import tempfile
from collections.abc import Callable

# import urllib.request
from pathlib import Path
from typing import TYPE_CHECKING, Literal

from pydantic import BaseModel
from typani import Err, Ok, Result, propagate

from qgis_plugin_runtime._function_interface import implements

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


class BinaryError(BaseModel):
    summary: str
    details: str | None = None


def _download(uri: AnyUrl, store_in: Path) -> Result[Path, BinaryError]:
    # TODO: implement actual download into tempfile
    target = Path(r"C:\Users\Sinthoras\Downloads\QGIS-OSGeo4W-4.4.0-1.msi")
    print(f"Ignoring {uri}, {store_in} and using {target} instead")  # noqa: T201
    return Ok(target)
    # return Err(BinaryError(summary="Failed to download QGIS .msi distributable"))


def _unpack(msi: Path, unpack_cache: Path) -> Result[Path, BinaryError]:
    # MSI has a hard path length limit. Make sure the unpack_cache has a sufficiently short path!
    log_file = unpack_cache / "qgis-unpack.log"
    result = subprocess.run(  # noqa: S603
        f'msiexec /a "{msi.resolve()}" /qb- TARGETDIR="{unpack_cache.resolve()}" /l*v "{log_file.resolve()}"',
        check=False,
    )
    if result.returncode == 1602:  # noqa: PLR2004
        return Err(BinaryError(summary="QGIS .msi unpacking was cancelled"))
    if result.returncode != 0:
        return Err(
            BinaryError(
                summary="QGIS .msi unpacking failed",
                details=f"Log from msiexec:\n{log_file.read_text(encoding='utf-8')}",
            )
        )

    # select the version folder prefix
    folders = [entry for entry in unpack_cache.iterdir() if entry.is_dir()]
    if len(folders) != 1:
        return Err(
            BinaryError(
                summary="QGIS .msi was unpacked, but the content is unknown",
                details='QGIS installs one "QGIS <VERSION>" prefix folder. If multiple are detected, QGIS changed their setup!',
            )
        )
    return Ok(folders[0])


type BinaryProvider = Callable[
    [AnyUrl, Path], Result[Literal["stored-in-target"], BinaryError]
]


@propagate
@implements[BinaryProvider]
def binaries_from_msi(
    uri: AnyUrl, target: Path
) -> Result[Literal["stored-in-target"], BinaryError]:
    with tempfile.TemporaryDirectory() as tmpdir:
        tmp = Path(tmpdir)
        msi = _download(uri, tmp).unwrap()
        binaries = _unpack(msi, tmp).unwrap()
        if target.exists():
            shutil.rmtree(target)
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(binaries, target)
    return Ok("stored-in-target")
