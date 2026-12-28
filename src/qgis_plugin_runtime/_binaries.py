import tempfile
from collections.abc import Generator
from contextlib import contextmanager
import shutil
import subprocess
from filelock import FileLock

# import urllib.request
from pathlib import Path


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


@contextmanager
def _download(uri: str) -> Generator[Path]:
    # TODO: implement actual download into tempfile
    target = Path(r"C:\Users\Sinthoras\Downloads\QGIS-OSGeo4W-4.4.0-1.msi")
    print(f"Ignoring {uri} and using {target} instead")  # noqa: T201
    yield target
    # target.unlink(missing_ok=True)  # TODO: add again once actual download happens


def _unpack(msi: Path, cache: Path, target: Path) -> None:
    log = cache / "qgis-unpack.log"
    with tempfile.TemporaryDirectory() as tmpdir:
        # MSI has a hard path length limit. tempfile always works as it is short enough so we unpack it there and move
        # the resulting files into the final location after
        unpack_cache = Path(tmpdir)
        print(f"Unpacking {msi}")  # noqa: T201
        result = subprocess.run(  # noqa: S603
            f'msiexec /a "{msi.resolve()}" /qb- TARGETDIR="{unpack_cache.resolve()}" /l*v "{log.resolve()}"',
            check=False,
        )
        if result.returncode == 1602:
            raise RuntimeError("QGIS setup was cancelled")
        if result.returncode != 0:
            # TODO: copy log file to working directory?
            raise RuntimeError(f"QGIS setup failed with code {result.returncode}, see {log}")

        # select the version folder prefix
        folders = [entry for entry in unpack_cache.iterdir() if entry.is_dir()]
        if len(folders) != 1:
            msg = 'QGIS installs one "QGIS <VERSION>" prefix folder. If multiple are detected, they probably changed their setup. This is not supported!'
            raise NotImplementedError(msg)
        prefixed_target = folders[0]

        target.mkdir(parents=True, exist_ok=True)
        for entry in prefixed_target.iterdir():
            entry.rename(target / entry.name)
        print(f"Unpacked QGIS!")


def provide_binaries() -> Path:
    # TODO: add setup failed marker file and disable venv mod + print warning!
    uri = r"https://dl4.qgis.org/downloads/QGIS-OSGeo4W-4.4.0-1.msi"
    cache = Path(__file__).parent / "binary_cache"
    cache.mkdir(parents=True, exist_ok=True)
    # TODO: check for success_marker before locking AND after locking. Only write a lock when setup is not already done.
    #       Only import the lock and other things if they are actually required. Import in method with documentation comment!
    with FileLock(cache / "binary_cache.lock"):
        success_marker = cache / ".qgis_provided"
        target = cache / "QGIS"
        if success_marker.exists():
            return target
        with _download(uri) as msi:
            _unpack(msi, cache, target)
        success_marker.touch()
        return target


if __name__ == "__main__":
    provide_binaries()
