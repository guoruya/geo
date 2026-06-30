from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any
from uuid import uuid4

from .constants import (
    AggregationStatus,
    EvidenceLevel,
    GapType,
    InputDimension,
    MissingReason,
    RelatedObjectType,
    Priority,
    RecommendationStatus,
    RecommendationType,
    Severity,
    DiagnosisStatus,
    ScoreDimension,
    TriggerType,
    WorkbenchType,
)


@dataclass(frozen=True)
class DiagnosisTrigger:
    tenant_id: str
    product_id: str
    trigger_type: TriggerType
    triggered_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    detection_batch_id: str | None = None
    requested_by: str | None = None


@dataclass(frozen=True)
class DiagnosisContext:
    diagnosis_id: str
    tenant_id: str
    product_id: str
    trigger_type: TriggerType
    triggered_at: datetime
    detection_batch_id: str | None = None
    requested_by: str | None = None

    @classmethod
    def from_trigger(cls, trigger: DiagnosisTrigger) -> "DiagnosisContext":
        return cls(
            diagnosis_id=str(uuid4()),
            tenant_id=trigger.tenant_id,
            product_id=trigger.product_id,
            trigger_type=trigger.trigger_type,
            triggered_at=trigger.triggered_at,
            detection_batch_id=trigger.detection_batch_id,
            requested_by=trigger.requested_by,
        )


@dataclass(frozen=True)
class SnapshotSource:
    object_id: str
    source: str
    version: str | None = None
    captured_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))


@dataclass(frozen=True)
class SnapshotPayload:
    dimension: InputDimension
    data: Any
    source: SnapshotSource


@dataclass(frozen=True)
class MissingDimension:
    dimension: InputDimension
    reason: MissingReason
    message: str


@dataclass(frozen=True)
class SnapshotReference:
    diagnosis_id: str
    tenant_id: str
    product_id: str
    dimension: InputDimension
    object_id: str
    source: str
    version: str | None
    captured_at: datetime


@dataclass(frozen=True)
class DiagnosisInputSnapshot:
    context: DiagnosisContext
    status: AggregationStatus
    payloads: dict[InputDimension, SnapshotPayload]
    missing_dimensions: tuple[MissingDimension, ...]
    undetermined_dimensions: tuple[InputDimension, ...]
    references: tuple[SnapshotReference, ...]


@dataclass(frozen=True)
class RelatedObject:
    type: RelatedObjectType
    object_id: str
    label: str | None = None


@dataclass(frozen=True)
class DiagnosisGapItem:
    diagnosis_id: str
    tenant_id: str
    product_id: str
    gap_type: GapType
    severity: Severity
    evidence_level: EvidenceLevel
    rule_code: str
    description: str
    reason: str
    suggested_action: str
    related_objects: tuple[RelatedObject, ...] = ()


@dataclass(frozen=True)
class DimensionScore:
    dimension: ScoreDimension
    score: float | None
    undetermined: bool = False
    reason: str | None = None


@dataclass(frozen=True)
class DiagnosisResult:
    diagnosis_id: str
    tenant_id: str
    product_id: str
    status: DiagnosisStatus
    total_score: float | None
    dimension_scores: tuple[DimensionScore, ...]
    summary: str
    items: tuple[DiagnosisGapItem, ...]
    undetermined_dimensions: tuple[InputDimension, ...]
    references: tuple[SnapshotReference, ...]


@dataclass(frozen=True)
class OptimizationRecommendation:
    recommendation_id: str
    diagnosis_id: str
    tenant_id: str
    product_id: str
    source_rule_code: str
    recommendation_type: RecommendationType
    priority: Priority
    workbench: WorkbenchType
    status: RecommendationStatus
    expected_output: str
    evidence_level: EvidenceLevel
    basis: str
    related_gap: DiagnosisGapItem


@dataclass(frozen=True)
class ProductDiagnosisView:
    diagnosis_id: str
    tenant_id: str
    product_id: str
    total_score: float | None
    dimension_scores: tuple[DimensionScore, ...]
    summary: str
    top_gaps: tuple[DiagnosisGapItem, ...]
    recommendations: tuple[OptimizationRecommendation, ...]


@dataclass(frozen=True)
class PromptDiagnosisView:
    diagnosis_id: str
    tenant_id: str
    product_id: str
    prompt_id: str
    gaps: tuple[DiagnosisGapItem, ...]
    recommendations: tuple[OptimizationRecommendation, ...]


@dataclass(frozen=True)
class RecommendationListView:
    tenant_id: str
    recommendations: tuple[OptimizationRecommendation, ...]


@dataclass(frozen=True)
class DiagnosisDetailView:
    result: DiagnosisResult
    recommendations: tuple[OptimizationRecommendation, ...]
