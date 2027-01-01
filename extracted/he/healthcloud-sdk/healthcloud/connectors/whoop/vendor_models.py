"""Generated snake_case vendor response models.  Do not edit by hand."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable, Dict, List, Literal, Optional, Set, Tuple, Union

from ...models.base import ApiModel, JsonValue

@dataclass
class WhoopOAuthTokenResponse(ApiModel):
    access_token: Optional[str] = None
    refresh_token: Optional[str] = None
    expires_in: Optional[int] = None
    token_type: Optional[str] = None
    scope: Optional[str] = None

@dataclass
class WhoopPartnerTokenResponse(ApiModel):
    access_token: Optional[str] = None
    expires_in: Optional[int] = None
    token_type: Optional[str] = None

@dataclass
class WhoopUserBasicProfile(ApiModel):
    user_id: Optional[int] = None
    email: Optional[str] = None
    first_name: Optional[str] = None
    last_name: Optional[str] = None

@dataclass
class WhoopUserBodyMeasurement(ApiModel):
    height_meter: Optional[float] = None
    weight_kilogram: Optional[float] = None
    max_heart_rate: Optional[int] = None

@dataclass
class WhoopCycleScore(ApiModel):
    strain: Optional[float] = None
    kilojoule: Optional[float] = None
    average_heart_rate: Optional[int] = None
    max_heart_rate: Optional[int] = None

@dataclass
class WhoopCycle(ApiModel):
    id: Optional[int] = None
    user_id: Optional[int] = None
    created_at: Optional[str] = None
    updated_at: Optional[str] = None
    start: Optional[str] = None
    end: Optional[str] = None
    timezone_offset: Optional[str] = None
    score_state: Optional[str] = None
    score: Optional[WhoopCycleScore] = None

@dataclass
class WhoopPaginatedCycleResponse(ApiModel):
    records: Optional[list[WhoopCycle]] = None
    next_token: Optional[str] = None

@dataclass
class WhoopSleepStageSummary(ApiModel):
    total_in_bed_time_milli: Optional[int] = None
    total_awake_time_milli: Optional[int] = None
    total_no_data_time_milli: Optional[int] = None
    total_light_sleep_time_milli: Optional[int] = None
    total_slow_wave_sleep_time_milli: Optional[int] = None
    total_rem_sleep_time_milli: Optional[int] = None
    sleep_cycle_count: Optional[int] = None
    disturbance_count: Optional[int] = None

@dataclass
class WhoopSleepNeeded(ApiModel):
    baseline_milli: Optional[int] = None
    need_from_sleep_debt_milli: Optional[int] = None
    need_from_recent_strain_milli: Optional[int] = None
    need_from_recent_nap_milli: Optional[int] = None

@dataclass
class WhoopSleepScore(ApiModel):
    stage_summary: Optional[WhoopSleepStageSummary] = None
    sleep_needed: Optional[WhoopSleepNeeded] = None
    respiratory_rate: Optional[float] = None
    sleep_performance_percentage: Optional[float] = None
    sleep_consistency_percentage: Optional[float] = None
    sleep_efficiency_percentage: Optional[float] = None

@dataclass
class WhoopSleep(ApiModel):
    id: Optional[str] = None
    cycle_id: Optional[int] = None
    v1_id: Optional[int] = None
    user_id: Optional[int] = None
    created_at: Optional[str] = None
    updated_at: Optional[str] = None
    start: Optional[str] = None
    end: Optional[str] = None
    timezone_offset: Optional[str] = None
    nap: Optional[bool] = None
    score_state: Optional[str] = None
    score: Optional[WhoopSleepScore] = None

@dataclass
class WhoopPaginatedSleepResponse(ApiModel):
    records: Optional[list[WhoopSleep]] = None
    next_token: Optional[str] = None

@dataclass
class WhoopRecoveryScore(ApiModel):
    user_calibrating: Optional[bool] = None
    recovery_score: Optional[float] = None
    resting_heart_rate: Optional[float] = None
    hrv_rmssd_milli: Optional[float] = None
    spo2_percentage: Optional[float] = None
    skin_temp_celsius: Optional[float] = None

@dataclass
class WhoopRecovery(ApiModel):
    cycle_id: Optional[int] = None
    sleep_id: Optional[str] = None
    user_id: Optional[int] = None
    created_at: Optional[str] = None
    updated_at: Optional[str] = None
    score_state: Optional[str] = None
    score: Optional[WhoopRecoveryScore] = None

@dataclass
class WhoopRecoveryCollection(ApiModel):
    records: Optional[list[WhoopRecovery]] = None
    next_token: Optional[str] = None

@dataclass
class WhoopZoneDurations(ApiModel):
    zone_zero_milli: Optional[int] = None
    zone_one_milli: Optional[int] = None
    zone_two_milli: Optional[int] = None
    zone_three_milli: Optional[int] = None
    zone_four_milli: Optional[int] = None
    zone_five_milli: Optional[int] = None

@dataclass
class WhoopWorkoutScore(ApiModel):
    strain: Optional[float] = None
    average_heart_rate: Optional[int] = None
    max_heart_rate: Optional[int] = None
    kilojoule: Optional[float] = None
    percent_recorded: Optional[float] = None
    distance_meter: Optional[float] = None
    altitude_gain_meter: Optional[float] = None
    altitude_change_meter: Optional[float] = None
    zone_durations: Optional[WhoopZoneDurations] = None

@dataclass
class WhoopWorkout(ApiModel):
    id: Optional[str] = None
    v1_id: Optional[int] = None
    user_id: Optional[int] = None
    created_at: Optional[str] = None
    updated_at: Optional[str] = None
    start: Optional[str] = None
    end: Optional[str] = None
    timezone_offset: Optional[str] = None
    sport_name: Optional[str] = None
    sport_id: Optional[int] = None
    score_state: Optional[str] = None
    score: Optional[WhoopWorkoutScore] = None

@dataclass
class WhoopWorkoutCollection(ApiModel):
    records: Optional[list[WhoopWorkout]] = None
    next_token: Optional[str] = None

@dataclass
class WhoopActivityIdMappingResponse(ApiModel):
    v2_activity_id: Optional[str] = None

@dataclass
class WhoopPatientCore(ApiModel):
    id: Optional[str] = None
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    birth_date: Optional[str] = None

@dataclass
class WhoopServiceRequest(ApiModel):
    id: Optional[str] = None
    status: Optional[str] = None
    intent: Optional[str] = None
    code: Optional[str] = None
    task_business_status: Optional[str] = None
    task_description: Optional[str] = None

@dataclass
class WhoopLabRequisition(ApiModel):
    id: Optional[str] = None
    created_at: Optional[str] = None
    updated_at: Optional[str] = None
    service_requests: Optional[list[WhoopServiceRequest]] = None
    patient: Optional[WhoopPatientCore] = None

@dataclass
class ImportVitalsUser(ApiModel):
    email: Optional[str] = None
    tenant_id: Optional[str] = None

@dataclass
class ImportVitalRecord(ApiModel):
    id: Optional[str] = None
    type: Optional[str] = None
    value: Optional[float] = None
    unit: Optional[str] = None
    start_date: Optional[str] = None
    end_date: Optional[str] = None
    source_name: Optional[str] = None
    source_platform: Optional[str] = None

@dataclass
class ImportVitalsRequest(ApiModel):
    records: list[ImportVitalRecord] = field(default_factory=list)
    device_platform: Optional[str] = None
    sync_timestamp: Optional[str] = None
    user: Optional[ImportVitalsUser] = None
