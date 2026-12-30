# qgis-plugin-runtime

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

Run these with `poe <command>`. Additional arguments are passed on to the tool, for example `poe format --check` or `poe test -k version`. This does not apply to `verify-coverage`.

| Command | Description |
|---|---|
| `format` | Formats the code with ruff |
| `lint` | Lints the code with ruff |
| `lint-typani` | Checks for incorrect use of typani's `Result` types. Skips files ignored by git |
| `fix` | Fixes all lint issues that ruff can fix safely |
| `fix-unsafe` | Also applies ruff's unsafe fixes, which can change behavior. Review the result |
| `type` | Checks types with basedpyright |
| `test` | Runs the unit tests and collects coverage data |
| `coverage` | Shows the coverage of the last test run in the terminal |
| `coverage-html` | Writes the coverage of the last test run to `htmlcov` as an HTML report |
| `coverage-html-show` | Opens the HTML report in the browser ||
| `pre-commit` | Runs pre-commit CLI, for example `poe pre-commit install` to activate pre-commit-hooks.|
| `test-setup` | Integration test: installs the package into a temporary environment, imports QGIS and prints its version. Downloads QGIS if it is not cached |

The git hooks run `format --check`, `lint`, `lint-typani`, `type` and `verify-coverage` before every commit.