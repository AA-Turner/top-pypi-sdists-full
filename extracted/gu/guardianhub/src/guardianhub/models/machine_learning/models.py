# =============================================================================
# 📈 TIME SERIES ANOMALY DETECTION ENGINE
# =============================================================================

from typing import List, Dict, Any, Optional, TypeVar, Generic
from pydantic import BaseModel, Field, field_validator, ConfigDict
from enum import Enum

from ..base import SovereignModel
from ..registry.registry import register_model


class BenchmarkResult:
    def __init__(self, model_name: str):
        self.model_name = model_name
        self.forecast_metrics: Optional[Dict[str, float]] = None
        self.anomaly_rate: Optional[float] = None
        self.anomalies: Optional[List[bool]] = None
        self.params: Optional[Dict[str, Any]] = None
        self.runtime_sec: Optional[float] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "model_name": self.model_name,
            "forecast_metrics": self.forecast_metrics,
            "anomaly_rate": self.anomaly_rate,
            "anomalies_count": sum(self.anomalies) if self.anomalies else 0,
            "params": self.params,
            "runtime_sec": self.runtime_sec
        }


# =============================================================================
# 📜 UNIFIED PANINIAN CONTRACT SCHEMA
# =============================================================================
@register_model
class PaninianPredictionContract(BaseModel):
    domain: str = Field(..., description="Target domain: 'error_lexicon', 'purpose_codes', 'document_types'")
    canonical_label: str = Field(..., description="Canonical category/purpose/fault label")
    confidence: float = Field(..., description="Confidence score between 0.0 and 1.0")
    pratipadika_key: str = Field("sāmānya_yantra", description="Pāṇinian noun stem identifier")
    sutra_id: str = Field("1.1.1", description="Primary Ashtadhyayi Sūtra identifier")
    action_directive: str = Field("EXECUTE_INSPECTION", description="Downstream execution directive")
    governance_tier: str = Field("AUTONOMOUS_AIOPS_HOTFIX", description="Governance tier")
    source_tier: str = Field(..., description="Matched cascade tier: 'rule_tier', 'vector_cnn_tier', 'llm_tier'")
    reason: str = Field(..., description="Human-readable decision rationale")
    triggers: List[str] = Field(default_factory=list, description="Extracted keyword/token triggers")
    metadata: Dict[str, Any] = Field(default_factory=dict, description="Diagnostic telemetry")