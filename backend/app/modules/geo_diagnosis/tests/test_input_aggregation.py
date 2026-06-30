import unittest
from datetime import datetime, timezone

from backend.app.modules.geo_diagnosis.constants import (
    AggregationStatus,
    InputDimension,
    TriggerType,
)
from backend.app.modules.geo_diagnosis.repositories import InMemoryDiagnosisInputRepository
from backend.app.modules.geo_diagnosis.schemas import (
    DiagnosisTrigger,
    SnapshotPayload,
    SnapshotSource,
)
from backend.app.modules.geo_diagnosis.services.input_aggregation import InputAggregationService


class DiagnosisInputAggregationTest(unittest.TestCase):
    def setUp(self):
        self.triggered_at = datetime(2026, 6, 29, 8, 0, tzinfo=timezone.utc)
        self.captured_at = datetime(2026, 6, 29, 8, 30, tzinfo=timezone.utc)

    def test_all_trigger_types_are_converted_to_uniform_context(self):
        cases = [
            (TriggerType.NEW_PRODUCT, None),
            (TriggerType.AI_DETECTION_COMPLETED, "batch-20260629-001"),
            (TriggerType.PERIODIC, None),
            (TriggerType.MANUAL, None),
        ]
        service = InputAggregationService()

        for trigger_type, detection_batch_id in cases:
            with self.subTest(trigger_type=trigger_type):
                trigger = self._trigger(
                    trigger_type=trigger_type,
                    detection_batch_id=detection_batch_id,
                )

                context = service.create_context(trigger)

                self.assertEqual("tenant-001", context.tenant_id)
                self.assertEqual("product-001", context.product_id)
                self.assertEqual(trigger_type, context.trigger_type)
                self.assertEqual(self.triggered_at, context.triggered_at)
                self.assertEqual(detection_batch_id, context.detection_batch_id)
                self.assertEqual("user-001", context.requested_by)
                self.assertTrue(context.diagnosis_id)

    def test_complete_inputs_are_aggregated_into_standard_snapshot(self):
        service = InputAggregationService(repository=InMemoryDiagnosisInputRepository())

        snapshot = service.aggregate(self._trigger(), self._complete_payloads())

        self.assertEqual(AggregationStatus.COMPLETE, snapshot.status)
        self.assertEqual((), snapshot.missing_dimensions)
        self.assertEqual((), snapshot.undetermined_dimensions)
        self.assertEqual("tenant-001", snapshot.context.tenant_id)
        self.assertEqual("product-001", snapshot.context.product_id)
        self.assertEqual(
            {
                InputDimension.PRODUCT_PROFILE,
                InputDimension.PRODUCT_PARAMETERS,
                InputDimension.EVIDENCE,
                InputDimension.PROMPTS,
                InputDimension.CONTENT_COVERAGE,
                InputDimension.AI_DETECTION,
                InputDimension.TECH_DISCOVERABILITY,
                InputDimension.COMPETITOR_BASELINE,
                InputDimension.RULE_CONFIG,
            },
            set(snapshot.payloads.keys()),
        )

    def test_missing_optional_inputs_return_partial_status_and_undeterminable_dimensions(self):
        service = InputAggregationService(repository=InMemoryDiagnosisInputRepository())
        payloads = self._complete_payloads()
        missing_dimensions = {
            InputDimension.AI_DETECTION,
            InputDimension.TECH_DISCOVERABILITY,
            InputDimension.COMPETITOR_BASELINE,
        }
        for dimension in missing_dimensions:
            del payloads[dimension]

        snapshot = service.aggregate(self._trigger(), payloads)

        self.assertEqual(AggregationStatus.PARTIAL, snapshot.status)
        self.assertEqual(
            missing_dimensions,
            {missing.dimension for missing in snapshot.missing_dimensions},
        )
        self.assertEqual(missing_dimensions, set(snapshot.undetermined_dimensions))
        self.assertIn(InputDimension.PRODUCT_PROFILE, snapshot.payloads)
        self.assertIn(InputDimension.RULE_CONFIG, snapshot.payloads)
        self.assertNotIn(InputDimension.AI_DETECTION, snapshot.payloads)
        self.assertNotIn(InputDimension.TECH_DISCOVERABILITY, snapshot.payloads)
        self.assertNotIn(InputDimension.COMPETITOR_BASELINE, snapshot.payloads)

    def test_snapshot_references_persist_object_id_version_and_source(self):
        service = InputAggregationService(repository=InMemoryDiagnosisInputRepository())

        snapshot = service.aggregate(self._trigger(), self._complete_payloads())

        self.assertGreaterEqual(len(snapshot.references), 9)
        reference_by_dimension = {
            reference.dimension: reference for reference in snapshot.references
        }
        product_reference = reference_by_dimension[InputDimension.PRODUCT_PROFILE]
        ai_reference = reference_by_dimension[InputDimension.AI_DETECTION]

        self.assertEqual("product-profile-001", product_reference.object_id)
        self.assertEqual("v2026062901", product_reference.version)
        self.assertEqual("product-center", product_reference.source)
        self.assertEqual("ai-detection-batch-001", ai_reference.object_id)
        self.assertEqual("v2026062906", ai_reference.version)
        self.assertEqual("ai-detection-center", ai_reference.source)

    def test_tenant_id_is_consistent_across_context_references_and_persisted_record(self):
        repository = InMemoryDiagnosisInputRepository()
        service = InputAggregationService(repository=repository)

        snapshot = service.aggregate(
            self._trigger(tenant_id="tenant-geo-cn"),
            self._complete_payloads(),
        )
        record = repository.get(snapshot.context.diagnosis_id)

        self.assertIsNotNone(record)
        self.assertEqual("tenant-geo-cn", snapshot.context.tenant_id)
        self.assertEqual(snapshot.context.tenant_id, record.context.tenant_id)
        for reference in snapshot.references:
            with self.subTest(dimension=reference.dimension):
                self.assertEqual(snapshot.context.tenant_id, reference.tenant_id)
                self.assertEqual(snapshot.context.product_id, reference.product_id)
                self.assertEqual(snapshot.context.diagnosis_id, reference.diagnosis_id)
        for reference in record.references:
            with self.subTest(persisted_reference=reference.dimension):
                self.assertEqual(snapshot.context.tenant_id, reference.tenant_id)

    def _trigger(
        self,
        tenant_id="tenant-001",
        trigger_type=TriggerType.AI_DETECTION_COMPLETED,
        detection_batch_id="batch-20260629-001",
    ):
        return DiagnosisTrigger(
            tenant_id=tenant_id,
            product_id="product-001",
            trigger_type=trigger_type,
            triggered_at=self.triggered_at,
            detection_batch_id=detection_batch_id,
            requested_by="user-001",
        )

    def _complete_payloads(self):
        return {
            InputDimension.PRODUCT_PROFILE: self._payload(
                InputDimension.PRODUCT_PROFILE,
                "product-profile-001",
                "v2026062901",
                "product-center",
                {
                    "name": "GEO Smart Projector",
                    "model": "GEO-P1",
                    "category": "projector",
                    "positioning": "portable home theater",
                    "target_audience": "apartment renters",
                    "core_scenarios": ["bedroom cinema", "camping"],
                },
            ),
            InputDimension.PRODUCT_PARAMETERS: self._payload(
                InputDimension.PRODUCT_PARAMETERS,
                "parameter-selling-points-001",
                "v2026062902",
                "product-center",
                {
                    "p0_parameters": [{"name": "brightness", "value": "900 ANSI"}],
                    "selling_points": [
                        {"name": "portable", "evidence_ids": ["evidence-001"]}
                    ],
                },
            ),
            InputDimension.EVIDENCE: self._payload(
                InputDimension.EVIDENCE,
                "evidence-snapshot-001",
                "v2026062903",
                "evidence-library",
                [
                    {
                        "id": "evidence-001",
                        "credibility": "high",
                        "public_available": True,
                    }
                ],
            ),
            InputDimension.PROMPTS: self._payload(
                InputDimension.PROMPTS,
                "prompt-set-001",
                "v2026062904",
                "prompt-library",
                [
                    {
                        "prompt": "best portable projector for apartment",
                        "priority": "P0",
                    }
                ],
            ),
            InputDimension.CONTENT_COVERAGE: self._payload(
                InputDimension.CONTENT_COVERAGE,
                "content-coverage-001",
                "v2026062905",
                "content-center",
                [
                    {
                        "content_id": "content-001",
                        "prompt": "best portable projector for apartment",
                    }
                ],
            ),
            InputDimension.AI_DETECTION: self._payload(
                InputDimension.AI_DETECTION,
                "ai-detection-batch-001",
                "v2026062906",
                "ai-detection-center",
                {"batch_id": "batch-20260629-001", "mentioned": True, "recommended": True},
            ),
            InputDimension.TECH_DISCOVERABILITY: self._payload(
                InputDimension.TECH_DISCOVERABILITY,
                "tech-snapshot-001",
                "v2026062907",
                "technical-index-center",
                {"status_code": 200, "has_product_schema": True, "robots_allowed": True},
            ),
            InputDimension.COMPETITOR_BASELINE: self._payload(
                InputDimension.COMPETITOR_BASELINE,
                "competitor-baseline-001",
                "v2026062908",
                "competitor-intelligence",
                [{"competitor_id": "competitor-001", "mentioned_by_ai": False}],
            ),
            InputDimension.RULE_CONFIG: self._payload(
                InputDimension.RULE_CONFIG,
                "rule-config-001",
                "v2026062909",
                "diagnosis-rule-config",
                {"rule_set": "geo-diagnosis-v1", "version": "2026.06.29"},
            ),
        }

    def _payload(self, dimension, object_id, version, source, data):
        return SnapshotPayload(
            dimension=dimension,
            data=data,
            source=SnapshotSource(
                object_id=object_id,
                version=version,
                source=source,
                captured_at=self.captured_at,
            ),
        )


if __name__ == "__main__":
    unittest.main()
