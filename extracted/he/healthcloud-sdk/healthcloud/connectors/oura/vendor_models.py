"""Generated snake_case vendor response models.  Do not edit by hand."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable, Dict, List, Literal, Optional, Set, Tuple, Union

from ...models.base import ApiModel, JsonValue

@dataclass
class OuraOAuthTokenResponse(ApiModel):
    access_token: Optional[str] = None
    refresh_token: Optional[str] = None
    expires_in: Optional[int] = None
    token_type: Optional[str] = None

@dataclass
class OuraMultiDocumentResponse(ApiModel):
    data: Optional[List[dict]] = None
    next_token: Optional[str] = None

@dataclass
class OuraTimeSeriesResponse(ApiModel):
    data: Optional[List[dict]] = None
    next_token: Optional[str] = None

@dataclass
class OuraPersonalInfo(ApiModel):
    id: Optional[str] = None
    age: Optional[int] = None
    weight: Optional[float] = None
    height: Optional[float] = None
    biological_sex: Optional[str] = None
    email: Optional[str] = None

@dataclass
class OuraActivityContributors(ApiModel):
    meet_daily_targets: Optional[int] = None
    move_every_hour: Optional[int] = None
    recovery_time: Optional[int] = None
    stay_active: Optional[int] = None
    training_frequency: Optional[int] = None
    training_volume: Optional[int] = None

@dataclass
class OuraDailyActivity(ApiModel):
    id: Optional[str] = None
    day: Optional[str] = None
    timestamp: Optional[str] = None
    score: Optional[int] = None
    active_calories: Optional[int] = None
    steps: Optional[int] = None
    total_calories: Optional[int] = None
    equivalent_walking_distance: Optional[int] = None
    high_activity_time: Optional[int] = None
    medium_activity_time: Optional[int] = None
    low_activity_time: Optional[int] = None
    sedentary_time: Optional[int] = None
    resting_time: Optional[int] = None
    non_wear_time: Optional[int] = None
    inactivity_alerts: Optional[int] = None
    average_met_minutes: Optional[float] = None
    target_calories: Optional[int] = None
    target_meters: Optional[int] = None
    meters_to_target: Optional[int] = None
    contributors: Optional[dict] = None

@dataclass
class OuraSleepContributors(ApiModel):
    deep_sleep: Optional[int] = None
    efficiency: Optional[int] = None
    latency: Optional[int] = None
    rem_sleep: Optional[int] = None
    restfulness: Optional[int] = None
    timing: Optional[int] = None
    total_sleep: Optional[int] = None

@dataclass
class OuraDailySleep(ApiModel):
    id: Optional[str] = None
    day: Optional[str] = None
    timestamp: Optional[str] = None
    score: Optional[int] = None
    contributors: Optional[dict] = None

@dataclass
class OuraSleep(ApiModel):
    id: Optional[str] = None
    day: Optional[str] = None
    bedtime_start: Optional[str] = None
    bedtime_end: Optional[str] = None
    average_breath: Optional[float] = None
    average_heart_rate: Optional[float] = None
    average_hrv: Optional[int] = None
    awake_time: Optional[int] = None
    deep_sleep_duration: Optional[int] = None
    light_sleep_duration: Optional[int] = None
    rem_sleep_duration: Optional[int] = None
    total_sleep_duration: Optional[int] = None
    time_in_bed: Optional[int] = None
    efficiency: Optional[int] = None
    latency: Optional[int] = None
    lowest_heart_rate: Optional[int] = None
    restless_periods: Optional[int] = None
    type: Optional[str] = None
    period: Optional[int] = None
    low_battery_alert: Optional[bool] = None

@dataclass
class OuraReadinessContributors(ApiModel):
    activity_balance: Optional[int] = None
    body_temperature: Optional[int] = None
    hrv_balance: Optional[int] = None
    previous_day_activity: Optional[int] = None
    previous_night: Optional[int] = None
    recovery_index: Optional[int] = None
    resting_heart_rate: Optional[int] = None
    sleep_balance: Optional[int] = None
    sleep_regularity: Optional[int] = None

@dataclass
class OuraDailyReadiness(ApiModel):
    id: Optional[str] = None
    day: Optional[str] = None
    timestamp: Optional[str] = None
    score: Optional[int] = None
    temperature_deviation: Optional[float] = None
    temperature_trend_deviation: Optional[float] = None
    contributors: Optional[dict] = None

@dataclass
class OuraHeartRate(ApiModel):
    bpm: Optional[int] = None
    source: Optional[str] = None
    timestamp: Optional[str] = None

@dataclass
class OuraWorkout(ApiModel):
    id: Optional[str] = None
    activity: Optional[str] = None
    calories: Optional[float] = None
    day: Optional[str] = None
    distance: Optional[float] = None
    start_datetime: Optional[str] = None
    end_datetime: Optional[str] = None
    intensity: Optional[str] = None
    label: Optional[str] = None
    source: Optional[str] = None

@dataclass
class OuraSpO2Percentage(ApiModel):
    average: Optional[float] = None

@dataclass
class OuraDailySpO2(ApiModel):
    id: Optional[str] = None
    day: Optional[str] = None
    spo2_percentage: Optional[dict] = None
    breathing_disturbance_index: Optional[int] = None

@dataclass
class OuraDailyStress(ApiModel):
    id: Optional[str] = None
    day: Optional[str] = None
    stress_high: Optional[int] = None
    recovery_high: Optional[int] = None
    day_summary: Optional[str] = None

@dataclass
class OuraResilienceContributors(ApiModel):
    sleep_recovery: Optional[float] = None
    daytime_recovery: Optional[float] = None
    stress: Optional[float] = None

@dataclass
class OuraDailyResilience(ApiModel):
    id: Optional[str] = None
    day: Optional[str] = None
    level: Optional[str] = None
    contributors: Optional[dict] = None

@dataclass
class OuraDailyCardiovascularAge(ApiModel):
    day: Optional[str] = None
    vascular_age: Optional[int] = None

@dataclass
class OuraVO2Max(ApiModel):
    id: Optional[str] = None
    day: Optional[str] = None
    timestamp: Optional[str] = None
    vo2_max: Optional[float] = None

@dataclass
class OuraRingConfiguration(ApiModel):
    id: Optional[str] = None
    color: Optional[str] = None
    design: Optional[str] = None
    firmware_version: Optional[str] = None
    hardware_type: Optional[str] = None
    set_up_at: Optional[str] = None
    size: Optional[int] = None

@dataclass
class OuraSession(ApiModel):
    id: Optional[str] = None
    day: Optional[str] = None
    start_datetime: Optional[str] = None
    end_datetime: Optional[str] = None
    type: Optional[str] = None
    mood: Optional[str] = None

@dataclass
class OuraSleepTimeWindow(ApiModel):
    day_tz: Optional[int] = None
    end_offset: Optional[int] = None
    start_offset: Optional[int] = None

@dataclass
class OuraSleepTime(ApiModel):
    id: Optional[str] = None
    day: Optional[str] = None
    optimal_bedtime: Optional[dict] = None
    recommendation: Optional[str] = None
    status: Optional[str] = None

@dataclass
class OuraTag(ApiModel):
    id: Optional[str] = None
    day: Optional[str] = None
    text: Optional[str] = None
    timestamp: Optional[str] = None
    tags: Optional[List[str]] = None

@dataclass
class OuraEnhancedTag(ApiModel):
    id: Optional[str] = None
    tag_type_code: Optional[str] = None
    start_time: Optional[str] = None
    end_time: Optional[str] = None
    start_day: Optional[str] = None
    end_day: Optional[str] = None
    comment: Optional[str] = None
    custom_name: Optional[str] = None

@dataclass
class OuraRestModeEpisode(ApiModel):
    tags: Optional[List[str]] = None
    timestamp: Optional[str] = None

@dataclass
class OuraRestModePeriod(ApiModel):
    id: Optional[str] = None
    start_day: Optional[str] = None
    end_day: Optional[str] = None
    start_time: Optional[str] = None
    end_time: Optional[str] = None
    episodes: Optional[List[dict]] = None
