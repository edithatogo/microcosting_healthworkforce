# Repository Guidelines

## Project Structure & Module Organization
- Source: `microcosting_healthworkforce/` (e.g., `main.py`, `data_loader.py`, `formula_engine.py`, `projection.py`, `rate_converter.py`, `validation.py`, analyses in `dsa_analysis.py`/`psa_analysis.py`).
- Tests: `tests/` (`test_*.py`).
- Data: `data/` (inputs like Excel, `formulas.json`, `dsa_scenarios.json`).
- Docs: Sphinx sources in `docs/source/` and output in `docs/build/html/`.
- Outputs & artifacts: `outputs/`, CSV/PNG at repo root for analyses.

Example layout:
```
microcosting_healthworkforce/
  main.py  data_loader.py  formula_engine.py  ...
tests/
  test_main.py  test_data_loader.py  ...
data/
  Labour Model - v3, 20240328.xlsx  formulas.json  dsa_scenarios.json
```

## Build, Test, and Development Commands
- Install deps: `uv sync --locked`.
- Activate env: `uv run`.
- Run app: `uv run microcosting-healthworkforce`.
- Unit tests: `make test` (pytest).
- Lint/format: `make lint` / `make format` (Ruff).
- Type check: `make typecheck` (basedpyright, strict).
- Security scan: `make security` (bandit).
- All checks: `make all`.
- Full local CI suite: `make ci` (locked uv tests, lint, basedpyright and Bandit).
- Docs: `make docs`.

## Coding Style & Naming Conventions
- Repo-local Python 3.15.2; 4-space indentation; max line length 88; double quotes (Ruff config).
- Types: required; basedpyright `typeCheckingMode = "strict"` on `microcosting_healthworkforce/` and `tests/`.
- Naming: modules/functions `snake_case`, classes `PascalCase`, constants `UPPER_SNAKE_CASE`.
- Imports: sorted by Ruff; prefer explicit over wildcard.
- Pre-commit: Ruff (lint/format), basedpyright, bandit, Commitizen.

## Testing Guidelines
- Framework: pytest; tests live in `tests/` and named `test_*.py` with `test_*` functions.
- Coverage: CI runs `pytest --cov=microcosting_healthworkforce`; add tests alongside new modules.
- Target affected tests with `uv run --locked pytest` during edits. For small PRs, use the required Actions `build` for the full suite. [Conductor verification workflow](conductor/workflow.md#verification-and-release)

## Commit & Pull Request Guidelines
- Conventional Commits via Commitizen: e.g., `feat: add DSA plot export`, `fix: handle empty sheet`. Scope optional: `feat(loader): ...`.
- Branching: short, kebab-case, e.g., `feat-dsa-scenarios`.
- In PRs, describe the rationale, link issues, record test coverage, and include sample outputs or screenshots for reports. Verify required Actions on the submitted commit.

## Security & Configuration Tips
- Do not commit secrets or proprietary data; prefer small reproducible samples under `data/`.
- Validate new formula parameters via `validation.py`; keep `config.py` changes minimal and documented.
