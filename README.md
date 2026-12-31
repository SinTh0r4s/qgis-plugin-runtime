# qgis-plugin-runtime

[![PyPI](https://img.shields.io/pypi/v/qgis-plugin-runtime)](https://pypi.org/project/qgis-plugin-runtime/)

[![Python 3.12](https://img.shields.io/badge/python-3.12-blue.svg)](https://www.python.org/downloads/release/python-3120/)
[![PyCharm](https://img.shields.io/badge/PyCharm-000000?logo=pycharm&logoColor=white)](https://www.jetbrains.com/pycharm/)
[![VS Code](https://img.shields.io/badge/VS%20Code-007ACC?logo=data%3Aimage%2Fsvg%2Bxml%3Bbase64%2CPHN2ZyBmaWxsPSJ3aGl0ZSIgcm9sZT0iaW1nIiB2aWV3Qm94PSIwIDAgMjQgMjQiIHhtbG5zPSJodHRwOi8vd3d3LnczLm9yZy8yMDAwL3N2ZyI%2BPHRpdGxlPlZpc3VhbCBTdHVkaW8gQ29kZTwvdGl0bGU%2BPHBhdGggZD0iTTIzLjE1IDIuNTg3TDE4LjIxLjIxYTEuNDk0IDEuNDk0IDAgMCAwLTEuNzA1LjI5bC05LjQ2IDguNjMtNC4xMi0zLjEyOGEuOTk5Ljk5OSAwIDAgMC0xLjI3Ni4wNTdMLjMyNyA3LjI2MUExIDEgMCAwIDAgLjMyNiA4Ljc0TDMuODk5IDEyIC4zMjYgMTUuMjZhMSAxIDAgMCAwIC4wMDEgMS40NzlMMS42NSAxNy45NGEuOTk5Ljk5OSAwIDAgMCAxLjI3Ni4wNTdsNC4xMi0zLjEyOCA5LjQ2IDguNjNhMS40OTIgMS40OTIgMCAwIDAgMS43MDQuMjlsNC45NDItMi4zNzdBMS41IDEuNSAwIDAgMCAyNCAyMC4wNlYzLjkzOWExLjUgMS41IDAgMCAwLS44NS0xLjM1MnptLTUuMTQ2IDE0Ljg2MUwxMC44MjYgMTJsNy4xNzgtNS40NDh2MTAuODk2eiIvPjwvc3ZnPg%3D%3D)](https://code.visualstudio.com/)
[![pr-checks](https://github.com/SinTh0r4s/qgis-plugin-runtime/actions/workflows/pr-checks.yml/badge.svg)](https://github.com/SinTh0r4s/qgis-plugin-runtime/actions/workflows/pr-checks.yml)
[![uv](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/astral-sh/uv/main/assets/badge/v0.json)](https://github.com/astral-sh/uv)
[![Ruff](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/astral-sh/ruff/main/assets/badge/v2.json)](https://github.com/astral-sh/ruff)
[![basedpyright - checked](https://img.shields.io/endpoint?url=https://docs.basedpyright.com/latest/badge.json)](https://docs.basedpyright.com)
[![changelog](https://img.shields.io/badge/changelog-towncrier-blue)](https://github.com/SinTh0r4s/qgis-plugin-runtime/blob/main/CHANGELOG.md)

[![coverage](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/SinTh0r4s/qgis-plugin-runtime/metrics/badge-coverage.json)](https://github.com/SinTh0r4s/qgis-plugin-runtime/blob/metrics/metrics.jsonl)
[![ignored lines](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/SinTh0r4s/qgis-plugin-runtime/metrics/badge-ignored.json)](https://github.com/SinTh0r4s/qgis-plugin-runtime/blob/metrics/metrics.jsonl)

> [!IMPORTANT]
> Only windows is supported as of now. Also, this is quite hacky. Only use it for development.

Testing QGIS plugins was quite a bit involved. This package changes that! Simply add it to your virtual environment and start testing. 

Either add it manually via `pip install qgis-plugin-runtime` or add it to your development dependencies (eg. `uv add --group dev qgis-plugin-runtime`).

Once the package is installed in a virtual environment, `import qgis` works there, along with PyQt6 and the other libraries that ship with QGIS. At every Python start, this package links the environment to a matching QGIS. If there is none yet, it is downloaded from qgis.org and unpacked into a cache first. Try it out with

```
from qgis.core import Qgis

print(Qgis.version())
```

## Starting QGIS

Importing `qgis` is enough for simple calls like the one above. Code that opens windows or loads layers also needs a running QGIS application. Without one, creating a window even crashes Python. Call `start_app()` once before you run such code:

```python
from qgis.core import Qgis
from qgis.PyQt.QtWidgets import QMessageBox
from qgis.testing import start_app

start_app()

QMessageBox.information(None, "Hello from QGIS", f"QGIS {Qgis.version()} is up and running!")
```

This opens a pop-up, and the script ends once you press OK. QGIS is shut down automatically when Python exits.

Pop-ups and dialogs opened with `exec()` wait for the user on their own. A window opened with `show()` does not, so the script would end right away. Keep it open by running the event loop:

```python
from qgis.PyQt.QtWidgets import QLabel
from qgis.testing import start_app

app = start_app()

window = QLabel("Close me to end the script")
window.show()
app.exec()
```

> [!NOTE]
> `start_app()` starts QGIS without its main window and without loading any plugins, so `iface` is not available. It uses a temporary profile and leaves the settings of an installed QGIS alone.

## Requirements

- Windows. Other platforms are not supported yet.
- Python 3.12.*

> [!NOTE]
> All QGIS 4 distributions use Python 3.12.*, so a compatibility check between your Python version and the one QGIS ships with has not been implemented (yet).

## Configuration

All settings are optional. They go into the `pyproject.toml` of the project you work on, which is the first one found from the working directory upwards.

```toml
[tool.qgis-plugin-runtime]
cache-scope = "user"
qgis-pin = "4.4.1"
```

| Option | Default | Description |
|---|---|---|
| `cache-scope` | `"user"` | `"user"` shares the QGIS downloads between all your projects, in `%LOCALAPPDATA%\qgis-plugin-runtime\Cache`. `"venv"` keeps them inside the virtual environment and therefore, exclusive to the virtual environment. |
| `qgis-pin` | not set | The exact QGIS version to use (eg. `"4.4.1"`). Without it, the newest version in the cache is used. If the cache is empty, the newest known version is downloaded. |

Instead of a simple pin you may also specify a custom `.msi` installer to use (it is not installed; only unpacked).
You then have to make sure yourself that this QGIS uses Python 3.12.

```toml
[tool.qgis-plugin-runtime.qgis-pin]
qgis-version = "4.4.1"
uri = "https://qgis.org/downloads/QGIS-OSGeo4W-4.4.1-1.msi"
```


### If the setup fails

The error message names a log file with the details. A failed install of a pinned version is not retried. To try again, delete the cache folder, which also removes all other cached QGIS versions. You find it inside this package in the virtual environment or in `%LOCALAPPDATA%\qgis-plugin-runtime`.

## Developing this package

You need [uv](https://docs.astral.sh/uv/) and [Poe the Poet](https://poethepoet.natn.io/) as global tools: `pip install uv poethepoet --upgrade`

Download this repository and run `uv sync` inside of it, and you are ready to go! Run `poe pre-commit install` if you want to activate pre-commit-hooks.

> [!TIP]
> `uv sync` installs only the dependencies, not the package itself. Otherwise, a bug in the setup code could break the development environment. This does not affect the execution of unit tests or anything else.

### Release on PyPi

Go to [Workflow: Release](https://github.com/SinTh0r4s/qgis-plugin-runtime/actions/workflows/pypi-release.yml) and manually start the release workflow with and supply the target version. It will automatically update the changelog, tag the release and publish it on PyPi.

### Open improvements

- [ ] make cache python version aware. It is just a question of time when QGIS migrates to another Python version.
- [ ] explore Linux and Mac runtime setups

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
| `format` | Format all files with ruff |
| `lint` | Lint all files with ruff |
| `lint-typani` | Check that typani is used correctly |
| `fix` | Fix lint issues with ruff, safe fixes only |
| `fix-unsafe` | Fix lint issues with ruff, including fixes that may change behavior. Review the result |
| `type` | Check types with basedpyright |
| `test` | Run the unit tests and write the HTML coverage report |
| `coverage-show` | Open the HTML coverage report from the last `poe test`. Refreshing the page updates to the new latest report |
| `pre-commit` | Run pre-commit, for example `poe pre-commit install` to activate the hooks |
| `changelog` | Add a changelog entry, for example `poe changelog fix Icon was missing` |
| `test-setup` | Install this package in a temporary venv and check that QGIS can be imported |
| `update-distributions` | Add new QGIS 4 releases to distribution_options.json. Windows only, downloads several hundred MB per release |
| `update-readme` | Update the generated sections in README.md |

<!-- [[[end]]] -->
