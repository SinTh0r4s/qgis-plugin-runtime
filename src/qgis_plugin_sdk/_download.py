import shutil
import subprocess

from pathlib import Path


def _download(uri: str, to_directory: Path) -> None:
    injected = Path(r"C:\Users\Sinthoras\Downloads\QGIS-OSGeo4W-4.4.0-1.msi")
    print(f"Ignoring {uri} and using {injected} instead")
    target = to_directory / injected.name
    shutil.copy2(injected, target)


def _unpack(msi: Path, target: Path) -> None:
    log = target / "qgis-unpack.log"
    # Once it works, change /qb to /qn to make the unpacking silent.
    result = subprocess.run(f'msiexec /a "{msi.resolve()}" /qb TARGETDIR="{target.resolve()}" /l*v "{log.resolve()}"')
    log.unlink(missing_ok=True)
    if result.returncode != 0:
        msg = f"Failed to unpack {msi}"
        raise RuntimeError(msg)


def provide_binaries() -> None:
    uri = r"https://dl4.qgis.org/downloads/QGIS-OSGeo4W-4.4.0-1.msi"
    cache = Path(__file__).parent / "binary_cache"
    downloaded_file = cache / "QGIS-OSGeo4W-4.4.0-1.msi"
    _download(uri, downloaded_file)
    _unpack(downloaded_file, cache)
    downloaded_file.unlink(missing_ok=True)

if __name__ == "__main__":
    provide_binaries()
