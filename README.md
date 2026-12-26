# PPOIS Labs

Laboratory works for the PPOIS (Object-Oriented Design and Programming) course.

## Structure

| Lab | Language | Contents | Docs |
|---|---|---|---|
| 1 | C++ | [Set](lab1/Set), [Vector](lab1/Vector) | [Set](https://lovekenma13.github.io/PPOIS/lab1/Set/), [Vector](https://lovekenma13.github.io/PPOIS/lab1/Vector/) |
| 2 | Python | [Sports club](lab2) (`sportsclub`, `sportsclub_cli`) | [README](lab2/README.md), [pdoc](https://lovekenma13.github.io/PPOIS/lab2/) |
| 3 | Python | [Banking system](lab3) (`banksystem`, `banksystem_cli`) | [README](lab3/README.md), [pdoc](https://lovekenma13.github.io/PPOIS/lab3/) |
| 4 | Python | [Generic sorting & Incidence graph](lab4) (`generic_sorting`, `incidence_graph`, `lab4_cli`) | [README](lab4/README.md), [pdoc](https://github.io) |


## Requirements

- C++17+ compiler and CMake (for `lab1`)
- Catch2 v3 — C++ unit testing framework (downloaded by CMake automatically)
- Doxygen — for C++ documentation (optional)
- Python 3.9+ (for `lab2` and `lab3`), Python 3.10+ (for `lab4`)
- `unittest` / `pytest` and `coverage` — unit tests and code coverage checks (requirement: ≥ 90%)
- `ruff` / `flake8` — linting and static code quality checks
- `pdoc` — Python documentation (optional)
- PyInstaller / `build` — building Windows executables (`lab2`, `lab3`) and wheel/source packages (`lab4`)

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
lab4
python -m pytest
```

## Documentation

Generated with [Doxygen](https://www.doxygen.nl/) and [pdoc](https://pdoc.dev/) and published via GitHub Pages:

- Lab 1 — [Set](https://lovekenma13.github.io/PPOIS/lab1/Set/), [Vector](https://lovekenma13.github.io/PPOIS/lab1/Vector/)
- Lab 2 — [Sports club](https://lovekenma13.github.io/PPOIS/lab2/)
- Lab 3 — [Banking system](https://lovekenma13.github.io/PPOIS/lab3/)
- - Lab 4 — [Generic sorting & Incidence graph](https://github.io)

Landing page: <https://lovekenma13.github.io/PPOIS/>

## Releases

| Lab | Prebuilt Artifacts |
|---|---|
| 1 | [Laboratory work №1](https://github.com/lovekenma13/PPOIS/releases/tag/Lab1) (`*.exe`) |
| 2 | [Laboratory work №2](https://github.com/lovekenma13/PPOIS/releases/tag/Lab2) (`*.exe`) |
| 3 | [Laboratory work №3](https://github.com/lovekenma13/PPOIS/releases/tag/Lab3) (`*.exe`) |
| 4 | [Laboratory work №4](https://github.com/lovekenma13/PPOIS/releases/tag/Lab4)) (`*.whl`, `*.tar.gz`) |

A release is created automatically when a tag `Lab1`, `Lab2`, `Lab3` or `lab4-v*` (e.g. `lab4-v1.0.0`) is pushed.

## CI/CD

GitHub Actions workflows run on `push`, `pull_request` and manually (`workflow_dispatch`):

- **C++ CI (`cpp.yml`)**: builds `lab1` (`Set` and `Vector`) with CMake and Ninja and runs the unit tests via `ctest`. On the tag `Lab1` it builds the Windows executables and publishes them to Releases.
- **Python CI (`python.yml`)**:
  - For `lab2` and `lab3`: installs dependencies from `requirements.txt`, runs `ruff`, executes `unittest` with `coverage` (≥ 90%) on Python 3.9 and 3.12, and builds `sportsclub-demo.exe` / `bank-demo.exe` on tags `Lab2` / `Lab3`.
  - For `lab4`: installs dependencies from `requirements-dev.txt`, runs `flake8`, executes `pytest` with coverage verification (≥ 90%) on Python 3.10 and 3.12, builds wheel and source archives (`python -m build`), verifies the `lab4` console entry point in a clean environment, and publishes the package to Releases on tags matching `lab4-v*`.
- **Documentation (`pages.yml`)**: assembles the Doxygen and pdoc documentation and deploys it to GitHub Pages when changes reach `main`.
