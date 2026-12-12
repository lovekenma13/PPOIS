# PPOIS Labs

Laboratory works for the PPOIS (Object-Oriented Design and Programming) course.

## Structure

| Lab | Language | Contents | Docs |
|---|---|---|---|
| 1 | C++ | [Set](lab1/Set), [Vector](lab1/Vector) | [Set](https://lovekenma13.github.io/PPOIS/lab1/Set/), [Vector](https://lovekenma13.github.io/PPOIS/lab1/Vector/) |
| 2 | Python | [Sports club](lab2) (`sportsclub`, `sportsclub_cli`) | [README](lab2/README.md), [pdoc](https://lovekenma13.github.io/PPOIS/lab2/) |

## Requirements

- C++17+ compiler and CMake (for `lab1`)
- Catch2 v3 — C++ unit testing framework (downloaded by CMake automatically)
- Doxygen — for C++ documentation (optional)
- Python 3.9+ (for `lab2`)
- `unittest` and `coverage` — unit tests and code coverage checks (requirement: ≥ 90%)
- `ruff` — linting and static code quality checks
- `pdoc` — Python documentation (optional)
- PyInstaller — building the Windows executable (used by CI)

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

## Documentation

Generated with [Doxygen](https://www.doxygen.nl/) and [pdoc](https://pdoc.dev/) and published via GitHub Pages:

- Lab 1 — [Set](https://lovekenma13.github.io/PPOIS/lab1/Set/), [Vector](https://lovekenma13.github.io/PPOIS/lab1/Vector/)
- Lab 2 — [Sports club](https://lovekenma13.github.io/PPOIS/lab2/)

Landing page: <https://lovekenma13.github.io/PPOIS/>

## Releases

| Lab | Prebuilt `*.exe` for Windows |
|---|---|
| 1 | [Laboratory work №1](https://github.com/lovekenma13/PPOIS/releases/tag/Lab1) |
| 2 | [Laboratory work №2](https://github.com/lovekenma13/PPOIS/releases/tag/Lab2) |

A release is created automatically when a tag `Lab1` or `Lab2` is pushed.

## CI/CD

GitHub Actions workflows run on `push`, `pull_request` and manually (`workflow_dispatch`):

- **C++ CI (`cpp.yml`)**: builds `lab1` (`Set` and `Vector`) with CMake and Ninja and runs the unit tests via `ctest`. On the tag `Lab1` it builds the Windows executables and publishes them to Releases.
- **Python CI (`python.yml`)**: installs dependencies from `requirements.txt`, runs the `ruff` linter, executes `unittest` with `coverage` verification (minimum 90%) on Python 3.9 and 3.12. On the tag `Lab2` it builds `sportsclub-demo.exe` with PyInstaller and publishes it to Releases.
- **Documentation (`pages.yml`)**: assembles the Doxygen and pdoc documentation and deploys it to GitHub Pages when changes reach `main`.
