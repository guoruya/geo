from __future__ import annotations

from collections.abc import Mapping

from ..constants import (
    OPTIONAL_DIMENSIONS,
    REQUIRED_DIMENSIONS,
    AggregationStatus,
    InputDimension,
    MissingReason,
)
from ..models import DiagnosisInputRecord
from ..repositories import DiagnosisInputRepository
from ..schemas import (
    DiagnosisContext,
    DiagnosisInputSnapshot,
    DiagnosisTrigger,
    MissingDimension,
    SnapshotPayload,
    SnapshotReference,
)


class InputAggregationService:
    def __init__(self, repository: DiagnosisInputRepository | None = None) -> None:
        self.repository = repository

    def create_context(self, trigger: DiagnosisTrigger) -> DiagnosisContext:
        return DiagnosisContext.from_trigger(trigger)

    def aggregate(
        self,
        trigger: DiagnosisTrigger,
        payloads: Mapping[InputDimension | str, SnapshotPayload],
    ) -> DiagnosisInputSnapshot:
        context = self.create_context(trigger)
        normalized_payloads = self._normalize_payloads(payloads)
        missing_dimensions = self._collect_missing_dimensions(normalized_payloads)
        undetermined_dimensions = tuple(
            missing.dimension for missing in missing_dimensions
        )
        references = tuple(
            self._build_reference(context, payload)
            for payload in normalized_payloads.values()
        )
        status = (
            AggregationStatus.COMPLETE
            if not missing_dimensions
            else AggregationStatus.PARTIAL
        )
        snapshot = DiagnosisInputSnapshot(
            context=context,
            status=status,
            payloads=normalized_payloads,
            missing_dimensions=tuple(missing_dimensions),
            undetermined_dimensions=undetermined_dimensions,
            references=references,
        )
        if self.repository is not None:
            self.repository.save(
                DiagnosisInputRecord(
                    context=context,
                    status=status,
                    missing_dimensions=snapshot.missing_dimensions,
                    undetermined_dimensions=snapshot.undetermined_dimensions,
                    references=references,
                    payload_count=len(normalized_payloads),
                )
            )
        return snapshot

    def _normalize_payloads(
        self, payloads: Mapping[InputDimension | str, SnapshotPayload]
    ) -> dict[InputDimension, SnapshotPayload]:
        normalized: dict[InputDimension, SnapshotPayload] = {}
        for key, payload in payloads.items():
            dimension = key if isinstance(key, InputDimension) else InputDimension(key)
            if payload.dimension != dimension:
                raise ValueError(
                    f"payload dimension {payload.dimension!s} does not match key {dimension!s}"
                )
            normalized[dimension] = payload
        return normalized

    def _collect_missing_dimensions(
        self, payloads: Mapping[InputDimension, SnapshotPayload]
    ) -> list[MissingDimension]:
        missing: list[MissingDimension] = []
        for dimension in sorted(REQUIRED_DIMENSIONS - payloads.keys()):
            missing.append(
                MissingDimension(
                    dimension=dimension,
                    reason=MissingReason.REQUIRED_MISSING,
                    message=f"required input dimension missing: {dimension.value}",
                )
            )
        for dimension in sorted(OPTIONAL_DIMENSIONS - payloads.keys()):
            missing.append(
                MissingDimension(
                    dimension=dimension,
                    reason=MissingReason.OPTIONAL_UNAVAILABLE,
                    message=f"optional input dimension unavailable: {dimension.value}",
                )
            )
        return missing

    def _build_reference(
        self, context: DiagnosisContext, payload: SnapshotPayload
    ) -> SnapshotReference:
        return SnapshotReference(
            diagnosis_id=context.diagnosis_id,
            tenant_id=context.tenant_id,
            product_id=context.product_id,
            dimension=payload.dimension,
            object_id=payload.source.object_id,
            source=payload.source.source,
            version=payload.source.version,
            captured_at=payload.source.captured_at,
        )
