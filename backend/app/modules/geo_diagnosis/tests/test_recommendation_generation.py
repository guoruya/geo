from __future__ import annotations

import unittest

from backend.app.modules.geo_diagnosis.constants import (
    EvidenceLevel,
    GapType,
    Priority,
    RecommendationStatus,
    RecommendationType,
    TriggerType,
    WorkbenchType,
)
from backend.app.modules.geo_diagnosis.repositories import (
    InMemoryOptimizationRecommendationRepository,
)
from backend.app.modules.geo_diagnosis.schemas import DiagnosisTrigger
from backend.app.modules.geo_diagnosis.services.gap_rule_execution import (
    GapRuleExecutionService,
)
from backend.app.modules.geo_diagnosis.services.input_aggregation import (
    InputAggregationService,
)
from backend.app.modules.geo_diagnosis.services.recommendation_generation import (
    RecommendationGenerationService,
)
from backend.app.modules.geo_diagnosis.services.result_builder import (
    DiagnosisResultBuilder,
)
from backend.app.modules.geo_diagnosis.tests.test_gap_rule_execution import (
    GapRuleExecutionServiceTest,
)


class RecommendationGenerationServiceTest(unittest.TestCase):
    def setUp(self) -> None:
        self.repository = InMemoryOptimizationRecommendationRepository()
        self.service = RecommendationGenerationService(self.repository)
        fixture = GapRuleExecutionServiceTest()
        input_service = InputAggregationService()
        gap_service = GapRuleExecutionService()
        result_builder = DiagnosisResultBuilder()
        snapshot = input_service.aggregate(self._trigger(), fixture._payloads())
        items = gap_service.execute(snapshot)
        self.result = result_builder.build(snapshot, items)

    def test_maps_gap_types_to_recommendation_types_and_workbenches(self) -> None:
        recommendations = self.service.generate(self.result)
        by_gap = {
            recommendation.related_gap.gap_type: recommendation
            for recommendation in recommendations
        }

        self.assertEqual(
            RecommendationType.PRODUCT_DATA_COMPLETION,
            by_gap[GapType.PRODUCT_PROFILE].recommendation_type,
        )
        self.assertEqual(WorkbenchType.PRODUCT_DATA, by_gap[GapType.PRODUCT_PROFILE].workbench)
        self.assertEqual(
            RecommendationType.CONTENT_CREATION,
            by_gap[GapType.CONTENT].recommendation_type,
        )
        self.assertEqual(WorkbenchType.CONTENT_STUDIO, by_gap[GapType.CONTENT].workbench)
        self.assertEqual(
            RecommendationType.TECH_DISCOVERABILITY,
            by_gap[GapType.TECHNICAL].recommendation_type,
        )
        self.assertEqual(
            WorkbenchType.TECH_DISCOVERABILITY, by_gap[GapType.TECHNICAL].workbench
        )

    def test_evidence_level_controls_recommendation_status(self) -> None:
        recommendations = self.service.generate(self.result)
        competitor = next(
            item for item in recommendations if item.related_gap.gap_type == GapType.COMPETITOR
        )
        confirmed = next(
            item
            for item in recommendations
            if item.related_gap.evidence_level == EvidenceLevel.CONFIRMED
        )

        self.assertEqual(RecommendationStatus.MANUAL_REQUIRED, competitor.status)
        self.assertEqual(RecommendationStatus.TASK_CANDIDATE, confirmed.status)

    def test_priority_uses_severity_and_evidence_level(self) -> None:
        recommendations = self.service.generate(self.result)
        high_priority = [
            item
            for item in recommendations
            if item.priority == Priority.HIGH
            and item.evidence_level == EvidenceLevel.CONFIRMED
        ]

        self.assertTrue(high_priority)

    def test_recommendations_keep_traceability_to_result_and_gap(self) -> None:
        recommendations = self.service.generate(self.result)
        first = recommendations[0]

        self.assertEqual(self.result.diagnosis_id, first.diagnosis_id)
        self.assertEqual(self.result.tenant_id, first.tenant_id)
        self.assertEqual(self.result.product_id, first.product_id)
        self.assertEqual(first.related_gap.rule_code, first.source_rule_code)
        self.assertTrue(first.basis)

    def test_recommendations_are_persisted_by_diagnosis_id(self) -> None:
        recommendations = self.service.generate(self.result)
        record = self.repository.get(self.result.diagnosis_id)

        self.assertIsNotNone(record)
        self.assertEqual(self.result.tenant_id, record.tenant_id)
        self.assertEqual(recommendations, record.recommendations)

    def _trigger(self) -> DiagnosisTrigger:
        return DiagnosisTrigger(
            tenant_id="tenant-1",
            product_id="product-1",
            trigger_type=TriggerType.AI_DETECTION_COMPLETED,
        )


if __name__ == "__main__":
    unittest.main()
