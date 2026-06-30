from __future__ import annotations

from ..constants import DiagnosisStatus
from ..models import DiagnosisResultRecord
from ..repositories import DiagnosisResultRepository
from ..schemas import DiagnosisGapItem, DiagnosisInputSnapshot, DiagnosisResult
from .score_calculation import ScoreCalculationService


class DiagnosisResultBuilder:
    def __init__(
        self,
        repository: DiagnosisResultRepository | None = None,
        score_service: ScoreCalculationService | None = None,
    ) -> None:
        self.repository = repository
        self.score_service = score_service or ScoreCalculationService()

    def build(
        self,
        snapshot: DiagnosisInputSnapshot,
        items: tuple[DiagnosisGapItem, ...],
    ) -> DiagnosisResult:
        dimension_scores = self.score_service.calculate_dimensions(
            items, snapshot.undetermined_dimensions
        )
        total_score = self.score_service.calculate_total(dimension_scores)
        status = (
            DiagnosisStatus.PARTIAL
            if snapshot.undetermined_dimensions
            else DiagnosisStatus.COMPLETED
        )
        summary = self._summary(items, snapshot.undetermined_dimensions)
        result = DiagnosisResult(
            diagnosis_id=snapshot.context.diagnosis_id,
            tenant_id=snapshot.context.tenant_id,
            product_id=snapshot.context.product_id,
            status=status,
            total_score=total_score,
            dimension_scores=dimension_scores,
            summary=summary,
            items=items,
            undetermined_dimensions=snapshot.undetermined_dimensions,
            references=snapshot.references,
        )
        if self.repository is not None:
            self.repository.save(DiagnosisResultRecord(result))
        return result

    def _summary(
        self,
        items: tuple[DiagnosisGapItem, ...],
        undetermined_dimensions,
    ) -> str:
        if not items and not undetermined_dimensions:
            return "未发现明确缺口。"
        parts: list[str] = []
        if items:
            parts.append(f"发现 {len(items)} 条诊断缺口")
        if undetermined_dimensions:
            parts.append(f"{len(undetermined_dimensions)} 个输入维度不可判定")
        return "，".join(parts) + "。"
