from __future__ import annotations

from collections.abc import Mapping

from .constants import RecommendationStatus, WorkbenchType
from .repositories import (
    DiagnosisInputRepository,
    DiagnosisResultRepository,
    OptimizationRecommendationRepository,
)
from .schemas import (
    DiagnosisDetailView,
    DiagnosisInputSnapshot,
    DiagnosisTrigger,
    ProductDiagnosisView,
    PromptDiagnosisView,
    RecommendationListView,
    SnapshotPayload,
)
from .services.input_aggregation import InputAggregationService
from .services.query_service import DiagnosisQueryService


class DiagnosisInputRoute:
    def __init__(self, repository: DiagnosisInputRepository) -> None:
        self.service = InputAggregationService(repository)

    def trigger(
        self,
        trigger: DiagnosisTrigger,
        payloads: Mapping[str, SnapshotPayload],
    ) -> DiagnosisInputSnapshot:
        return self.service.aggregate(trigger, payloads)


class DiagnosisQueryRoute:
    def __init__(
        self,
        result_repository: DiagnosisResultRepository,
        recommendation_repository: OptimizationRecommendationRepository,
    ) -> None:
        self.service = DiagnosisQueryService(
            result_repository, recommendation_repository
        )

    def product(
        self, tenant_id: str, product_id: str
    ) -> ProductDiagnosisView | None:
        return self.service.product_view(tenant_id, product_id)

    def prompt(
        self, tenant_id: str, prompt_id: str
    ) -> tuple[PromptDiagnosisView, ...]:
        return self.service.prompt_view(tenant_id, prompt_id)

    def recommendations(
        self,
        tenant_id: str,
        workbench: WorkbenchType | None = None,
        status: RecommendationStatus | None = None,
    ) -> RecommendationListView:
        return self.service.recommendation_view(tenant_id, workbench, status)

    def detail(self, tenant_id: str, diagnosis_id: str) -> DiagnosisDetailView | None:
        return self.service.detail_view(tenant_id, diagnosis_id)
