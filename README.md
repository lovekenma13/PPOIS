# PPOIS Labs

Laboratory works for the PPOIS (Object-Oriented Design and Programming) course.

## Structure

| Lab | Language | Contents | Docs |
|---|---|---|---|
| 1 | C++ | [Set](lab1/Set), [Vector](lab1/Vector) | [Set](https://lovekenma13.github.io/PPOIS/lab1/Set/), [Vector](https://lovekenma13.github.io/PPOIS/lab1/Vector/) |
| 2 | Python | [Sports club](lab2) (`sportsclub`, `sportsclub_cli`) | [README](lab2/README.md), [pdoc](https://lovekenma13.github.io/PPOIS/lab2/) |
| 3 | Python | [Banking system](lab3) (`banksystem`, `banksystem_cli`) | [README](lab3/README.md), [pdoc](https://lovekenma13.github.io/PPOIS/lab3/) |
| 4 | Python | [Sorting and graph](lab4) (`generic_sorting`, `incidence_graph`, `lab4_cli`) | [README](lab4/README.md), [pdoc](https://lovekenma13.github.io/PPOIS/lab4/) |

## Requirements

- C++17+ compiler and CMake (for `lab1`)
- Catch2 v3 — C++ unit testing framework (downloaded by CMake automatically)
- Doxygen — for C++ documentation (optional)
- Python 3.9+ (for `lab2` and `lab3`), Python 3.10+ (for `lab4`)
- `unittest` and `coverage` (`lab2`, `lab3`), `pytest` and `pytest-cov` (`lab4`) — unit tests and code coverage checks (requirement: ≥ 90%)
- `ruff` (`lab2`, `lab3`), `flake8` (`lab4`) — linting and static code quality checks
- `pdoc` — Python documentation (optional)
- PyInstaller — building the Windows executables (used by CI); `build` — wheel and sdist for `lab4`

## Quick start

Lab 1 (C++):

```bash
cmake -S lab1 -B build
cmake --build build
ctest --test-dir build --output-on-failure
```

Lab 2 (Python):

```bash
cd lab2
pip install -r requirements.txt
python -m sportsclub_cli
python -m unittest discover -v
```

Lab 3 (Python):

```bash
cd lab3
pip install -r requirements.txt
python -m banksystem_cli
python -m unittest discover -v
```

Lab 4 (Python):

```bash
cd lab4
pip install -r requirements-dev.txt
python -m lab4_cli
python -m pytest
```

## Documentation

Generated with [Doxygen](https://www.doxygen.nl/) and [pdoc](https://pdoc.dev/) and published via GitHub Pages:

- Lab 1 — [Set](https://lovekenma13.github.io/PPOIS/lab1/Set/), [Vector](https://lovekenma13.github.io/PPOIS/lab1/Vector/)
- Lab 2 — [Sports club](https://lovekenma13.github.io/PPOIS/lab2/)
- Lab 3 — [Banking system](https://lovekenma13.github.io/PPOIS/lab3/)
- Lab 4 — [Sorting and graph](https://lovekenma13.github.io/PPOIS/lab4/)

Landing page: <https://lovekenma13.github.io/PPOIS/>

## Releases

| Lab | Release (Windows `*.exe`; Lab 4 also wheel and sdist) |
|---|---|
| 1 | [Laboratory work №1](https://github.com/lovekenma13/PPOIS/releases/tag/Lab1) |
| 2 | [Laboratory work №2](https://github.com/lovekenma13/PPOIS/releases/tag/Lab2) |
| 3 | [Laboratory work №3](https://github.com/lovekenma13/PPOIS/releases/tag/Lab3) |
| 4 | [Laboratory work №4](https://github.com/lovekenma13/PPOIS/releases/tag/Lab4) |

A release is created automatically when a tag `Lab1`, `Lab2`, `Lab3` or `Lab4` is pushed.

## CI/CD

GitHub Actions workflows (the CI ones run on `push`, `pull_request` and manually via `workflow_dispatch`):

- **C++ CI (`cpp.yml`)**: builds `lab1` (`Set` and `Vector`) with CMake and Ninja and runs the unit tests via `ctest`. On the tag `Lab1` it builds the Windows executables and publishes them to Releases.
- **Python CI (`python.yml`)**: installs dependencies from `requirements.txt`, runs the `ruff` linter, executes `unittest` with `coverage` verification (minimum 90%) on Python 3.9 and 3.12, separately for `lab2` and `lab3`. On the tags `Lab2` and `Lab3` it builds `sportsclub-demo.exe` and `bank-demo.exe` with PyInstaller and publishes them to Releases.
- **Lab4 CI (`lab4-ci.yml`)**: runs `pytest` with coverage verification (minimum 90%) on Python 3.10 and 3.12 and the `flake8` linter, builds the wheel and sdist. On the tag `Lab4` it also publishes them and `lab4-demo.exe` to Releases.
- **Documentation (`pages.yml`)**: assembles the Doxygen and pdoc documentation and deploys it to GitHub Pages when changes reach `main`.