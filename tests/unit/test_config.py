from __future__ import annotations

from datetime import UTC, datetime, timedelta, timezone
from pathlib import Path
from typing import Any

import pytest
import yaml
from pydantic import ValidationError

from f1_strategy_sim.schemas.config import (
    RegulationSpec,
    SimulationConfig,
    VerificationStatus,
)

REPO_ROOT = Path(__file__).resolve().parents[2]


def _base_config_dict() -> dict[str, Any]:
    reg_path = REPO_ROOT / "configs" / "regulations" / "fia_2025_sandbox.yaml"
    regulation = yaml.safe_load(reg_path.read_text(encoding="utf-8"))
    return {
        "run_id": "sprint0_smoke",
        "as_of_timestamp": datetime(2025, 7, 6, 14, 0, tzinfo=UTC),
        "regulation": regulation,
        "cleaning": {
            "min_stint_laps": 5,
            "k_mad": 3.5,
            "min_sigma_s": 0.05,
            "traffic_interval_s": 1.2,
            "min_temp_span_c": 3.0,
        },
        "bayesian": {
            "power_prior_lambda": 0.2,
            "ridge_floor": 1e-4,
            "sprint_variance_multiplier": 2.0,
            "cliff_age_grid_laps": [12, 16, 20, 24],
            "warmup_tau_grid_laps": [1.0, 2.0],
            "track_evo_tau_grid_s": [1200.0, 2400.0],
            "max_nonphysical_reject_rate": 0.10,
        },
        "track": {
            "track_id": "sandbox_high_deg",
            "archetype": "HIGH_DEG",
            "weekend_format": "STANDARD",
            "total_laps": 57,
            "base_lap_s": 92.0,
            "ref_track_temp_c": 35.0,
            "pit_loss_green_s": 21.0,
            "pit_loss_vsc_s": 14.0,
            "pit_loss_sc_s": 11.0,
            "pit_stationary_lognorm": {
                "t_min_s": 1.9,
                "mu_ln": -0.35,
                "sigma_ln": 0.45,
                "source_note": "Synthetic sandbox prior for shifted log-normal pit stop.",
            },
            "sc_base_hazard_per_lap": 0.03,
            "vsc_base_hazard_per_lap": 0.02,
            "sc_lap1_hazard_mult": 4.0,
            "sc_restart_hazard_mult": 2.5,
            "sc_duration_dist": {"laps": [3, 4, 5], "probs": [0.3, 0.5, 0.2]},
            "vsc_duration_dist": {"laps": [1, 2, 3], "probs": [0.3, 0.5, 0.2]},
            "sc_pace_factor": 1.40,
            "vsc_pace_factor": 1.25,
            "sc_catchup_delta_s": 18.0,
            "sc_queue_gap_s": 0.8,
            "follow_gap_s": 0.7,
            "dirty_air_net_delta_s": 0.35,
            "overtake_threshold_s": 0.8,
            "overtake_override_delta_s": 0.2,
        },
        "mc": {
            "n_iters": 10000,
            "seed": 42,
            "use_crn": True,
            "cvar_alpha": 0.10,
            "opponent_cover_prob": 0.5,
            "single_strategy_budget_ms": 1000.0,
            "sweep_budget_s": 30.0,
        },
        "data_sources": {
            "primary_source": "fastf1",
            "enrichment_source": "openf1",
            "cache_dir": "data_cache",
            "offline_only": True,
            "paid_endpoints_allowed": False,
        },
    }


def test_valid_sandbox_config_loads() -> None:
    cfg = SimulationConfig.model_validate(_base_config_dict())
    assert cfg.regulation.season_year == 2025
    assert cfg.data_sources.paid_endpoints_allowed is False


def test_2026_config_preserves_needs_verification_flags() -> None:
    reg_path = REPO_ROOT / "configs" / "regulations" / "fia_2026.yaml"
    reg = RegulationSpec.model_validate(yaml.safe_load(reg_path.read_text(encoding="utf-8")))
    assert reg.grid_size_status is VerificationStatus.NEEDS_VERIFICATION
    assert reg.fuel_rules_status is VerificationStatus.NEEDS_VERIFICATION
    assert reg.alpha_s_per_kg_prior.verification_status is VerificationStatus.NEEDS_VERIFICATION


def test_extra_field_is_rejected() -> None:
    data = _base_config_dict()
    data["unexpected_key"] = 123
    with pytest.raises(ValidationError):
        SimulationConfig.model_validate(data)


def test_paid_endpoints_are_blocked() -> None:
    data = _base_config_dict()
    data["data_sources"]["paid_endpoints_allowed"] = True
    with pytest.raises(ValidationError):
        SimulationConfig.model_validate(data)


def test_non_utc_or_naive_timestamp_is_rejected() -> None:
    data = _base_config_dict()
    data["as_of_timestamp"] = datetime(2025, 7, 6, 14, 0)
    with pytest.raises(ValidationError):
        SimulationConfig.model_validate(data)

    data["as_of_timestamp"] = datetime(2025, 7, 6, 16, 0, tzinfo=timezone(timedelta(hours=2)))
    with pytest.raises(ValidationError):
        SimulationConfig.model_validate(data)


def test_pit_loss_physics_order_is_enforced() -> None:
    data = _base_config_dict()
    data["track"]["pit_loss_sc_s"] = 25.0
    with pytest.raises(ValidationError):
        SimulationConfig.model_validate(data)


def test_negative_alpha_prior_is_rejected() -> None:
    data = _base_config_dict()
    data["regulation"]["alpha_s_per_kg_prior"]["mean"] = -0.03
    with pytest.raises(ValidationError):
        SimulationConfig.model_validate(data)