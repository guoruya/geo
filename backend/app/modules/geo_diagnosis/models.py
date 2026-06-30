from __future__ import annotations

from dataclasses import dataclass, field

from .constants import AggregationStatus, InputDimension
from .schemas import (
    DiagnosisContext,
    DiagnosisGapItem,
    DiagnosisResult,
    MissingDimension,
    OptimizationRecommendation,
    SnapshotReference,
)


@dataclass
class DiagnosisInputRecord:
    context: DiagnosisContext
    status: AggregationStatus
    missing_dimensions: tuple[MissingDimension, ...]
    undetermined_dimensions: tuple[InputDimension, ...]
    references: tuple[SnapshotReference, ...]
    payload_count: int
    id: str = field(init=False)

    def __post_init__(self) -> None:
        self.id = self.context.diagnosis_id


@dataclass
class DiagnosisGapRecord:
    diagnosis_id: str
    tenant_id: str
    product_id: str
    items: tuple[DiagnosisGapItem, ...]

    @property
    def id(self) -> str:
        return self.diagnosis_id


@dataclass
class DiagnosisResultRecord:
    result: DiagnosisResult

    @property
    def id(self) -> str:
        return self.result.diagnosis_id


@dataclass
class OptimizationRecommendationRecord:
    diagnosis_id: str
    tenant_id: str
    product_id: str
    recommendations: tuple[OptimizationRecommendation, ...]

    @property
    def id(self) -> str:
        return self.diagnosis_id
