from __future__ import annotations

from ..constants import RecommendationStatus, WorkbenchType
from ..repositories import DiagnosisResultRepository, OptimizationRecommendationRepository
from ..schemas import (
    DiagnosisDetailView,
    DiagnosisGapItem,
    OptimizationRecommendation,
    ProductDiagnosisView,
    PromptDiagnosisView,
    RecommendationListView,
)


class DiagnosisQueryService:
    def __init__(
        self,
        result_repository: DiagnosisResultRepository,
        recommendation_repository: OptimizationRecommendationRepository,
    ) -> None:
        self.result_repository = result_repository
        self.recommendation_repository = recommendation_repository

    def product_view(
        self, tenant_id: str, product_id: str
    ) -> ProductDiagnosisView | None:
        result = self._latest_result(tenant_id, product_id)
        if result is None:
            return None
        recommendations = self._recommendations_for(result.diagnosis_id, tenant_id)
        return ProductDiagnosisView(
            diagnosis_id=result.diagnosis_id,
            tenant_id=result.tenant_id,
            product_id=result.product_id,
            total_score=result.total_score,
            dimension_scores=result.dimension_scores,
            summary=result.summary,
            top_gaps=result.items[:5],
            recommendations=recommendations,
        )

    def prompt_view(
        self, tenant_id: str, prompt_id: str
    ) -> tuple[PromptDiagnosisView, ...]:
        views: list[PromptDiagnosisView] = []
        for record in self.result_repository.all():
            result = record.result
            if result.tenant_id != tenant_id:
                continue
            gaps = tuple(item for item in result.items if self._mentions_prompt(item, prompt_id))
            if not gaps:
                continue
            recommendations = tuple(
                recommendation
                for recommendation in self._recommendations_for(result.diagnosis_id, tenant_id)
                if self._mentions_prompt(recommendation.related_gap, prompt_id)
            )
            views.append(
                PromptDiagnosisView(
                    diagnosis_id=result.diagnosis_id,
                    tenant_id=result.tenant_id,
                    product_id=result.product_id,
                    prompt_id=prompt_id,
                    gaps=gaps,
                    recommendations=recommendations,
                )
            )
        return tuple(views)

    def recommendation_view(
        self,
        tenant_id: str,
        workbench: WorkbenchType | None = None,
        status: RecommendationStatus | None = None,
    ) -> RecommendationListView:
        recommendations: list[OptimizationRecommendation] = []
        for record in self.recommendation_repository.all():
            if record.tenant_id != tenant_id:
                continue
            for recommendation in record.recommendations:
                if workbench is not None and recommendation.workbench != workbench:
                    continue
                if status is not None and recommendation.status != status:
                    continue
                recommendations.append(recommendation)
        return RecommendationListView(
            tenant_id=tenant_id,
            recommendations=tuple(recommendations),
        )

    def detail_view(
        self, tenant_id: str, diagnosis_id: str
    ) -> DiagnosisDetailView | None:
        record = self.result_repository.get(diagnosis_id)
        if record is None or record.result.tenant_id != tenant_id:
            return None
        return DiagnosisDetailView(
            result=record.result,
            recommendations=self._recommendations_for(diagnosis_id, tenant_id),
        )

    def _latest_result(self, tenant_id: str, product_id: str):
        matches = [
            record.result
            for record in self.result_repository.all()
            if record.result.tenant_id == tenant_id and record.result.product_id == product_id
        ]
        if not matches:
            return None
        return matches[-1]

    def _recommendations_for(
        self, diagnosis_id: str, tenant_id: str
    ) -> tuple[OptimizationRecommendation, ...]:
        record = self.recommendation_repository.get(diagnosis_id)
        if record is None or record.tenant_id != tenant_id:
            return ()
        return record.recommendations

    def _mentions_prompt(self, item: DiagnosisGapItem, prompt_id: str) -> bool:
        return any(
            related.object_id == prompt_id
            for related in item.related_objects
        )
