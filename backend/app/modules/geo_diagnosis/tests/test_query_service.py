from __future__ import annotations

import unittest

from backend.app.modules.geo_diagnosis.constants import (
    RecommendationStatus,
    TriggerType,
    WorkbenchType,
)
from backend.app.modules.geo_diagnosis.repositories import (
    InMemoryDiagnosisResultRepository,
    InMemoryOptimizationRecommendationRepository,
)
from backend.app.modules.geo_diagnosis.schemas import DiagnosisTrigger
from backend.app.modules.geo_diagnosis.services.gap_rule_execution import (
    GapRuleExecutionService,
)
from backend.app.modules.geo_diagnosis.services.input_aggregation import (
    InputAggregationService,
)
from backend.app.modules.geo_diagnosis.services.query_service import DiagnosisQueryService
from backend.app.modules.geo_diagnosis.services.recommendation_generation import (
    RecommendationGenerationService,
)
from backend.app.modules.geo_diagnosis.services.result_builder import (
    DiagnosisResultBuilder,
)
from backend.app.modules.geo_diagnosis.tests.test_gap_rule_execution import (
    GapRuleExecutionServiceTest,
)


class DiagnosisQueryServiceTest(unittest.TestCase):
    def setUp(self) -> None:
        self.result_repository = InMemoryDiagnosisResultRepository()
        self.recommendation_repository = InMemoryOptimizationRecommendationRepository()
        self.query_service = DiagnosisQueryService(
            self.result_repository, self.recommendation_repository
        )
        fixture = GapRuleExecutionServiceTest()
        input_service = InputAggregationService()
        gap_service = GapRuleExecutionService()
        result_builder = DiagnosisResultBuilder(self.result_repository)
        recommendation_service = RecommendationGenerationService(
            self.recommendation_repository
        )
        snapshot = input_service.aggregate(self._trigger(), fixture._payloads())
        items = gap_service.execute(snapshot)
        self.result = result_builder.build(snapshot, items)
        self.recommendations = recommendation_service.generate(self.result)

    def test_product_view_returns_latest_diagnosis_overview(self) -> None:
        view = self.query_service.product_view("tenant-1", "product-1")

        self.assertIsNotNone(view)
        self.assertEqual(self.result.diagnosis_id, view.diagnosis_id)
        self.assertEqual(self.result.total_score, view.total_score)
        self.assertEqual(self.result.dimension_scores, view.dimension_scores)
        self.assertTrue(view.top_gaps)
        self.assertEqual(self.recommendations, view.recommendations)

    def test_prompt_view_returns_related_gaps_and_recommendations(self) -> None:
        views = self.query_service.prompt_view("tenant-1", "prompt-1")

        self.assertEqual(1, len(views))
        self.assertEqual("prompt-1", views[0].prompt_id)
        self.assertTrue(views[0].gaps)
        self.assertTrue(views[0].recommendations)

    def test_recommendation_view_filters_by_workbench_and_status(self) -> None:
        view = self.query_service.recommendation_view(
            "tenant-1",
            workbench=WorkbenchType.CONTENT_STUDIO,
            status=RecommendationStatus.TASK_CANDIDATE,
        )

        self.assertTrue(view.recommendations)
        self.assertTrue(
            all(item.workbench == WorkbenchType.CONTENT_STUDIO for item in view.recommendations)
        )
        self.assertTrue(
            all(item.status == RecommendationStatus.TASK_CANDIDATE for item in view.recommendations)
        )

    def test_detail_view_returns_result_and_recommendations(self) -> None:
        detail = self.query_service.detail_view("tenant-1", self.result.diagnosis_id)

        self.assertIsNotNone(detail)
        self.assertEqual(self.result, detail.result)
        self.assertEqual(self.recommendations, detail.recommendations)

    def test_tenant_isolation_blocks_other_tenant(self) -> None:
        self.assertIsNone(self.query_service.product_view("tenant-2", "product-1"))
        self.assertEqual((), self.query_service.prompt_view("tenant-2", "prompt-1"))
        self.assertEqual(
            (),
            self.query_service.recommendation_view("tenant-2").recommendations,
        )
        self.assertIsNone(
            self.query_service.detail_view("tenant-2", self.result.diagnosis_id)
        )

    def _trigger(self) -> DiagnosisTrigger:
        return DiagnosisTrigger(
            tenant_id="tenant-1",
            product_id="product-1",
            trigger_type=TriggerType.AI_DETECTION_COMPLETED,
        )


if __name__ == "__main__":
    unittest.main()
