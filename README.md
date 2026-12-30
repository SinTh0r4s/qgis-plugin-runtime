# qgis-plugin-runtime

[![Python 3.12](https://img.shields.io/badge/python-3.12-blue.svg)](https://www.python.org/downloads/release/python-3120/)
[![PyCharm](https://img.shields.io/badge/PyCharm-000000?logo=pycharm&logoColor=white)](https://www.jetbrains.com/pycharm/)
[![pr-checks](https://github.com/SinTh0r4s/qgis-plugin-runtime/actions/workflows/pr-checks.yml/badge.svg)](https://github.com/SinTh0r4s/qgis-plugin-runtime/actions/workflows/pr-checks.yml)
[![uv](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/astral-sh/uv/main/assets/badge/v0.json)](https://github.com/astral-sh/uv)
[![Ruff](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/astral-sh/ruff/main/assets/badge/v2.json)](https://github.com/astral-sh/ruff)
[![basedpyright - checked](https://img.shields.io/endpoint?url=https://docs.basedpyright.com/latest/badge.json)](https://docs.basedpyright.com)

[![coverage](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/SinTh0r4s/qgis-plugin-runtime/metrics/badge-coverage.json)](https://github.com/SinTh0r4s/qgis-plugin-runtime/blob/metrics/metrics.jsonl)
[![ignored lines](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/SinTh0r4s/qgis-plugin-runtime/metrics/badge-ignored.json)](https://github.com/SinTh0r4s/qgis-plugin-runtime/blob/metrics/metrics.jsonl)

Run and debug QGIS plugins straight from your repository, without installing QGIS or starting its Python console.

Once the package is installed in a virtual environment, `import qgis` works there, along with PyQt6 and the other libraries that ship with QGIS. At every Python start, a `.pth` file links the environment to a matching QGIS. If there is none yet, it is downloaded from qgis.org and unpacked into a cache first.

> [!WARNING]
> This is still quite a bit hacky. Use it for development only, never in production.

## Requirements

- Windows. Other platforms are not supported yet.
- Python 3.12

> [!NOTE]
> All QGIS 4 distributions use Python 3.12.*, so a compatibility check between your Python version and the one QGIS ships with has not been implemented (yet).

## Installation

```
uv add --dev git+https://github.com/SinTh0r4s/qgis-plugin-runtime.git
```

Check that it works:

```
uv run python -c "from qgis.core import Qgis; print(Qgis.version())"
```

The first Python start downloads and unpacks QGIS, which takes a few minutes. Later starts use the cache.

## Configuration

All settings are optional. They go into the `pyproject.toml` of the project you work on, which is the first one found from the working directory upwards.

```toml
[tool.qgis-plugin-runtime]
cache-scope = "user"
qgis-pin = "4.4.1"
```

| Option | Default | Description |
|---|---|---|
| `cache-scope` | `"user"` | `"user"` shares the QGIS downloads between all your projects, in `%LOCALAPPDATA%\qgis-plugin-runtime\Cache`. `"venv"` keeps them inside the virtual environment. |
| `qgis-pin` | not set | The QGIS version to use. Without it, the newest version in the cache is used. If the cache is empty, the newest known version is downloaded. |

Known versions are 4.4.0 and 4.4.1. For any other version, add the address of its `.msi` installer:

```toml
[tool.qgis-plugin-runtime.qgis-pin]
qgis-version = "4.4.1"
uri = "https://qgis.org/downloads/QGIS-OSGeo4W-4.4.1-1.msi"
```

You then have to make sure yourself that this QGIS uses Python 3.12.

### If the setup fails

The error message names a log file with the details. A failed install of a pinned version is not retried. To try again, delete the cache folder, which also removes all other cached QGIS versions.

## Developing

You need [uv](https://docs.astral.sh/uv/) and [Poe the Poet](https://poethepoet.natn.io/):

```
uv tool install poethepoet
uv sync
poe pre-commit install
```

The last command installs the git hooks. Run it again if they stop working after `uv cache clean`.

`uv sync` installs only the dependencies, not the package itself. Otherwise, a bug in the setup code could break the development environment.

### Commands

Run these with `poe <command>`. Additional arguments are passed on to the tool, for example `poe format --check`.

<!-- [[[cog
import tomllib

with open("pyproject.toml", "rb") as file:
    tasks = tomllib.load(file)["tool"]["poe"]["tasks"]

cog.outl("\n| Command | Description |\n|---|---|")
for name, task in tasks.items():
    cog.outl(f"| `{name}` | {task.get('help', '')} |")
cog.outl()
]]] -->

| Command | Description |
|---|---|
| `format` | Formats the entire code base with ruff |
| `lint` | Lints the entire code base with ruff |
| `lint-typani` | Lints the entire code base with typani to guard against issues with it's functional toolkit |
| `fix` | Ruff fixes all safely fixable issues |
| `fix-unsafe` | Ruff fixes issues should work, but have breaking edgecases (risky) |
| `type` | Static type checks via basedpyright |
| `test` | Run unit tests and collect coverage information |
| `coverage` | Show coverage report in terminal |
| `coverage-html` | Renders html coverage report. It will update the existing report such that a reload in the browser will display the new report |
| `coverage-html-show` | Opens the HTML report |
| `verify-coverage` | Run unit tests and require 100% coverage (primarily for CI) |
| `pre-commit` | Forwards additional parameters to pre-commit CLI. Eg. `pre-commit install` activates the configured pre-commit-hooks |
| `test-setup` | Set up a temporary venv with this project, import and print the version from QGIS |
| `update-distributions` | Adds new QGIS 4 releases to distribution_options.json (only additions, Windows only, downloads several hundred MB per release) |
| `update-readme` | Updates the generated sections in README.md |

<!-- [[[end]]] -->
