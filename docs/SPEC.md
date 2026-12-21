# SPEC.md — Mathematical & State-Machine Specification (v0.1, Sprint 0 Lock)

## 1. Units & Conventions
- Time / lap time / delta: seconds (`s`, `float64`)
- Mass / fuel: kilograms (`kg`, `float64`)
- Temperature: degrees Celsius (`°C`, `float64`)
- Tyre age `a`: integer flying laps completed on the set (`a = 1` is the first flying lap after the out-lap; out-lap itself is modeled separately via `outlap.py`).
- Race lap `L`: 1-indexed (`L in {1, ..., L_total}`).
- Cumulative race time `t[n, i]`: smaller is further ahead on track (P1 has minimum `t`).
- Positive fuel sensitivity: `alpha > 0` (`s/kg`, heavier car is slower).

## 2. Fuel Correction (Sign-Locked)
Raw lap time obeys:
$$T_{\text{raw}}(L) = T_{\text{fuel-free}}(L) + \alpha \cdot M_{\text{rem}}(L)$$

### 2.1 Race Stints (Midpoint Remaining Fuel Convention)
$$M_{\text{rem}}(L) = \max\left(0,\; M_0 - \sum_{\ell=1}^{L-1} m_{\text{burn}}(\ell) - 0.5 \cdot m_{\text{burn}}(L)\right)$$
$$T_{\text{corr}}(L) = T_{\text{raw}}(L) - \alpha \cdot M_{\text{rem}}(L)$$

Invariant: For identical tyre/track conditions, early-race heavy-fuel laps shift DOWN more than late-race light-fuel laps (`T_corr(L) <= T_raw(L)` whenever `M_rem(L) > 0`).

### 2.2 Free Practice Long Runs (Unknown Start Fuel `M_0`)
`M_0` is NOT estimated directly. Stint start mass `M_{stint,0}` is absorbed into the stint latent intercept `b_stint = T_base + alpha * M_{stint,0}`. Only intra-stint fuel burn relative to `a = 1` enters the model:
$$T_{\text{rel}}(\tau, a) = T_{\text{raw}}(\tau, a) + \alpha \cdot \bar{m}_{\text{burn}} \cdot (a - 1)$$
$$T_{\text{rel}}(\tau, a) = b_{\text{stint}} + E(\tau) + d_c(a) + \gamma_c \cdot (T_{\text{track}}(\tau) - T_{\text{ref}}) + \varepsilon$$

Algebraic consistency check: `[T_raw + alpha * B(a)] - alpha * M_0 = T_raw - alpha * (M_0 - B(a))`. Both forms match identically.
Fuel uncertainty is propagated via sensitivity sampling over `alpha ~ NormalPrior` and `m_burn_kg_per_lap_range`.

## 3. Residual-Only MAD Outlier Filtering
MAD is NEVER computed on raw stint lap times.
1. Fit a robust preliminary linear trend (Theil-Sen / Huber) on `T_rel` per stint (minimum length from config).
2. Compute residuals `r_k = T_rel_k - T_hat_k`.
3. `MAD = median(|r_k - median(r)|)`, scaled `sigma_rob = 1.4826 * MAD`.
4. Mark `lap_class = OUTLIER` if `|r_k - median(r)| > k_mad * sigma_rob` (fallback floor `min_sigma_s` prevents division/collapse on ultra-consistent stints).

## 4. Multi-Phase Tyre Degradation & Pooled Track Evolution
For compound `c`, tyre age `a >= 1`, and session elapsed time `tau >= 0`:

$$d_c(a) = w_c \cdot \exp\!\left(-\frac{a - 1}{\tau_{w,c}}\right) + \beta_c \cdot (a - 1) + \kappa_c \cdot \max(0,\; a - a_{\text{cliff},c})^2$$

Pooled track evolution across ALL grid cars running green laps in the session:
$$E(\tau) = \eta_{\text{evo}} \cdot \exp\!\left(-\frac{\tau}{\tau_E}\right), \qquad \eta_{\text{evo}} \ge 0$$

- `w_c >= 0`: warm-up penalty on first flying lap (s).
- `beta_c >= 0`: steady degradation slope (s/lap).
- `kappa_c >= 0`: post-cliff quadratic acceleration (s/lap^2).
- `gamma_c`: track temperature sensitivity (s/°C). Shrunk strongly to prior unless session-to-session `delta T_track >= min_temp_span_c`.
- `eta_evo >= 0`: early-session green-track penalty decaying toward rubbered-in baseline `0` at `tau -> inf`.

## 5. Analytical Bayesian Update with Power Prior & Discrete Cliff Grid
Hyperparameters `h = (a_cliff, tau_w, tau_E)` lie on a finite discrete grid `H` defined in config.
Conditional on `h`, the design matrix `X_h` is strictly linear in parameter vector `theta = [b_stints, eta_evo, w_c, beta_c, kappa_c, gamma_c]`.

Effective Power Prior (discounted to avoid 2022–2025 poisoning of 2026):
$$\boldsymbol{\Lambda}_0 = \lambda_{\text{prior}} \cdot \boldsymbol{\Sigma}_0^{-1}, \qquad \lambda_{\text{prior}} \in [0, 1]$$
(Add small ridge floor `eps * I` if `lambda_prior == 0`.)

Gaussian likelihood with observation variance `sigma^2` (inflated by `sprint_variance_multiplier > 1` on `SPRINT` weekends):
$$\boldsymbol{\Lambda}_n = \boldsymbol{\Lambda}_0 + \frac{1}{\sigma^2} \mathbf{X}_h^\top \mathbf{X}_h, \qquad \boldsymbol{\Sigma}_n = \boldsymbol{\Lambda}_n^{-1}$$
$$\boldsymbol{\mu}_n = \boldsymbol{\Sigma}_n \left(\boldsymbol{\Lambda}_0 \boldsymbol{\mu}_0 + \frac{1}{\sigma^2} \mathbf{X}_h^\top \mathbf{y}\right)$$

