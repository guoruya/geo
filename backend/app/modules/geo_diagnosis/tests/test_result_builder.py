from __future__ import annotations

import unittest

from backend.app.modules.geo_diagnosis.constants import (
    DiagnosisStatus,
    InputDimension,
    ScoreDimension,
    TriggerType,
)
from backend.app.modules.geo_diagnosis.repositories import (
    InMemoryDiagnosisResultRepository,
)
from backend.app.modules.geo_diagnosis.schemas import DiagnosisTrigger
from backend.app.modules.geo_diagnosis.services.gap_rule_execution import (
    GapRuleExecutionService,
)
from backend.app.modules.geo_diagnosis.services.input_aggregation import (
    InputAggregationService,
)
from backend.app.modules.geo_diagnosis.services.result_builder import (
    DiagnosisResultBuilder,
)
from backend.app.modules.geo_diagnosis.tests.test_gap_rule_execution import (
    GapRuleExecutionServiceTest,
)


class DiagnosisResultBuilderTest(unittest.TestCase):
    def setUp(self) -> None:
        self.input_service = InputAggregationService()
        self.gap_service = GapRuleExecutionService()
        self.repository = InMemoryDiagnosisResultRepository()
        self.builder = DiagnosisResultBuilder(self.repository)
        fixture = GapRuleExecutionServiceTest()
        self.payloads = fixture._payloads()

    def test_builds_result_with_main_record_items_scores_and_references(self) -> None:
        snapshot, items = self._snapshot_and_items()

        result = self.builder.build(snapshot, items)

        self.assertEqual(snapshot.context.diagnosis_id, result.diagnosis_id)
        self.assertEqual(snapshot.context.tenant_id, result.tenant_id)
        self.assertEqual(snapshot.context.product_id, result.product_id)
        self.assertEqual(items, result.items)
        self.assertEqual(snapshot.references, result.references)
        self.assertEqual(DiagnosisStatus.COMPLETED, result.status)
        self.assertIsNotNone(result.total_score)
        self.assertEqual(set(ScoreDimension), {score.dimension for score in result.dimension_scores})

    def test_scores_are_penalized_by_related_gap_dimensions(self) -> None:
        snapshot, items = self._snapshot_and_items()

        result = self.builder.build(snapshot, items)
        scores = {score.dimension: score.score for score in result.dimension_scores}

        self.assertLess(scores[ScoreDimension.PRODUCT_PROFILE], 100.0)
        self.assertLess(scores[ScoreDimension.EVIDENCE], 100.0)
        self.assertLess(scores[ScoreDimension.CONTENT_COVERAGE], 100.0)
        self.assertLess(scores[ScoreDimension.TECH_DISCOVERABILITY], 100.0)
        self.assertLess(scores[ScoreDimension.AI_RECOMMENDATION], 100.0)
        self.assertLess(scores[ScoreDimension.COMPETITOR], 100.0)

    def test_missing_optional_inputs_mark_dimensions_undetermined(self) -> None:
        payloads = dict(self.payloads)
        del payloads[InputDimension.AI_DETECTION]
        del payloads[InputDimension.TECH_DISCOVERABILITY]
        del payloads[InputDimension.COMPETITOR_BASELINE]
        snapshot = self.input_service.aggregate(self._trigger(), payloads)
        items = self.gap_service.execute(snapshot)

        result = self.builder.build(snapshot, items)

        self.assertEqual(DiagnosisStatus.PARTIAL, result.status)
        undetermined_scores = {
            score.dimension for score in result.dimension_scores if score.undetermined
        }
        self.assertEqual(
            {
                ScoreDimension.AI_RECOMMENDATION,
                ScoreDimension.TECH_DISCOVERABILITY,
                ScoreDimension.COMPETITOR,
            },
            undetermined_scores,
        )
        self.assertIsNotNone(result.total_score)

    def test_repeated_build_updates_same_result_record(self) -> None:
        snapshot, items = self._snapshot_and_items()

        first = self.builder.build(snapshot, items)
        second = self.builder.build(snapshot, items)
        record = self.repository.get(snapshot.context.diagnosis_id)

        self.assertEqual(first.diagnosis_id, second.diagnosis_id)
        self.assertEqual(second, record.result)

    def _snapshot_and_items(self):
        snapshot = self.input_service.aggregate(self._trigger(), self.payloads)
        items = self.gap_service.execute(snapshot)
        return snapshot, items

    def _trigger(self) -> DiagnosisTrigger:
        return DiagnosisTrigger(
            tenant_id="tenant-1",
            product_id="product-1",
            trigger_type=TriggerType.AI_DETECTION_COMPLETED,
        )


if __name__ == "__main__":
    unittest.main()
