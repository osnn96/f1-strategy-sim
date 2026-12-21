from __future__ import annotations

from datetime import UTC, datetime
from enum import StrEnum
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator


class VerificationStatus(StrEnum):
    VERIFIED = "VERIFIED"
    ESTIMATED = "ESTIMATED"
    NEEDS_VERIFICATION = "NEEDS_VERIFICATION"


class WeekendFormat(StrEnum):
    STANDARD = "STANDARD"
    SPRINT = "SPRINT"


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True, validate_default=True)


class NormalPrior(StrictModel):
    mean: float
    std: float = Field(gt=0.0)
    verification_status: VerificationStatus = VerificationStatus.ESTIMATED
    source_note: str = Field(min_length=3)


class LogNormParams(StrictModel):
    """Shifted log-normal: t_min + LogNormal(mu_ln, sigma_ln^2)."""

    t_min_s: float = Field(ge=0.0)
    mu_ln: float
    sigma_ln: float = Field(gt=0.0)
    source_note: str = Field(min_length=3)


class DiscreteDurationDist(StrictModel):
    laps: tuple[int, ...] = Field(min_length=1)
    probs: tuple[float, ...] = Field(min_length=1)

    @model_validator(mode="after")
    def validate_pmf(self) -> DiscreteDurationDist:
        if len(self.laps) != len(self.probs):
            raise ValueError("laps and probs must have equal length.")
        if any(lap < 1 for lap in self.laps):
            raise ValueError("All duration laps must be >= 1.")
        if any(p < 0.0 for p in self.probs):
            raise ValueError("Probabilities must be non-negative.")
        total = sum(self.probs)
        if not (0.999 <= total <= 1.001):
            raise ValueError(f"Duration probs must sum to 1.0, got {total:.6f}.")
        return self


class RegulationSpec(StrictModel):
    season_year: int = Field(ge=2018, le=2035)
    grid_size: int = Field(ge=2, le=30)
    grid_size_status: VerificationStatus = VerificationStatus.NEEDS_VERIFICATION
    min_dry_compounds: int = Field(ge=1)
    allowed_dry_compounds: tuple[str, ...] = Field(min_length=2)
    points_table: tuple[float, ...] = Field(min_length=1)
    fuel_start_kg_range: tuple[float, float]
    m_burn_kg_per_lap_range: tuple[float, float]
    fuel_rules_status: VerificationStatus = VerificationStatus.NEEDS_VERIFICATION
    alpha_s_per_kg_prior: NormalPrior
    source_doc: str = Field(min_length=3)

    @model_validator(mode="after")
    def validate_ranges(self) -> RegulationSpec:
        if not (0.0 <= self.fuel_start_kg_range[0] <= self.fuel_start_kg_range[1]):
            raise ValueError("fuel_start_kg_range must satisfy 0 <= min <= max.")
        if not (0.0 <= self.m_burn_kg_per_lap_range[0] <= self.m_burn_kg_per_lap_range[1]):
            raise ValueError("m_burn_kg_per_lap_range must satisfy 0 <= min <= max.")
        if self.alpha_s_per_kg_prior.mean <= 0.0:
            raise ValueError("alpha_s_per_kg_prior.mean must be > 0 (heavier car is slower).")
        if self.min_dry_compounds > len(self.allowed_dry_compounds):
            raise ValueError("min_dry_compounds cannot exceed allowed_dry_compounds.")
        return self


class CleaningSpec(StrictModel):
    min_stint_laps: int = Field(ge=4)
    k_mad: float = Field(gt=1.0)
    min_sigma_s: float = Field(gt=0.0)
    traffic_interval_s: float = Field(gt=0.0)
    min_temp_span_c: float = Field(gt=0.0)


class BayesianSpec(StrictModel):
    power_prior_lambda: float = Field(ge=0.0, le=1.0)
    ridge_floor: float = Field(gt=0.0, le=1e-2)
    sprint_variance_multiplier: float = Field(ge=1.0)
    cliff_age_grid_laps: tuple[int, ...] = Field(min_length=1)
    warmup_tau_grid_laps: tuple[float, ...] = Field(min_length=1)
    track_evo_tau_grid_s: tuple[float, ...] = Field(min_length=1)
    max_nonphysical_reject_rate: float = Field(gt=0.0, le=1.0)


