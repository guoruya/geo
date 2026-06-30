from __future__ import annotations

from uuid import uuid5, NAMESPACE_URL

from ..constants import (
    EvidenceLevel,
    GapType,
    Priority,
    RecommendationStatus,
    RecommendationType,
    Severity,
    WorkbenchType,
)
from ..models import OptimizationRecommendationRecord
from ..repositories import OptimizationRecommendationRepository
from ..schemas import DiagnosisGapItem, DiagnosisResult, OptimizationRecommendation


GAP_RECOMMENDATION_MAPPING = {
    GapType.PRODUCT_PROFILE: (
        RecommendationType.PRODUCT_DATA_COMPLETION,
        WorkbenchType.PRODUCT_DATA,
        "补全商品资料或参数。",
    ),
    GapType.EVIDENCE: (
        RecommendationType.EVIDENCE_SUPPLEMENT,
        WorkbenchType.EVIDENCE_LIBRARY,
        "补充、替换或公开化证据。",
    ),
    GapType.COMPLIANCE: (
        RecommendationType.EVIDENCE_SUPPLEMENT,
        WorkbenchType.EVIDENCE_LIBRARY,
        "处理证据合规风险。",
    ),
    GapType.CONTENT: (
        RecommendationType.CONTENT_CREATION,
        WorkbenchType.CONTENT_STUDIO,
        "创建或补充内容资产。",
    ),
    GapType.AI_PERFORMANCE: (
        RecommendationType.CONTENT_CREATION,
        WorkbenchType.CONTENT_STUDIO,
        "优化内容和证据以改善 AI 推荐表现。",
    ),
    GapType.TECHNICAL: (
        RecommendationType.TECH_DISCOVERABILITY,
        WorkbenchType.TECH_DISCOVERABILITY,
        "优化页面结构化数据和可发现性。",
    ),
    GapType.COMPETITOR: (
        RecommendationType.MANUAL_ANALYSIS,
        WorkbenchType.MANUAL_REVIEW,
        "人工确认竞品差距后制定动作。",
    ),
    GapType.RETEST: (
        RecommendationType.RETEST,
        WorkbenchType.RETEST_TASK,
        "补齐输入后安排复测。",
    ),
}


class RecommendationGenerationService:
    def __init__(
        self,
        repository: OptimizationRecommendationRepository | None = None,
    ) -> None:
        self.repository = repository

    def generate(
        self, result: DiagnosisResult
    ) -> tuple[OptimizationRecommendation, ...]:
        recommendations = tuple(
            self._recommendation(result, item) for item in result.items
        )
        if self.repository is not None:
            self.repository.save(
                OptimizationRecommendationRecord(
                    diagnosis_id=result.diagnosis_id,
                    tenant_id=result.tenant_id,
                    product_id=result.product_id,
                    recommendations=recommendations,
                )
            )
        return recommendations

    def _recommendation(
        self, result: DiagnosisResult, item: DiagnosisGapItem
    ) -> OptimizationRecommendation:
        recommendation_type, workbench, expected_output = GAP_RECOMMENDATION_MAPPING[
            item.gap_type
        ]
        status = self._status(item.evidence_level)
        related_key = ",".join(
            related.object_id for related in item.related_objects
        )
        return OptimizationRecommendation(
            recommendation_id=str(
                uuid5(
                    NAMESPACE_URL,
                    f"{result.diagnosis_id}:{item.rule_code}:{item.description}:{related_key}",
                )
            ),
            diagnosis_id=result.diagnosis_id,
            tenant_id=result.tenant_id,
            product_id=result.product_id,
            source_rule_code=item.rule_code,
            recommendation_type=recommendation_type,
            priority=self._priority(item.severity, item.evidence_level),
            workbench=workbench,
            status=status,
            expected_output=expected_output,
            evidence_level=item.evidence_level,
            basis=item.reason,
            related_gap=item,
        )

    def _status(self, evidence_level: EvidenceLevel) -> RecommendationStatus:
        if evidence_level in {EvidenceLevel.CONFIRMED, EvidenceLevel.LIKELY}:
            return RecommendationStatus.TASK_CANDIDATE
        if evidence_level == EvidenceLevel.MANUAL_REQUIRED:
            return RecommendationStatus.MANUAL_REQUIRED
        return RecommendationStatus.ANALYSIS_CANDIDATE

    def _priority(
        self, severity: Severity, evidence_level: EvidenceLevel
    ) -> Priority:
        if evidence_level == EvidenceLevel.MANUAL_REQUIRED:
            return Priority.MEDIUM
        if severity == Severity.HIGH and evidence_level in {
            EvidenceLevel.CONFIRMED,
            EvidenceLevel.LIKELY,
        }:
            return Priority.HIGH
        if severity == Severity.LOW:
            return Priority.LOW
        return Priority.MEDIUM
