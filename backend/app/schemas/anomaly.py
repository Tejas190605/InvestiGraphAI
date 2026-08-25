import datetime
from typing import Any
import uuid

from pydantic import BaseModel, Field


class MLRunCreateRequest(BaseModel):

    n_estimators: int = Field(default=200, ge=100, le=500, description="Number of trees in IsolationForest (100-500)")
    contamination: float | str = Field(default="auto", description="Contamination factor for IsolationForest")


class RiskIndicatorItem(BaseModel):

    code: str
    label: str
    severity: str  # LOW, MEDIUM, HIGH, CRITICAL
    explanation: str
    feature: str
    value: float | int | str
    threshold: float | int | str


class FeatureDeviationItem(BaseModel):

    feature: str
    label: str
    observed_value: float
    case_baseline: float
    deviation_percent: float
    explanation: str


class AnomalyScoreItem(BaseModel):

    id: uuid.UUID
    ml_run_id: uuid.UUID
    case_id: uuid.UUID
    entity_id: uuid.UUID
    canonical_name: str
    entity_type: str
    entity_display_id: str
    anomaly_score: float
    investigation_score: float
    priority: str  # LOW, MODERATE, HIGH, VERY_HIGH
    raw_score: float
    feature_snapshot: dict[str, Any]
    explanations: list[str]
    indicators: list[RiskIndicatorItem]
    created_at: datetime.datetime


class MLRunResponse(BaseModel):

    id: uuid.UUID
    case_id: uuid.UUID
    model_name: str
    model_version: str
    algorithm: str
    parameters: dict[str, Any]
    feature_names: list[str]
    entity_count: int
    status: str  # PENDING, COMPLETED, FAILED, INSUFFICIENT_DATA
    error_message: str | None = None
    created_by_id: uuid.UUID
    created_at: datetime.datetime
    completed_at: datetime.datetime | None = None


class PriorityDistributionItem(BaseModel):

    priority: str
    count: int
    percentage: float


class AnomalySummaryResponse(BaseModel):

    case_id: uuid.UUID
    latest_run: MLRunResponse | None = None
    total_entities_analyzed: int = 0
    anomalous_entities_count: int = 0
    high_priority_count: int = 0
    very_high_priority_count: int = 0
    priority_distribution: list[PriorityDistributionItem] = []
    top_anomalous_entities: list[AnomalyScoreItem] = []
    has_insufficient_data: bool = False
    message: str | None = None


class EntityAnomalyDetailResponse(BaseModel):

    entity_id: uuid.UUID
    canonical_name: str
    entity_type: str
    entity_display_id: str
    anomaly_score: float
    investigation_score: float
    priority: str
    rank: int | None = None
    feature_deviations: list[FeatureDeviationItem] = []
    risk_indicators: list[RiskIndicatorItem] = []
    explanations: list[str] = []
    feature_snapshot: dict[str, Any] = {}
    ml_run: MLRunResponse | None = None