class TrackSpec(StrictModel):
    track_id: str = Field(min_length=2)
    archetype: Literal["HIGH_DEG", "LOW_DEG_HIGH_SPEED", "HIGH_SC"]
    weekend_format: WeekendFormat = WeekendFormat.STANDARD
    total_laps: int = Field(ge=10, le=120)
    base_lap_s: float = Field(gt=30.0, le=200.0)
    ref_track_temp_c: float
    pit_loss_green_s: float = Field(ge=0.0)
    pit_loss_vsc_s: float = Field(ge=0.0)
    pit_loss_sc_s: float = Field(ge=0.0)
    pit_stationary_lognorm: LogNormParams
    sc_base_hazard_per_lap: float = Field(ge=0.0, le=1.0)
    vsc_base_hazard_per_lap: float = Field(ge=0.0, le=1.0)
    sc_lap1_hazard_mult: float = Field(ge=1.0)
    sc_restart_hazard_mult: float = Field(ge=1.0)
    sc_duration_dist: DiscreteDurationDist
    vsc_duration_dist: DiscreteDurationDist
    sc_pace_factor: float = Field(gt=1.0)
    vsc_pace_factor: float = Field(gt=1.0)
    sc_catchup_delta_s: float = Field(ge=0.0)
    sc_queue_gap_s: float = Field(gt=0.0)
    follow_gap_s: float = Field(gt=0.0)
    dirty_air_net_delta_s: float
    overtake_threshold_s: float = Field(ge=0.0)
    overtake_override_delta_s: float = Field(ge=0.0)
    verification_status: VerificationStatus = VerificationStatus.NEEDS_VERIFICATION

    @model_validator(mode="after")
    def validate_physics_order(self) -> TrackSpec:
        if not (self.pit_loss_sc_s <= self.pit_loss_vsc_s <= self.pit_loss_green_s):
            raise ValueError("Must satisfy pit_loss_sc_s <= pit_loss_vsc_s <= pit_loss_green_s.")
        if self.sc_pace_factor < self.vsc_pace_factor:
            raise ValueError("SC pace factor must be >= VSC pace factor.")
        if self.sc_base_hazard_per_lap + self.vsc_base_hazard_per_lap > 1.0:
            raise ValueError("Combined SC + VSC base hazard per lap cannot exceed 1.0.")
        return self


class MonteCarloSpec(StrictModel):
    n_iters: int = Field(ge=1)
    seed: int = Field(ge=0)
    use_crn: bool = True
    cvar_alpha: float = Field(gt=0.0, lt=0.5)
    opponent_cover_prob: float = Field(ge=0.0, le=1.0)
    single_strategy_budget_ms: float = Field(gt=0.0)
    sweep_budget_s: float = Field(gt=0.0)


class DataSourceSpec(StrictModel):
    primary_source: Literal["fastf1"] = "fastf1"
    enrichment_source: Literal["openf1", "none"] = "openf1"
    cache_dir: str = "data_cache"
    offline_only: bool = True
    paid_endpoints_allowed: Literal[False] = False


class SimulationConfig(StrictModel):
    run_id: str = Field(min_length=2)
    as_of_timestamp: datetime
    regulation: RegulationSpec
    cleaning: CleaningSpec
    bayesian: BayesianSpec
    track: TrackSpec
    mc: MonteCarloSpec
    data_sources: DataSourceSpec

    @model_validator(mode="after")
    def validate_utc_timestamp(self) -> SimulationConfig:
        if self.as_of_timestamp.tzinfo is None:
            raise ValueError("as_of_timestamp must be timezone-aware (UTC).")
        if self.as_of_timestamp.utcoffset() != UTC.utcoffset(self.as_of_timestamp):
            raise ValueError("as_of_timestamp must be in UTC.")
        return self