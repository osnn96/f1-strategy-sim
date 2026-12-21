# AGENTS.md — f1-strategy-sim

## Mission & Scope
Physics/statistics-based stochastic F1 race strategy and pit-window simulator.
- IN SCOPE: Deterministic ETL, Parquet cache, analytical Bayesian degradation model, vectorized (N, M) Monte Carlo engine, CVaR/Pareto decision metrics, walk-forward backtesting, CLI + static/HTML report plots.
- OUT OF SCOPE (DO NOT BUILD): React/web dashboards, live in-race API streaming, paid API integrations, black-box ML lap-time predictors, business logic inside Jupyter notebooks.

## Architecture DAG (Strict Import Order)
schemas -> data -> models -> engine -> decision -> validation -> reporting
Reverse imports are forbidden. `engine` must never import `data.adapters` or `reporting`.

## Verification Commands (Must Pass Before Finishing Any Task)
1. `uv run ruff check .`
2. `uv run mypy src`
3. `env -u PYTHONPATH uv run pytest -m "not live"`

## Hard Rules (Non-Negotiable)
1. ZERO magic physical constants in `src/`. Every physical assumption, regulation rule, threshold, and prior lives in `configs/*.yaml` validated by `schemas/config.py`.
2. ZERO live HTTP/API requests in default tests. All unit, physics, and integration tests run offline from `tests/fixtures/`.
3. ZERO silent edits to failing physics/invariant assertions. If a physics test fails, STOP, diagnose the root math/code defect, and report it—never loosen tolerances or weaken assertions to pass CI.
4. `docs/SPEC.md` is the single source of mathematical truth. Do not alter signs, equations, or state transitions without updating `docs/DECISIONS.md` and asking for confirmation.
5. `docs/VERIFICATION_LOG.md` entries marked `OPEN` must NOT be guessed or hardcoded. Preserve `verification_status: "NEEDS_VERIFICATION"` in YAML configs until explicitly verified against official/live sources.
6. Raw Parquet cache is immutable (append-only / versioned path by fetch timestamp).
7. Annotate every non-trivial NumPy tensor in `models/` and `engine/` with shape comments, e.g. `# shape: (N, M)`.
8. Every stochastic function accepts an explicit `np.random.Generator`; global `np.random.seed()` is banned.

## Working Style
- One sprint task = one focused diff / branch.
- Write or run failing acceptance tests first before implementing module internals.
- Cite file paths and exact metrics/runtimes when reporting completion.