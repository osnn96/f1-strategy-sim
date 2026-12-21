# AGENTS.md — f1-strategy-sim

## Mission & Scope
Physics/statistics-based stochastic F1 race strategy and pit-window simulator.
- IN SCOPE: Deterministic ETL, Parquet cache, analytical Bayesian degradation model, vectorized (N, M) Monte Carlo engine, CVaR/Pareto decision metrics, walk-forward backtesting, CLI + static/HTML report plots.
- OUT OF SCOPE (DO NOT BUILD): React/web dashboards, live in-race API streaming, paid API integrations, black-box ML lap-time predictors, business logic inside Jupyter notebooks.

## Architecture DAG (Strict Import Order)
schemas -> data -> models -> engine -> decision -> validation -> reporting
Reverse imports are forbidden. `engine` must never import `data.adapters` or `reporting`.

## Verification Commands (Must Pass Before Finishing Any Task)
Run `make verify`, or run individually:
1. `uv run ruff check .`
2. `uv run mypy src`
3. `env -u PYTHONPATH uv run pytest -m "not live"`

(`env -u PYTHONPATH` is required to isolate ROS 2 Humble Python 3.10 packages from `.venv`.)

## Hard Rules (Non-Negotiable)
1. ZERO magic physical constants in `src/`. Every physical assumption, regulation rule, threshold, and prior lives in `configs/*.yaml` validated by `schemas/config.py`.
2. ZERO live HTTP/API requests in default tests. All unit, physics, and integration tests run offline from `tests/fixtures/`.
3. ZERO silent edits to failing physics/invariant assertions. If a physics test fails, STOP, diagnose the root math/code defect, and report it—never loosen tolerances or weaken assertions to pass CI.
4. **Doc-Sync Rule (Trigger-Based, Same Diff):** Code and contract docs must never drift.
   - Equations, signs, units, state transitions, or `schemas/` contract changes -> update `docs/SPEC.md` AND add/amend an ADR in `docs/DECISIONS.md` (ask confirmation before changing locked math).
   - Layer boundaries, import DAG, module layout, or runtime budget changes -> update `docs/ARCHITECTURE.md`.
   - Resolving or discovering an API/2026 regulation fact -> update `docs/VERIFICATION_LOG.md` with source and date.
   - Pure bugfixes, formatting, or internal refactors that preserve behavior -> do NOT touch docs (state "No doc update needed" in the task summary).
5. `docs/VERIFICATION_LOG.md` entries marked `OPEN` must NOT be guessed or hardcoded. Preserve `verification_status: "NEEDS_VERIFICATION"` in YAML configs until explicitly verified against official/live sources.
6. Raw Parquet cache is immutable (append-only / versioned path by fetch timestamp).
7. Annotate every non-trivial NumPy tensor in `models/` and `engine/` with shape comments, e.g. `# shape: (N, M)`.
8. Every stochastic function accepts an explicit `np.random.Generator`; global `np.random.seed()` is banned.

## Working Style
- One sprint task = one focused diff / branch.
- Write or run failing acceptance tests first before implementing module internals.
- Cite file paths, exact metrics/runtimes, and doc-sync status when reporting completion.
