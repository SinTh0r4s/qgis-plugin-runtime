from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING

from platformdirs import user_cache_path

from qgis_plugin_runtime._pyproject import PyProjectTable, QgisVersionPin
from qgis_plugin_runtime._version import Version
from qgis_plugin_runtime._windows._cache import CacheProvider, UnableToProvide, locked_cache

if TYPE_CHECKING:
    from typani import Result


def provide_binaries(
    config: PyProjectTable, cache_provider: CacheProvider = locked_cache
) -> Result[Path, UnableToProvide]:
    cache_path = (
        Path(__file__).parent / "qgis_cache"
        if config.cache_scope == "venv"
        else user_cache_path("qgis-plugin-runtime", appauthor=False)
    )
    cache_path.mkdir(parents=True, exist_ok=True)
    with cache_provider(cache_path) as cache:
        if isinstance(config.qgis_pin, Version):
            return cache.use_pinned(config.qgis_pin)
        if isinstance(config.qgis_pin, QgisVersionPin):
            if config.qgis_pin.uri is None:
                return cache.use_pinned(config.qgis_pin.qgis_version)
            return cache.use_custom_override(config.qgis_pin.qgis_version, config.qgis_pin.uri)
        return cache.use_latest()
