# PPOIS

Laboratory works for the PPOIS (Object-Oriented Design and Programming) course.

## Structure

| Lab | Language | Content | Documentation |
|---|---|---|---|
| 1 | C++ | Set, Vector (`lab1`) | `lab1` (Doxygen) |
| 2 | Python | Sports Club (`sportsclub`, `sportsclub_cli`) | `lab2` (`README.md` / `pdoc`) |

## Requirements

- C++17+ compiler, CMake (for `lab1`)
- Catch2 (v3) — C++ unit testing framework
- Doxygen and `clang-format` — for C++ documentation and code formatting (optional)
- Python 3.12+ (for `lab2`)
- `unittest` and `coverage` — for unit testing and code coverage checks (requirement: ≥ 90%)
- `ruff` — for linting and static code quality checks
- `build` / PyInstaller — for building release artifacts

## Documentation

Project documentation is available in the repository and can be hosted via GitHub Pages:

- [Repository GitHub Pages](https://lovekenma13.github.io/PPOIS/)
## CI/CD

GitHub Actions workflows are configured for `push`, `pull_request`, and manual (`workflow_dispatch`) triggers:

- **C++ CI (`cpp.yml`)**: builds `lab1` (`Set` and `Vector`) using CMake and Ninja and runs unit tests via `ctest`.
- **Python CI (`python.yml`)**: installs dependencies from `requirements.txt`, runs the `ruff` linter, executes `unittest` with `coverage` verification (minimum 90%), and builds and publishes the release artifact to Releases when pushing a `lab2-v*` tag