Discrete Empirical Bayes weighting over `h in H`:
- Compute exact log marginal likelihood `log p(y | h)` of the linear-Gaussian model (via Cholesky, no direct matrix inverse).
- Posterior weights: `p(h | y) = softmax(log p(y | h) + log p(h))`.
- Effective information gain (nats): `delta_H = 0.5 * (logdet(Sigma_0_eff) - logdet(Sigma_n)) >= 0`, where `Sigma_0_eff = lambda_prior^(-1) * Sigma_0`.
- Physical sign enforcement at simulation draw time: clip/reject non-physical draws (`beta_c < 0`, `kappa_c < 0`, `w_c < 0`, `eta_evo < 0`) and track rejection rate (high rejection rate flags model misspecification!).

## 6. Event & Pit-Stop Models
- Shifted Log-Normal stationary stop duration:
  $$T_{\text{stat}} = t_{\min} + \text{LogNormal}(\mu_{\text{ln}}, \sigma_{\text{ln}}^2)$$
- Total pit-lane time loss (excluding `T_stat`, invariant: `0 <= delta_sc <= delta_vsc <= delta_green`):
  $$\Delta T_{\text{pit}}(s) \in \{\Delta T_{\text{pit,green}}, \Delta T_{\text{pit,VSC}}, \Delta T_{\text{pit,SC}}\}$$
- Non-homogeneous SC / VSC hazard per lap:
  $$h_{\text{SC}}(L, r) = \text{clip}\!\left(h_{\text{base,track}}(L) \cdot m_{\text{lap1}}^{\mathbb{I}(L=1)} \cdot m_{\text{restart}}^{\mathbb{I}(r=1)},\; 0,\; 1\right)$$
  where `r = 1` on the first green lap after an SC ends.
- SC / VSC duration: discrete distribution over `{d_min, ..., d_max}` laps (from track archetype config / historical fit).

## 7. Multi-Agent Simulation State Machine (Vectorized Shape: `(N, M)`)
Common Random Numbers (CRN): For a strategy sweep of `K` candidate strategies, sample once with `rng = np.random.default_rng(seed)`:
- `sc_vsc_state`: `(N, L_total)` enum (`0=GREEN, 1=VSC, 2=SC`)
- `pit_stat_noise`: `(N, M, max_stops)`
- `lap_pace_noise`: `(N, L_total, M)`
- `param_draws`: `(N, ...)` drawn from `DegPosterior` and `outlap`

Per-lap update at lap `L` (cars sorted by `t[n, :]` from end of lap `L-1`, processed over rank `rank = 0..M-1` in vectorized slice over `N`):
1. **Pit execution:** If car pits on lap `L`, add `Delta_T_pit(state[n, L]) + T_stat`, reset tyre age (`out_lap` penalty applied on exit lap `L+1`, or next flying lap convention explicitly locked in `outlap.py`—no double counting).
2. **GREEN state:**
   - Compute unconstrained lap duration: `dt = base_pace + fuel_penalty(L) + d_c(a) + outlap_term + gamma_c * delta_T + dirty_air_net + lap_pace_noise`.
   - Candidate time: `t_cand = t_prev + dt`.
   - Overtake rule against car immediately ahead (`t_ahead_new`):
     - If `t_cand < t_ahead_new + g_follow`:
       - Overtake succeeds if `(dt_ahead_free - dt_free) >= delta_T_overtake` (modulated by optional 2026 energy/override modifier from config).
       - Else car is blocked: `t_new = t_ahead_new + g_follow`, and `blocked_flag = True` triggers `dirty_air_net` on lap `L+1`.
3. **VSC state:**
   - All non-pitting cars add `T_VSC = f_VSC * T_base_track` (gaps preserved; overtaking forbidden).
4. **SC state (Bounded Catch-Up & Queueing):**
   - Leader (`rank = 0`): `t_new = t_prev + T_SC`.
   - Trailing cars (`rank >= 1`):
     $$t_{\text{new}} = \max\!\left(t_{\text{prev}} + T_{\text{SC}} - \Delta_{\text{catchup}},\; t_{\text{ahead,new}} + g_{\text{SC}}\right)$$
   - Physical properties: no overtaking under SC; no instant teleportation on SC lap 1; full bunching completes over 1–3 SC laps.

## 8. Decision & Validation Metrics
- **Tail Risk (`CVaR_alpha`, default `alpha = 0.10`):**
  - Points (left tail, lower is worse): `CVaR_10_points = E[P | P <= VaR_10(P)] <= E[P]`.
  - Race time (right tail, higher is worse): `CVaR_10_time = E[T | T >= VaR_90(T)] >= E[T]`.
- **Pareto Frontier:** Non-dominated set maximizing `(E[Points], CVaR_10_points)` (or minimizing `(E[Time], CVaR_10_time)`).
- **Proper Scoring Rules (Out-of-Sample Validation):**
  - `CRPS` over finish position / time empirical CDF.
  - `Brier Score` and `Log-Loss` for `{P_win, P_podium, P_top10}`.
  - `PIT Histogram` for calibration check.
- **Counterfactual Replay:** Fix realized event trace `omega* = (SC/VSC laps, weather, pit stat anomalies)` and evaluate expected regret `E[P(s* | omega*) - P(s_actual | omega*)]`.

## 9. Hard Time-Leakage Invariant
Every ETL query enforces `max(session_lap_end_utc) <= config.as_of_timestamp`. Any row after `as_of_timestamp` raises `DataLeakageError` during validation runs.