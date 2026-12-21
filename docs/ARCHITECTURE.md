# ARCHITECTURE.md — f1-strategy-sim

## 1. Layering & Strict Dependency DAG
All imports MUST flow strictly left-to-right (no cycles, no reverse imports):

```text
schemas -> data -> models -> engine -> decision -> validation -> reporting
```

- `schemas`: Pydantic v2 configuration contracts (`SimulationConfig`) and typed domain records. Zero I/O, zero business logic.
- `data`: Adapter interfaces (`fastf1` primary, `openf1` enrichment/cross-check), immutable Parquet cache, `as_of_timestamp` leakage gate, residual-only MAD outlier filter, sign-locked fuel correction.
- `models`: Multi-phase tyre degradation + pooled track evolution, analytical Bayesian Power Prior update with discrete Empirical Bayes grid `(a_cliff, tau_w, tau_E)`, out-lap penalty, SC/VSC hazard, log-normal pit stop duration, net traffic delta.
- `engine`: FIA-compliant strategy generator, opponent policies (static / `p_cover`), vectorized `(N, M)` deterministic Monte Carlo simulator with Common Random Numbers (CRN).
- `decision`: `E[Points]`, position probabilities, tail risk (`CVaR_10`), Pareto frontier, pit-window sensitivity heatmaps.
- `validation`: Walk-forward runner, counterfactual replay on fixed realized event trace, proper scoring rules (`CRPS`, `Brier`, `Log-Loss`, PIT calibration).
- `reporting`: CLI entrypoint and static Matplotlib/HTML report generator.

## 2. Performance & Determinism Budgets (ADR-004)
- Single candidate strategy (`N = 10,000`, full grid `M = grid_size`): **<= 1.0 s** on local CPU.
- Full strategy sweep (~30–60 candidates with shared CRN tensors): **10–30 s**.
- Every stochastic routine takes an explicit `np.random.Generator`; global `np.random.seed()` is banned.

## 3. Data & Leakage Policy (ADR-001, ADR-005)
- Paid endpoints are hard-blocked at the schema level (`paid_endpoints_allowed: Literal[False] = False`).
- Single source of truth per table: FastF1 (laps, stints, weather, track status); OpenF1 (optional `intervals` and pit-stop cross-check when free access is verified).
- Every ETL query enforces `max(session_lap_end_utc) <= config.as_of_timestamp`.