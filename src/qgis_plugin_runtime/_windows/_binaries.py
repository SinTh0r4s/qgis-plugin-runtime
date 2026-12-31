# pragma: exclude file - windows download either works or it doesn't; tested by integration test

from __future__ import annotations

import shutil
import subprocess
import tempfile
from collections.abc import Callable
from http.client import HTTPException, HTTPResponse
from pathlib import Path
from typing import TYPE_CHECKING, Final, Literal, cast
from urllib.request import urlopen

from pydantic import BaseModel
from tqdm import tqdm
from typani import Err, Ok, Result, propagate

from qgis_plugin_runtime._function_interface import implements

if TYPE_CHECKING:
    from pydantic import AnyUrl


class BinaryError(BaseModel):
    summary: str
    details: str | None = None


_BAR_FORMAT: Final[str] = "{desc}: {percentage:3.0f}%|{bar}| {n_fmt}B/{total_fmt}B [{elapsed}<{remaining}, {rate_fmt}]"


def _download(uri: AnyUrl, store_in: Path) -> Result[Path, BinaryError]:
    store_in.mkdir(parents=True, exist_ok=True)
    target = store_in / Path(uri.path or "").name
    try:
        with cast("HTTPResponse", urlopen(str(uri), timeout=30)) as response, target.open("wb") as file:  # noqa: S310
            size = int(response.headers.get("Content-Length", 0))
            with tqdm(
                total=size, desc=f"Downloading {target.name}", unit="B", unit_scale=True, bar_format=_BAR_FORMAT
            ) as bar:
                while chunk := response.read(1024 * 1024):
                    _ = bar.update(file.write(chunk))
    except (OSError, HTTPException) as exception:
        return Err(BinaryError(summary="Failed to download QGIS .msi distributable", details=repr(exception)))
    if bar.n < size:
        return Err(BinaryError(summary="QGIS .msi download was incomplete", details=f"Got {bar.n} of {size} bytes"))
    return Ok(target)


def _unpack(msi: Path, unpack_cache: Path) -> Result[Path, BinaryError]:
    # MSI has a hard path length limit. Make sure the unpack_cache has a sufficiently short path!
    log_file = unpack_cache / "qgis-unpack.log"
    print(f"Unpacking {msi.name}. This will take a few minutes...")  # noqa: T201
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
                details=f"Log from msiexec:\n{log_file.read_text(encoding='utf-16')}",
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


type BinaryProvider = Callable[[AnyUrl, Path], Result[Literal["stored-in-target"], BinaryError]]


@propagate
@implements[BinaryProvider]
def binaries_from_msi(uri: AnyUrl, target: Path) -> Result[Literal["stored-in-target"], BinaryError]:
    with tempfile.TemporaryDirectory() as download_dir, tempfile.TemporaryDirectory() as unpack_dir:
        msi = _download(uri, Path(download_dir)).unwrap()
        binaries = _unpack(msi, Path(unpack_dir)).unwrap()
        if target.exists():
            shutil.rmtree(target)
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(binaries, target)
    return Ok("stored-in-target")
