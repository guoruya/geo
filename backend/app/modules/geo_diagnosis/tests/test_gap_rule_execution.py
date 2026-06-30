from __future__ import annotations

import unittest
from datetime import datetime, timezone

from backend.app.modules.geo_diagnosis.constants import (
    EvidenceLevel,
    GapType,
    InputDimension,
    TriggerType,
)
from backend.app.modules.geo_diagnosis.repositories import (
    InMemoryDiagnosisGapRepository,
)
from backend.app.modules.geo_diagnosis.schemas import (
    DiagnosisTrigger,
    SnapshotPayload,
    SnapshotSource,
)
from backend.app.modules.geo_diagnosis.services.gap_rule_execution import (
    GapRuleExecutionService,
)
from backend.app.modules.geo_diagnosis.services.input_aggregation import (
    InputAggregationService,
)


class GapRuleExecutionServiceTest(unittest.TestCase):
    def setUp(self) -> None:
        self.gap_repository = InMemoryDiagnosisGapRepository()
        self.input_service = InputAggregationService()
        self.gap_service = GapRuleExecutionService(self.gap_repository)

    def test_product_and_evidence_rules_generate_confirmed_gaps(self) -> None:
        snapshot = self.input_service.aggregate(self._trigger(), self._payloads())

        items = self.gap_service.execute(snapshot)

        self.assertTrue(
            self._contains(items, GapType.PRODUCT_PROFILE, "PRODUCT_FIELD_MISSING")
        )
        self.assertTrue(
            self._contains(items, GapType.PRODUCT_PROFILE, "P0_PARAMETER_MISSING")
        )
        self.assertTrue(
            self._contains(items, GapType.EVIDENCE, "SELLING_POINT_WITHOUT_EVIDENCE")
        )
        self.assertTrue(self._contains(items, GapType.EVIDENCE, "EVIDENCE_NOT_PUBLIC"))
        self.assertTrue(
            all(
                item.evidence_level == EvidenceLevel.CONFIRMED
                for item in items
                if item.gap_type in {GapType.PRODUCT_PROFILE, GapType.EVIDENCE}
            )
        )

    def test_content_technical_ai_competitor_compliance_rules(self) -> None:
        snapshot = self.input_service.aggregate(self._trigger(), self._payloads())

        items = self.gap_service.execute(snapshot)

        self.assertTrue(
            self._contains(items, GapType.CONTENT, "P0_PROMPT_WITHOUT_CONTENT")
        )
        self.assertTrue(self._contains(items, GapType.TECHNICAL, "PRODUCT_SCHEMA_MISSING"))
        self.assertTrue(self._contains(items, GapType.AI_PERFORMANCE, "AI_NOT_MENTIONED"))
        self.assertTrue(
            self._contains(items, GapType.COMPETITOR, "COMPETITOR_GAP")
        )
        self.assertTrue(
            self._contains(items, GapType.COMPLIANCE, "PRIVATE_EVIDENCE_PUBLIC_USE")
        )

    def test_competitor_uncertainty_is_not_confirmed(self) -> None:
        snapshot = self.input_service.aggregate(self._trigger(), self._payloads())

        items = self.gap_service.execute(snapshot)
        competitor_items = [item for item in items if item.gap_type == GapType.COMPETITOR]

        self.assertEqual(1, len(competitor_items))
        self.assertIn(
            competitor_items[0].evidence_level,
            {EvidenceLevel.LIKELY, EvidenceLevel.MANUAL_REQUIRED},
        )

    def test_missing_optional_inputs_generate_retest_gaps(self) -> None:
        payloads = self._payloads()
        del payloads[InputDimension.AI_DETECTION]
        del payloads[InputDimension.TECH_DISCOVERABILITY]
        del payloads[InputDimension.COMPETITOR_BASELINE]
        snapshot = self.input_service.aggregate(self._trigger(), payloads)

        items = self.gap_service.execute(snapshot)
        retest_items = [item for item in items if item.gap_type == GapType.RETEST]

        self.assertEqual(3, len(retest_items))
        self.assertTrue(
            all(item.evidence_level == EvidenceLevel.SUSPECTED for item in retest_items)
        )

    def test_rule_results_are_persisted_by_diagnosis_id(self) -> None:
        snapshot = self.input_service.aggregate(self._trigger(), self._payloads())

        items = self.gap_service.execute(snapshot)
        record = self.gap_repository.get(snapshot.context.diagnosis_id)

        self.assertIsNotNone(record)
        self.assertEqual(snapshot.context.tenant_id, record.tenant_id)
        self.assertEqual(snapshot.context.product_id, record.product_id)
        self.assertEqual(items, record.items)

    def _contains(self, items, gap_type: GapType, rule_code: str) -> bool:
        return any(
            item.gap_type == gap_type and item.rule_code == rule_code for item in items
        )

    def _trigger(self) -> DiagnosisTrigger:
        return DiagnosisTrigger(
            tenant_id="tenant-1",
            product_id="product-1",
            trigger_type=TriggerType.AI_DETECTION_COMPLETED,
            triggered_at=datetime(2026, 6, 29, tzinfo=timezone.utc),
            detection_batch_id="batch-1",
        )

    def _payloads(self) -> dict[InputDimension, SnapshotPayload]:
        data = {
            InputDimension.PRODUCT_PROFILE: {
                "target_audience": "",
                "core_scenarios": "",
                "parameters": [{"id": "p-power", "name": "功率", "priority": "P0", "value": ""}],
            },
            InputDimension.PRODUCT_PARAMETERS: {
                "selling_points": [{"id": "sp-1", "name": "高效率", "evidence_ids": []}]
            },
            InputDimension.EVIDENCE: {
                "items": [
                    {
                        "id": "ev-1",
                        "public_available": False,
                        "expired": False,
                        "used_in_public_content": True,
                    }
                ]
            },
            InputDimension.PROMPTS: {
                "items": [{"id": "prompt-1", "priority": "P0", "text": "best product"}]
            },
            InputDimension.CONTENT_COVERAGE: {"covered_prompt_ids": []},
            InputDimension.AI_DETECTION: {
                "results": [
                    {
                        "prompt_id": "prompt-1",
                        "mentioned": False,
                        "recommended": False,
                        "cites_competitor": True,
                        "cites_own": False,
                        "negative_sentiment": True,
                    }
                ]
            },
            InputDimension.TECH_DISCOVERABILITY: {
                "has_product_schema": False,
                "parameters_in_html": False,
                "page_accessible": True,
                "crawler_accessible": True,
            },
            InputDimension.COMPETITOR_BASELINE: {
                "gaps": [
                    {
                        "competitor_id": "competitor-1",
                        "reason": "AI references competitor claims",
                        "needs_manual_review": True,
                    }
                ]
            },
            InputDimension.RULE_CONFIG: {"version": "v1"},
        }
        return {
            dimension: SnapshotPayload(
                dimension=dimension,
                data=value,
                source=SnapshotSource(
                    object_id=f"{dimension.value}-object",
                    source=f"{dimension.value}-service",
                    version="v1",
                    captured_at=datetime(2026, 6, 29, tzinfo=timezone.utc),
                ),
            )
            for dimension, value in data.items()
        }


if __name__ == "__main__":
    unittest.main()
