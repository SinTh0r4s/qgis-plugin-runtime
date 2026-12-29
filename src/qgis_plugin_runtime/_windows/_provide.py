from __future__ import annotations

from typing import TYPE_CHECKING

from qgis_plugin_runtime._pyproject import PyProjectTable, QgisVersionPin
from qgis_plugin_runtime._version import Version
from qgis_plugin_runtime._windows._cache import CacheProvider, UnableToProvide, locked_cache

if TYPE_CHECKING:
    from pathlib import Path

    from typani import Result


def provide_binaries(
    cache_path: Path, config: PyProjectTable, cache_provider: CacheProvider = locked_cache
) -> Result[Path, UnableToProvide]:
    cache_path.mkdir(parents=True, exist_ok=True)
    with cache_provider(cache_path) as cache:
        if isinstance(config.qgis_pin, Version):
            return cache.use_pinned(config.qgis_pin)
        if isinstance(config.qgis_pin, QgisVersionPin):
            if config.qgis_pin.uri is None:
                return cache.use_pinned(config.qgis_pin.qgis_version)
            return cache.use_custom_override(config.qgis_pin.qgis_version, config.qgis_pin.uri)
        return cache.use_latest()
